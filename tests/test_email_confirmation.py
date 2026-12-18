"""Logging in before confirming the email explains what to do and offers a new link."""
from types import SimpleNamespace

import pytest

from app.auth import routes


class ApiError(Exception):
    def __init__(self, message, code):
        super().__init__(message)
        self.message, self.code = message, code


def _login_fails_with(db, exc):
    def sign_in(_):
        raise exc
    db.auth = SimpleNamespace(sign_in_with_password=sign_in)


@pytest.mark.parametrize("exc", [ApiError("Email not confirmed", "email_not_confirmed"),
                                 ApiError("Email not confirmed", None)])
def test_unconfirmed_email_gets_clear_message_and_resend_button(client, db, exc):
    _login_fails_with(db, exc)
    page = client.post("/auth/login", data={"email": "new@example.com", "password": "Passw0rd!"}).get_data(as_text=True)
    assert "Please confirm your email first" in page
    assert "Incorrect email or password" not in page
    assert 'action="/auth/resend-confirmation"' in page and "Resend confirmation email" in page
    assert 'value="new@example.com"' in page


def test_wrong_password_still_says_incorrect(client, db):
    _login_fails_with(db, ApiError("Invalid login credentials", "invalid_credentials"))
    page = client.post("/auth/login", data={"email": "a@example.com", "password": "nope"}).get_data(as_text=True)
    assert "Incorrect email or password" in page
    assert "Resend confirmation email" not in page


def test_login_page_has_no_resend_button_normally(client):
    assert "Resend confirmation email" not in client.get("/auth/login").get_data(as_text=True)


def test_resend_confirmation_sends_signup_email(client, monkeypatch):
    calls = []
    monkeypatch.setattr(routes, "_fresh_client", lambda: SimpleNamespace(auth=SimpleNamespace(resend=calls.append)))
    res = client.post("/auth/resend-confirmation", data={"email": " new@example.com "}, follow_redirects=True)
    assert calls == [{"type": "signup", "email": "new@example.com"}]
    assert "we&#39;ve sent a new confirmation link" in res.get_data(as_text=True)


def test_resend_confirmation_same_reply_when_supabase_refuses(client, monkeypatch):
    def boom(_):
        raise Exception("rate limited")
    monkeypatch.setattr(routes, "_fresh_client", lambda: SimpleNamespace(auth=SimpleNamespace(resend=boom)))
    res = client.post("/auth/resend-confirmation", data={"email": "x@example.com"}, follow_redirects=True)
    assert "we&#39;ve sent a new confirmation link" in res.get_data(as_text=True)


def test_signup_tells_people_to_confirm_their_email(client, db):
    db.auth = SimpleNamespace(sign_up=lambda _: SimpleNamespace(user=SimpleNamespace(id="u1")))
    res = client.post("/auth/signup", data={"email": "new@example.com", "password": "Passw0rd!",
                                            "full_name": "New Person", "country": "GB", "role": "grower"},
                      follow_redirects=True)
    page = res.get_data(as_text=True)
    assert "sent a confirmation link to new@example.com" in page and "then log in" in page
