"""Phases 9-10: founder period, account trial, plan limits, read-only plans and Paddle."""
import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app import attention, billing, emailer
from app.billing import paddle
from tests.conftest import BUILDER, GROWER, add_profile, sign_in

APP = "55555555-5555-4555-8555-555555555551"
REQ = "66666666-6666-4666-8666-666666666661"
PRICES = {f"PADDLE_PRICE_{t}_{p}": f"pri_{t.lower()}_{p.lower()}"
          for t in ("SOLO", "STUDIO", "UNLIMITED") for p in ("MONTHLY", "YEARLY")}


def _iso(days):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


@pytest.fixture()
def people(db, app, monkeypatch):
    app.config.update(FOUNDER_OPEN=False, FOUNDER_LIMIT=50, PAYMENTS_OPEN=True)
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower")
    db.rows("listings").append({"id": APP, "developer_id": BUILDER, "title": "Appy"})
    monkeypatch.setattr(emailer, "send", lambda *a, **k: True)
    monkeypatch.setattr(attention, "email_of", lambda pid: f"{pid}@example.com")
    return db


def _plan(db, n, status="exploring", free=False):
    pid = str(uuid.uuid4())
    db.rows("partnerships").append({"id": pid, "listing_id": APP, "status": status, "developer_id": BUILDER,
                                    "grower_id": GROWER, "free_for_life": free,
                                    "started_at": f"2026-12-{n:02d}T00:00:00+00:00", "listings": {"title": "Appy"}})
    db.rows("cresco_plans").append({"id": f"plan-{pid}", "partnership_id": pid, "version": 1, "plan_signoffs": []})
    return pid


def _acct(db, **values):
    db.rows("billing_accounts").append({"profile_id": BUILDER, **values})


def _request(db, from_grower=True):
    db.rows("connection_requests").append({"id": REQ, "listing_id": APP, "grower_id": GROWER,
                                           "initiated_by": GROWER if from_grower else BUILDER, "status": "pending"})


# ---- Trial and limits -------------------------------------------------------------
def test_first_plan_starts_trial(client, people, app):
    _request(people)
    sign_in(client, BUILDER)
    res = client.post(f"/connect/{REQ}/accept")
    assert "/plans/" in res.headers["Location"]
    acct = people.rows("billing_accounts")[0]
    assert acct["trial_started_at"] and acct["trial_ends_at"]
    with app.app_context():
        s = billing.status(BUILDER)
    assert s["state"] == "trial" and s["limit"] == billing.TRIAL_LIMIT == 5 and s["used"] == 1
    assert 29 <= s["days_left"] <= 30


def test_trial_limit_blocks_sixth_plan(client, people):
    for n in range(1, 6):
        _plan(people, n)
    _acct(people, trial_started_at=_iso(-1), trial_ends_at=_iso(29))
    _request(people)
    sign_in(client, BUILDER)
    res = client.post(f"/connect/{REQ}/accept")
    assert "/settings/" in res.headers["Location"]
    assert len(people.rows("partnerships")) == 5
    assert people.rows("connection_requests")[0]["status"] == "pending"


def test_grower_accepting_at_limit_tells_builder(client, people, monkeypatch):
    sent = []
    monkeypatch.setattr(emailer, "send", lambda to, subject, text, **k: sent.append((to, subject)) or True)
    _acct(people, trial_started_at=_iso(-40), trial_ends_at=_iso(-10))
    _plan(people, 1)
    _request(people, from_grower=False)
    sign_in(client, GROWER)
    client.post(f"/connect/{REQ}/accept")
    assert len(people.rows("partnerships")) == 1
    assert sent and sent[0][0] == f"{BUILDER}@example.com" and "at your limit" in sent[0][1]


def test_paused_ended_and_free_plans_dont_count(people, app):
    _plan(people, 1, status="paused")
    _plan(people, 2, status="ended")
    _plan(people, 3, free=True)
    keep = _plan(people, 4)
    _acct(people, sub_status="active", plan="solo_monthly", trial_started_at=_iso(-60), trial_ends_at=_iso(-30))
    with app.app_context():
        s = billing.status(BUILDER)
    assert s["used"] == 1 and s["limit"] == 1 and s["read_only_ids"] == []
    assert [p["id"] for p in billing.counted_plans(BUILDER)] == [keep]


def test_over_limit_newest_plans_read_only(client, people, app):
    old, new1, new2 = _plan(people, 1), _plan(people, 2), _plan(people, 3)
    _acct(people, sub_status="active", plan="solo_monthly", trial_started_at=_iso(-60), trial_ends_at=_iso(-30))
    with app.app_context():
        assert billing.status(BUILDER)["read_only_ids"] == [new1, new2]

    sign_in(client, GROWER)
    assert "read-only" not in client.get(f"/plans/{old}").get_data(as_text=True)
    page = client.get(f"/plans/{new1}").get_data(as_text=True)
    assert "This CrescoPlan is read-only for now" in page and "partner's Crescopus account" in page
    res = client.get(f"/plans/{new1}/edit")
    assert res.status_code == 302 and res.headers["Location"].endswith(f"/plans/{new1}")
    res = client.post(f"/revenue/{new1}/agree")
    assert res.headers["Location"].endswith(f"/revenue/{new1}")
    res = client.post(f"/ledger/{new1}/new", data={})
    assert res.headers["Location"].endswith(f"/ledger/{new1}")
    # Messages stay open.
    res = client.post(f"/partnerships/{new1}/messages", data={"body": "Still here"})
    assert any(m.get("partnership_id") == new1 for m in people.rows("messages"))


def test_expired_trial_makes_all_counted_plans_read_only(people, app):
    a = _plan(people, 1)
    free = _plan(people, 2, free=True)
    _acct(people, trial_started_at=_iso(-40), trial_ends_at=_iso(-10))
    with app.app_context():
        s = billing.status(BUILDER)
        assert s["state"] == "expired" and s["limit"] == 0 and s["read_only_ids"] == [a]
        assert not billing.is_read_only(next(p for p in people.rows("partnerships") if p["id"] == free))


def test_payments_closed_keeps_trial_running(people, app):
    _plan(people, 1)
    _acct(people, trial_started_at=_iso(-40), trial_ends_at=_iso(-10))
    app.config["PAYMENTS_OPEN"] = False
    with app.app_context():
        s = billing.status(BUILDER)
    assert s["state"] == "trial" and s["trial_paused"] and s["read_only_ids"] == []


def test_resume_needs_free_slot(client, people):
    _plan(people, 1)
    paused = _plan(people, 2, status="paused")
    people.rows("partnerships")[-1]["paused_from"] = "exploring"
    _acct(people, sub_status="active", plan="solo_monthly", trial_started_at=_iso(-60), trial_ends_at=_iso(-30))
    sign_in(client, BUILDER)
    client.post(f"/partnerships/{paused}/resume")
    assert people.rows("partnerships")[1]["status"] == "paused"


# ---- Founder period ---------------------------------------------------------------
def test_founder_plans_are_free_for_life(client, people, app):
    app.config["FOUNDER_OPEN"] = True
    sign_in(client, BUILDER)
    client.get("/dashboard/")
    assert people.rows("billing_accounts")[0]["founder"] is True
    _request(people)
    client.post(f"/connect/{REQ}/accept")
    p = people.rows("partnerships")[0]
    assert p["free_for_life"] is True
    assert not people.rows("billing_accounts")[0].get("trial_started_at")
    with app.app_context():
        assert billing.status(BUILDER)["used"] == 0
    # Founder badge on the builder's app card.
    people.rows("listings")[0]["profiles"] = dict(people.rows("profiles")[0], profile_verifications=[])
    from app.browse.routes import app_card
    with app.test_request_context():
        assert "Founder member" in app_card(people, APP)["badges"]


def test_founder_cap(client, people, app):
    app.config.update(FOUNDER_OPEN=True, FOUNDER_LIMIT=1)
    people.rows("billing_accounts").append({"profile_id": str(uuid.uuid4()), "founder": True})
    sign_in(client, BUILDER)
    client.get("/dashboard/")
    assert not [a for a in people.rows("billing_accounts") if a["profile_id"] == BUILDER and a.get("founder")]


def _grower_badges(app, db):
    from app.browse.routes import grower_card
    with app.test_request_context():
        return grower_card(db, GROWER)["badges"]


def test_grower_gets_founder_badge_on_saving_card(client, people, app):
    # A full set of builder founders doesn't use up the growers' places.
    app.config.update(FOUNDER_OPEN=True, FOUNDER_LIMIT=1)
    _acct(people, founder=True)
    sign_in(client, GROWER)
    client.get("/dashboard/")
    assert _grower_badges(app, people) == []           # the blank card from sign-up doesn't count
    client.post("/browse/card/edit", data={"full_name": "Gus Grower", "bio": "I grow apps"})
    assert _grower_badges(app, people) == ["Founder member"]
    assert "Founder member" in client.get(f"/browse/grower/{GROWER}").get_data(as_text=True)
    row = next(a for a in people.rows("billing_accounts") if a["profile_id"] == GROWER)
    assert row["grower_founder"] is True and not row.get("founder")
    # The badge stays after the founder period closes.
    app.config["FOUNDER_OPEN"] = False
    assert _grower_badges(app, people) == ["Founder member"]


def test_grower_with_a_card_already_gets_badge_on_home(client, people, app):
    app.config["FOUNDER_OPEN"] = True
    people.rows("profiles")[1]["bio"] = "I grow apps"
    sign_in(client, GROWER)
    client.get("/dashboard/")
    assert _grower_badges(app, people) == ["Founder member"]


@pytest.mark.parametrize("founder_open,taken", [(False, 0), (True, 1)])
def test_no_grower_badge_when_closed_or_full(client, people, app, founder_open, taken):
    app.config.update(FOUNDER_OPEN=founder_open, FOUNDER_LIMIT=1)
    for _ in range(taken):
        people.rows("billing_accounts").append({"profile_id": str(uuid.uuid4()), "grower_founder": True})
    sign_in(client, GROWER)
    client.post("/browse/card/edit", data={"full_name": "Gus Grower", "bio": "I grow apps"})
    client.get("/dashboard/")
    assert _grower_badges(app, people) == []


def test_id_verified_tick_is_not_on_the_founder_badge(people, app):
    people.rows("profiles")[1]["profile_verifications"] = [{"kind": "id"}]
    people.rows("billing_accounts").append({"profile_id": GROWER, "grower_founder": True})
    badges = _grower_badges(app, people)
    assert len(badges) == 2 and badges[-1] == "Founder member"


# ---- Account page and pricing ---------------------------------------------------
def test_account_page_shows_subscribe_buttons(client, people, monkeypatch):
    for k, v in PRICES.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("PADDLE_CLIENT_TOKEN", "test_token")
    _plan(people, 1)
    _acct(people, trial_started_at=_iso(-1), trial_ends_at=_iso(29))
    sign_in(client, BUILDER)
    html = client.get("/settings/").get_data(as_text=True)
    assert "Plan and billing" in html
    assert "Free trial: 28 days left" in html or "Free trial: 29 days left" in html
    for v in PRICES.values():
        assert f'data-plan-price="{v}"' in html
    assert "Paddle.Environment.set('sandbox')" in html


def test_account_page_without_paddle_says_not_ready(client, people):
    _acct(people, trial_started_at=_iso(-40), trial_ends_at=_iso(-10))
    sign_in(client, BUILDER)
    html = client.get("/settings/").get_data(as_text=True)
    assert "Your free trial has ended" in html and 'data-plan-price="' not in html


def test_grower_account_has_no_billing(client, people):
    sign_in(client, GROWER)
    assert "Plan and billing" not in client.get("/settings/").get_data(as_text=True)


def test_pricing_page(client, people):
    html = client.get("/pricing").get_data(as_text=True)
    for words in ("Solo", "Studio", "Unlimited", "$9 a month", "$190 a year", "$39 a month", "Growers never pay"):
        assert words in html


# ---- Paddle webhooks --------------------------------------------------------------
def _signed(client, body, secret="whsec"):
    raw = json.dumps(body).encode()
    ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}:".encode() + raw, hashlib.sha256).hexdigest()
    return client.post("/billing/paddle/webhook", data=raw, headers={"Paddle-Signature": f"ts={ts};h1={sig}"},
                       content_type="application/json")


def _sub_event(status="active", price="pri_studio_monthly", occurred="2026-12-21T10:00:00Z", **data):
    return {"event_id": "evt_1", "event_type": "subscription.created", "occurred_at": occurred,
            "data": {"id": "sub_1", "customer_id": "ctm_1", "status": status,
                     "custom_data": {"profile_id": BUILDER},
                     "items": [{"price": {"id": price}}],
                     "current_billing_period": {"ends_at": "2027-01-21T10:00:00Z"}, **data}}


@pytest.fixture()
def paddle_env(monkeypatch):
    for k, v in PRICES.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("PADDLE_WEBHOOK_SECRET", "whsec")
    monkeypatch.setattr(paddle, "reactivate_customer", lambda *a, **k: None)


def test_webhook_refuses_bad_signature(client, people, paddle_env):
    res = client.post("/billing/paddle/webhook", data=b"{}", headers={"Paddle-Signature": "ts=1;h1=bad"})
    assert res.status_code == 401


def test_webhook_records_subscription(client, people, app, paddle_env):
    _plan(people, 1)
    assert _signed(client, _sub_event()).status_code == 200
    acct = people.rows("billing_accounts")[0]
    assert acct["sub_status"] == "active" and acct["plan"] == "studio_monthly"
    assert acct["paddle_subscription_id"] == "sub_1" and acct["paddle_customer_id"] == "ctm_1"
    with app.app_context():
        s = billing.status(BUILDER)
    assert s["state"] == "active" and s["tier"] == "studio" and s["limit"] == 5


def test_webhook_ignores_stale_event(client, people, paddle_env):
    _signed(client, _sub_event(occurred="2026-12-21T10:00:00Z"))
    old = _sub_event(status="past_due", occurred="2026-12-20T10:00:00Z")
    old["event_type"] = "subscription.updated"
    _signed(client, old)
    assert people.rows("billing_accounts")[0]["sub_status"] == "active"


def test_webhook_cancel_scheduled_then_canceled(client, people, app, paddle_env):
    _signed(client, _sub_event())
    ev = _sub_event(occurred="2026-12-22T10:00:00Z",
                    scheduled_change={"action": "cancel", "effective_at": "2027-01-21T10:00:00Z"})
    ev["event_type"] = "subscription.updated"
    _signed(client, ev)
    with app.app_context():
        assert billing.status(BUILDER)["state"] == "ending"
    ev = _sub_event(status="canceled", occurred="2027-01-21T10:00:01Z")
    ev["event_type"] = "subscription.canceled"
    _signed(client, ev)
    with app.app_context():
        assert not billing.status(BUILDER)["subscribed"]


def test_full_refund_cancels_subscription(people, app, paddle_env, monkeypatch):
    _acct(people, paddle_subscription_id="sub_1", sub_status="active", plan="solo_monthly")
    calls = []
    monkeypatch.setattr(paddle, "cancel_now", lambda acct, http=None: calls.append(acct["paddle_subscription_id"]) or (True, None))
    with app.app_context():
        note = paddle.apply_event({"event_type": "adjustment.updated", "data": {
            "id": "adj_1", "action": "refund", "status": "approved", "type": "full",
            "subscription_id": "sub_1", "transaction_id": "txn_1"}})
    assert calls == ["sub_1"] and "cancelled" in note


def test_close_account_cancels_subscription(client, people, monkeypatch):
    _acct(people, paddle_subscription_id="sub_1", sub_status="active", plan="solo_monthly")
    calls = []
    monkeypatch.setattr(paddle, "cancel_now", lambda acct, http=None: calls.append(acct["paddle_subscription_id"]) or (True, None))
    monkeypatch.setattr("app.settings.routes._signed_in_email", lambda: "")
    sign_in(client, BUILDER)
    with client.session_transaction() as s:
        s["close_token"] = "tok"
    client.post("/settings/close", data={"token": "tok", "confirm": "CLOSE"})
    assert calls == ["sub_1"]


def test_change_plan_same_period_only(client, people, monkeypatch, paddle_env):
    _acct(people, paddle_subscription_id="sub_1", paddle_customer_id="ctm_1", sub_status="active", plan="solo_monthly")
    sent = []
    monkeypatch.setattr(paddle, "change_plan", lambda acct, plan, http=None: sent.append(plan) or (True, None))
    sign_in(client, BUILDER)
    client.post("/billing/plan", data={"plan": "unlimited_yearly"})
    assert sent == []
    client.post("/billing/plan", data={"plan": "unlimited_monthly"})
    assert sent == ["unlimited_monthly"] and people.rows("billing_accounts")[0]["plan"] == "unlimited_monthly"


def test_signature_check():
    raw, ts = b'{"a":1}', int(time.time())
    good = hmac.new(b"s", f"{ts}:".encode() + raw, hashlib.sha256).hexdigest()
    assert paddle.verify_signature(raw, f"ts={ts};h1={good}", "s")
    assert not paddle.verify_signature(raw, f"ts={ts - 1000};h1={good}", "s")
    assert not paddle.verify_signature(raw, f"ts={ts};h1={good}", "other")


@pytest.mark.parametrize("founder_open", [True, False])
def test_landing_pricing_section_matches_billing(app, client, founder_open):
    app.config["FOUNDER_OPEN"] = founder_open
    html = client.get("/").get_data(as_text=True)
    section = html[html.index('<section id="pricing">'):].split("</section>")[0]
    assert "Growers never pay." in section and "30-day free trial" in section and 'href="/pricing"' in section
    assert ("free for life" in section) is founder_open
    assert ("first growers and builders carry a Founder member badge" in section) is founder_open
    assert "Free now" not in html and "doesn't charge anything" not in html
