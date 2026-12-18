"""Self-service Close account in Settings, using public.close_account."""
from types import SimpleNamespace

import pytest

from app import emailer
from app.settings import routes
from tests.conftest import add_profile, sign_in


@pytest.fixture()
def sent(monkeypatch):
    out = []
    monkeypatch.setattr(emailer, "send", lambda to, subject, text, html=None, **k: out.append((to, subject, text)) or True)
    return out


@pytest.fixture()
def me(client, db, monkeypatch):
    uid = add_profile(db, builder=True)
    sign_in(client, uid)
    monkeypatch.setattr(routes, "_signed_in_email", lambda: "me@example.com")
    return uid


def _token(client):
    client.get("/settings/")
    with client.session_transaction() as s:
        return s["close_token"]


def test_settings_shows_close_account_with_consequences(client, me):
    page = client.get("/settings/").get_data(as_text=True)
    assert "Close my account" in page and "Former member" in page
    assert "can't be undone" in page and "completely new account" in page
    assert "Type CLOSE to confirm" in page and 'action="/settings/close"' in page


def test_close_needs_the_word(client, db, me, sent):
    res = client.post("/settings/close", data={"token": _token(client), "confirm": "close it"})
    assert res.status_code == 302 and "/settings/" in res.headers["Location"]
    assert db.rpc_calls == [] and sent == []
    with client.session_transaction() as s:
        assert s["user_id"] == me


def test_close_needs_the_form_token(client, db, me):
    _token(client)
    client.post("/settings/close", data={"token": "forged", "confirm": "CLOSE"})
    client.post("/settings/close", data={"confirm": "CLOSE"})
    assert db.rpc_calls == []


def test_close_calls_function_signs_out_and_emails(client, db, me, sent):
    res = client.post("/settings/close", data={"token": _token(client), "confirm": " close "})
    assert res.status_code == 302 and res.headers["Location"].endswith("/")
    assert db.rpc_calls == [("close_account", {"p_profile_id": me})]
    with client.session_transaction() as s:
        assert "user_id" not in s and "access_token" not in s
    assert len(sent) == 1 and sent[0][0] == "me@example.com"
    assert "Former member" in sent[0][2] and "can't be undone" in sent[0][2]
    assert "no access to your old CrescoPlans" in sent[0][2]


def test_close_failure_keeps_you_signed_in(client, db, me, sent):
    db.rpc_results["close_account"] = Exception("boom")
    client.post("/settings/close", data={"token": _token(client), "confirm": "CLOSE"})
    with client.session_transaction() as s:
        assert s["user_id"] == me
    assert sent == []


def test_close_without_email_still_closes(client, db, me, sent, monkeypatch):
    monkeypatch.setattr(routes, "_signed_in_email", lambda: "")
    client.post("/settings/close", data={"token": _token(client), "confirm": "CLOSE"})
    assert db.rpc_calls and sent == []


def test_close_needs_sign_in(client, db):
    res = client.post("/settings/close", data={"confirm": "CLOSE"})
    assert res.status_code == 302 and db.rpc_calls == []


def test_signed_in_email_reads_supabase_user(monkeypatch):
    fake = SimpleNamespace(auth=SimpleNamespace(get_user=lambda: SimpleNamespace(user=SimpleNamespace(email="a@b.co"))))
    monkeypatch.setattr(routes, "get_supabase", lambda: fake)
    assert routes._signed_in_email() == "a@b.co"


def test_privacy_points_to_self_service_close(client):
    assert "close your account yourself" in client.get("/privacy").get_data(as_text=True)
