"""Phase 7: pausing a CrescoPlan needs both partners; either can resume."""
import pytest

from app import attention, emailer
from tests.conftest import BUILDER, GROWER, add_profile, sign_in

PID = "33333333-3333-4333-8333-333333333333"
LISTING = "44444444-4444-4444-8444-444444444444"


@pytest.fixture()
def sent(monkeypatch):
    out = []
    monkeypatch.setattr(emailer, "send", lambda to, subject, text, html=None, **k: out.append((to, subject, text)) or True)
    monkeypatch.setattr(attention, "email_of", lambda pid: f"{pid}@example.com")
    return out


@pytest.fixture()
def pair(client, db):
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower")
    db.rows("listings").append({"id": LISTING, "developer_id": BUILDER, "title": "Appy"})
    db.rows("partnerships").append({"id": PID, "status": "formalised", "listing_id": LISTING,
                                    "developer_id": BUILDER, "grower_id": GROWER,
                                    "started_at": "2026-12-01T00:00:00+00:00", "listings": {"title": "Appy"}})
    db.rows("cresco_plans").append({"id": "plan1", "partnership_id": PID, "version": 1, "plan_signoffs": []})
    sign_in(client, BUILDER)
    return db


def _p(db):
    return db.rows("partnerships")[0]


def test_request_needs_partner_to_agree(client, pair, sent):
    client.post(f"/partnerships/{PID}/pause", data={"pause_reason": "Holiday"})
    p = _p(pair)
    assert p["status"] == "formalised"  # not paused yet
    assert p["pause_requested_by"] == BUILDER and p["pause_reason"] == "Holiday"
    assert [s[1] for s in sent] == ["Bea Builder asked to pause your CrescoPlan"]
    assert sent[0][0] == f"{GROWER}@example.com" and f"/partnerships/{PID}#pause" in sent[0][2]

    # The requester can't agree to their own request.
    client.post(f"/partnerships/{PID}/pause/respond", data={"answer": "agree"})
    assert _p(pair)["status"] == "formalised"


def test_partner_sees_request_and_agrees(client, pair, sent):
    client.post(f"/partnerships/{PID}/pause", data={})
    sign_in(client, GROWER)
    home = client.get("/dashboard/").get_data(as_text=True)
    assert "Pause request" in home
    page = client.get(f"/plans/{PID}").get_data(as_text=True)
    assert "Your partner asked to pause this CrescoPlan" in page and "Agree to pause" in page

    client.post(f"/partnerships/{PID}/pause/respond", data={"answer": "agree"})
    p = _p(pair)
    assert p["status"] == "paused" and p["paused_from"] == "formalised" and p["pause_requested_by"] is None
    assert "Pause request" not in client.get("/dashboard/").get_data(as_text=True)


def test_decline_keeps_plan_active(client, pair, sent):
    client.post(f"/partnerships/{PID}/pause", data={})
    sign_in(client, GROWER)
    client.post(f"/partnerships/{PID}/pause/respond", data={"answer": "decline"})
    p = _p(pair)
    assert p["status"] == "formalised" and p["pause_requested_by"] is None


def test_requester_can_withdraw(client, pair, sent):
    client.post(f"/partnerships/{PID}/pause", data={})
    client.post(f"/partnerships/{PID}/pause/cancel")
    assert _p(pair)["pause_requested_by"] is None


def _paused(db):
    _p(db).update(status="paused", paused_from="exploring", paused_at="2026-12-10T00:00:00+00:00")


def test_paused_messages_stay_open(client, pair, sent):
    _paused(pair)
    page = client.get(f"/partnerships/{PID}").get_data(as_text=True)
    assert "This CrescoPlan is paused" in page and "Write a message" in page
    client.post(f"/partnerships/{PID}/messages", data={"body": "Still here"})
    assert len(pair.rows("messages")) == 1


def test_paused_plan_and_ledger_are_frozen(client, pair, sent):
    _paused(pair)
    res = client.get(f"/plans/{PID}/edit")
    assert res.status_code == 302 and f"/plans/{PID}" in res.headers["Location"]
    res = client.get(f"/ledger/{PID}/new", follow_redirects=True)
    assert "paused" in res.get_data(as_text=True)
    page = client.get(f"/plans/{PID}").get_data(as_text=True)
    assert "Edit goals" not in page and "has ended" not in page


def test_either_partner_resumes_to_previous_state(client, pair, sent):
    _paused(pair)
    sign_in(client, GROWER)
    client.post(f"/partnerships/{PID}/resume")
    p = _p(pair)
    assert p["status"] == "exploring" and p["paused_from"] is None and p["resumed_at"]
    assert [s[1] for s in sent] == ["Gus Grower resumed your CrescoPlan"]


def test_resume_respects_limit_hook(client, pair, sent, monkeypatch):
    from app.partnerships import routes
    monkeypatch.setattr(routes, "can_resume", lambda p: (False, "No free slot on your plan."))
    _paused(pair)
    client.post(f"/partnerships/{PID}/resume")
    assert _p(pair)["status"] == "paused"


def test_paused_plans_listed_but_not_active(client, pair, sent):
    _paused(pair)
    _p(pair)["cresco_plans"] = {"id": "plan1", "version": 1, "plan_signoffs": []}
    from app.plans.routes import plan_summaries
    from app.extensions import get_supabase
    with client.application.test_request_context():
        items = plan_summaries(get_supabase(), {"id": BUILDER})
    assert items[0]["state"] == ("paused", "Paused") and not items[0]["active"] and items[0]["open"]
    assert "Paused" in client.get("/partnerships/").get_data(as_text=True)


def test_ended_plan_cannot_be_paused(client, pair, sent):
    _p(pair)["status"] = "ended"
    client.post(f"/partnerships/{PID}/pause", data={})
    assert not _p(pair).get("pause_requested_by")


def test_outsider_cannot_pause(client, pair, sent):
    other = add_profile(pair, grower=True)
    sign_in(client, other)
    client.post(f"/partnerships/{PID}/pause", data={})
    assert not _p(pair).get("pause_requested_by")


def test_migration_file():
    sql = open("sql/migration_pause.sql").read()
    assert "pause_requested_by" in sql and "paused_plan_guard" in sql and "withdraw_card" in sql
