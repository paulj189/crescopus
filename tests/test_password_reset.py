"""Phase 4: emailer (SendGrid/Resend), forgot password and reset."""
from types import SimpleNamespace

import pytest

from app import emailer
from app.auth import routes


class FakeAuth:
    def __init__(self, verify=True, update_error=None):
        self.calls, self.verify, self.update_error = [], verify, update_error

    def reset_password_for_email(self, email, options):
        self.calls.append(("reset", email, options))

    def verify_otp(self, params):
        self.calls.append(("verify", params))
        if not self.verify:
            raise Exception("expired")
        return SimpleNamespace(session=object(), user=SimpleNamespace(email="me@example.com"))

    def update_user(self, attrs):
        self.calls.append(("update", attrs))
        if self.update_error:
            raise self.update_error


@pytest.fixture()
def auth(monkeypatch):
    fake = FakeAuth()
    monkeypatch.setattr(routes, "_fresh_client", lambda: SimpleNamespace(auth=fake))
    return fake


@pytest.fixture()
def sent(monkeypatch):
    out = []
    monkeypatch.setattr(emailer, "send", lambda to, subject, text, html=None, **k: out.append((to, subject, text)) or True)
    return out


def test_login_links_to_forgot_password(client):
    assert 'href="/auth/forgot"' in client.get("/auth/login").get_data(as_text=True)


def test_forgot_page_loads(client):
    page = client.get("/auth/forgot").get_data(as_text=True)
    assert "Reset your password" in page and 'name="email"' in page


def test_forgot_sends_reset_link_to_reset_page(client, auth):
    res = client.post("/auth/forgot", data={"email": " me@example.com "},
                      headers={"X-Forwarded-Proto": "https"})
    assert res.status_code == 302 and res.headers["Location"].endswith("/auth/login")
    kind, email, options = auth.calls[0]
    assert (kind, email) == ("reset", "me@example.com")
    assert options["redirect_to"] == "https://localhost/auth/reset"


def test_forgot_gives_same_reply_when_supabase_refuses(client, monkeypatch):
    def boom():
        raise Exception("rate limited")
    monkeypatch.setattr(routes, "_fresh_client", lambda: SimpleNamespace(auth=SimpleNamespace(
        reset_password_for_email=lambda *a: boom())))
    res = client.post("/auth/forgot", data={"email": "nobody@example.com"}, follow_redirects=True)
    assert "If there&#39;s an account for that email" in res.get_data(as_text=True)


def test_reset_without_token_goes_back_to_forgot(client):
    res = client.get("/auth/reset")
    assert res.status_code == 302 and res.headers["Location"].endswith("/auth/forgot")


def test_reset_page_does_not_use_up_the_link(client, auth):
    page = client.get("/auth/reset?token_hash=abc&type=recovery").get_data(as_text=True)
    assert 'value="abc"' in page and auth.calls == []


def test_reset_changes_password_and_sends_notice(client, auth, sent):
    with client.session_transaction() as s:
        s["user_id"] = "someone-else"
    res = client.post("/auth/reset", data={"token_hash": "abc", "password": "N3wPassword", "confirm": "N3wPassword"})
    assert res.status_code == 302 and res.headers["Location"].endswith("/auth/login")
    assert auth.calls == [("verify", {"token_hash": "abc", "type": "recovery"}),
                          ("update", {"password": "N3wPassword"})]
    assert sent and sent[0][0] == "me@example.com" and "password has been changed" in sent[0][1]
    assert "/auth/forgot" in sent[0][2]
    with client.session_transaction() as s:
        assert "user_id" not in s


@pytest.mark.parametrize("password,confirm,message", [
    ("short", "short", "at least 8 characters"),
    ("LongEnough1", "Different1", "don&#39;t match"),
])
def test_reset_rejects_bad_input_before_using_link(client, auth, password, confirm, message):
    res = client.post("/auth/reset", data={"token_hash": "abc", "password": password, "confirm": confirm})
    assert res.status_code == 200 and message in res.get_data(as_text=True)
    assert auth.calls == []


def test_reset_with_expired_link(client, auth, sent):
    auth.verify = False
    res = client.post("/auth/reset", data={"token_hash": "abc", "password": "N3wPassword", "confirm": "N3wPassword"},
                      follow_redirects=True)
    assert "expired or has already been used" in res.get_data(as_text=True)
    assert not any(c[0] == "update" for c in auth.calls) and sent == []


def test_reset_with_weak_password_explains_why(client, auth, sent):
    err = Exception("weak")
    err.code, err.reasons = "weak_password", ["pwned"]
    auth.update_error = err
    res = client.post("/auth/reset", data={"token_hash": "abc", "password": "Password1", "confirm": "Password1"},
                      follow_redirects=True)
    assert "appeared in a data breach" in res.get_data(as_text=True) and sent == []


# ---- emailer -----------------------------------------------------------------

class Http:
    def __init__(self, status=202):
        self.status, self.posts = status, []

    def post(self, url, headers=None, json=None, timeout=None):
        self.posts.append((url, headers, json))
        return SimpleNamespace(status_code=self.status, text="")


def test_emailer_skips_without_key(app, monkeypatch):
    monkeypatch.delenv("SENDGRID_API_KEY", raising=False)
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    http = Http()
    with app.app_context():
        assert emailer.send("a@example.com", "Hi", "Body", http=http) is False
    assert http.posts == []


def test_emailer_uses_sendgrid_with_crescopus_sender(app, monkeypatch):
    monkeypatch.setenv("SENDGRID_API_KEY", "SG.test")
    monkeypatch.delenv("EMAIL_FROM", raising=False)
    http = Http()
    with app.app_context():
        assert emailer.send("a@example.com", "Hi", "Body", http=http) is True
    url, headers, body = http.posts[0]
    assert url == "https://api.sendgrid.com/v3/mail/send" and headers["Authorization"] == "Bearer SG.test"
    assert body["from"] == {"email": "info@crescodigo.com", "name": "Crescopus"}
    assert body["personalizations"][0]["to"] == [{"email": "a@example.com"}]
    assert body["tracking_settings"]["click_tracking"]["enable"] is False


def test_emailer_uses_resend_when_only_resend_key(app, monkeypatch):
    monkeypatch.delenv("SENDGRID_API_KEY", raising=False)
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("EMAIL_FROM", "Test <t@example.com>")
    http = Http()
    with app.app_context():
        assert emailer.send("a@example.com", "Hi", "Body", http=http) is True
    assert http.posts[0][0] == "https://api.resend.com/emails"
    assert http.posts[0][2]["from"] == "Test <t@example.com>"


def test_emailer_reports_failure_without_raising(app, monkeypatch):
    monkeypatch.setenv("SENDGRID_API_KEY", "SG.test")
    with app.app_context():
        assert emailer.send("a@example.com", "Hi", "Body", http=Http(status=401)) is False


def test_privacy_lists_sendgrid(client):
    assert "SendGrid" in client.get("/privacy").get_data(as_text=True)
