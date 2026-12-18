"""Shared fixtures. Supabase is replaced by tests/fake_supabase.py, so `pytest` needs no
network, database or real keys."""
import os
import uuid

import pytest

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
os.environ.setdefault("SUPABASE_SECRET_KEY", "sb_secret_test")

from app import create_app  # noqa: E402
from tests.fake_supabase import FakeSupabase  # noqa: E402

BUILDER = "00000000-0000-4000-8000-000000000001"
GROWER = "00000000-0000-4000-8000-000000000002"


@pytest.fixture()
def db(monkeypatch):
    """The fake database every Supabase client in the app talks to during a test."""
    fake = FakeSupabase()
    monkeypatch.setattr("app.extensions.create_client", lambda *a, **k: fake)
    monkeypatch.setattr("app.extensions._supabase_admin", fake)
    monkeypatch.setattr("app.auth.routes.create_client", lambda *a, **k: fake)
    return fake


@pytest.fixture()
def app(db):
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test")
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


def add_profile(db, user_id=None, builder=False, grower=False, **extra):
    user_id = user_id or str(uuid.uuid4())
    db.rows("profiles").append({
        "id": user_id, "full_name": extra.pop("full_name", "Test Person"),
        "is_developer": builder, "is_grower": grower, "country": "GB", **extra,
    })
    return user_id


def sign_in(client, user_id):
    with client.session_transaction() as s:
        s["user_id"] = user_id


@pytest.fixture(autouse=True)
def _fresh_tags():
    """The Needs/Offers tag list is cached for 5 minutes; start each test without it."""
    from app import tags
    tags._cache.update(at=0.0, rows=None)
