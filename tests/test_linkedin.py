"""LINKEDIN_LOGIN switches "Continue with LinkedIn" on and off (on unless set to false)."""
import importlib

import pytest


@pytest.mark.parametrize("value,expected", [(None, True), ("true", True), ("1", True),
                                            ("false", False), ("0", False), ("off", False)])
def test_setting_read_from_environment(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("LINKEDIN_LOGIN", raising=False)
    else:
        monkeypatch.setenv("LINKEDIN_LOGIN", value)
    from app import config
    importlib.reload(config)
    assert config.Config.LINKEDIN_LOGIN is expected
    monkeypatch.undo()
    importlib.reload(config)


@pytest.mark.parametrize("page", ["/auth/login", "/auth/signup"])
def test_linkedin_button_shown_when_on(app, client, page):
    app.config["LINKEDIN_LOGIN"] = True
    body = client.get(page).data
    assert b"Continue with LinkedIn" in body and b"Continue with Google" in body


@pytest.mark.parametrize("page", ["/auth/login", "/auth/signup"])
def test_linkedin_button_hidden_when_off(app, client, page):
    app.config["LINKEDIN_LOGIN"] = False
    body = client.get(page).data
    assert b"Continue with LinkedIn" not in body
    assert b"Continue with Google" in body and b"Continue with GitHub" in body


def test_linkedin_sign_in_refused_when_off(app, client):
    app.config["LINKEDIN_LOGIN"] = False
    res = client.get("/auth/social/linkedin")
    assert res.status_code == 302 and "/auth/login" in res.headers["Location"]
    with client.session_transaction() as s:
        assert "oauth_provider" not in s
