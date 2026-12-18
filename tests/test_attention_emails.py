"""Phase 5: attention emails, the message throttle and the Settings switch."""
import pytest

from app import attention, emailer
from tests.conftest import BUILDER, GROWER, add_profile, sign_in

PID = "11111111-1111-4111-8111-111111111111"
LISTING = "22222222-2222-4222-8222-222222222222"


@pytest.fixture()
def sent(monkeypatch):
    out = []
    monkeypatch.setattr(emailer, "send", lambda to, subject, text, html=None, **k: out.append((to, subject, text)) or True)
    monkeypatch.setattr(attention, "email_of", lambda pid: f"{pid}@example.com")
    return out


@pytest.fixture()
def pair(client, db):
    """A builder and grower in an active CrescoPlan; the builder is signed in."""
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower")
    db.rows("listings").append({"id": LISTING, "developer_id": BUILDER, "title": "Appy"})
    db.rows("partnerships").append({"id": PID, "status": "formalised", "listing_id": LISTING,
                                    "developer_id": BUILDER, "grower_id": GROWER,
                                    "started_at": "2026-12-01T00:00:00+00:00", "listings": {"title": "Appy"}})
    sign_in(client, BUILDER)
    return db


def _message(client, body="hi"):
    return client.post(f"/partnerships/{PID}/messages", data={"body": body})


def to_grower(sent):
    return [s for s in sent if s[0] == f"{GROWER}@example.com"]


# ---- messages ----------------------------------------------------------------------
def test_message_emails_partner_once_until_read(client, pair, sent):
    _message(client)
    assert len(to_grower(sent)) == 1
    assert "New message from Bea Builder" == sent[0][1]
    assert f"/partnerships/{PID}#latest" in sent[0][2] and "/settings/#emails" in sent[0][2]

    _message(client, "and again")
    assert len(to_grower(sent)) == 1  # not read yet: no second email

    # The grower reads the conversation after the email...
    pair.rows("message_reads").append({"partnership_id": PID, "profile_id": GROWER,
                                       "last_read_at": "2999-01-01T00:00:00+00:00"})
    _message(client, "third")
    assert len(to_grower(sent)) == 2
    assert len(pair.rows("message_email_notices")) == 1  # one row per person per conversation


def test_no_email_to_the_sender(client, pair, sent):
    _message(client)
    assert not [s for s in sent if s[0] == f"{BUILDER}@example.com"]


def test_switched_off_means_no_email(client, pair, sent):
    next(p for p in pair.rows("profiles") if p["id"] == GROWER)["attention_emails"] = False
    _message(client)
    assert sent == []
    assert pair.rows("message_email_notices") == []


def test_closed_account_gets_no_email(client, pair, sent):
    next(p for p in pair.rows("profiles") if p["id"] == GROWER)["closed_at"] = "2026-12-10"
    _message(client)
    assert sent == []


def test_email_failure_never_breaks_the_action(client, pair, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("email service down")
    monkeypatch.setattr(attention, "email_of", boom)
    res = _message(client)
    assert res.status_code == 302
    assert len(pair.rows("messages")) == 1


# ---- other events --------------------------------------------------------------------
def test_connection_request_emails_the_builder(client, db, sent):
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower")
    db.rows("listings").append({"id": LISTING, "developer_id": BUILDER, "title": "Appy"})
    sign_in(client, GROWER)
    client.post(f"/connect/listing/{LISTING}/new", data={"consent_acknowledged": "1", "message": "Hello"})
    assert [s[:2] for s in sent] == [(f"{BUILDER}@example.com", "Gus Grower wants to start a CrescoPlan with you")]
    assert "Appy" in sent[0][2] and "no obligation" in sent[0][2]


def test_plan_agree_emails_partner_who_has_not_agreed(client, pair, sent):
    pair.rows("cresco_plans").append({"id": "plan1", "partnership_id": PID, "version": 3, "plan_signoffs": []})
    client.post(f"/plans/{PID}/agree", data={"confirm": "1", "version": "3"})
    assert len(to_grower(sent)) == 1
    assert "version 3" in sent[0][2] and "Appy" in sent[0][2] and f"/plans/{PID}" in sent[0][2]


def test_plan_agree_no_email_when_partner_already_agreed(client, pair, sent):
    pair.rows("cresco_plans").append({"id": "plan1", "partnership_id": PID, "version": 3,
                                      "plan_signoffs": [{"profile_id": GROWER, "version": 3}]})
    client.post(f"/plans/{PID}/agree", data={"confirm": "1", "version": "3"})
    assert sent == []


def test_plan_agree_failure_sends_nothing(client, pair, sent):
    pair.rows("cresco_plans").append({"id": "plan1", "partnership_id": PID, "version": 3, "plan_signoffs": []})
    pair.rpc_results["agree_plan"] = Exception("not allowed")
    client.post(f"/plans/{PID}/agree", data={"confirm": "1", "version": "3"})
    assert sent == []


def test_ledger_query_emails_partner(client, pair, sent):
    client.post(f"/ledger/{PID}/e1/query", data={"note": "Which invoice?"})
    assert len(to_grower(sent)) == 1
    assert sent[0][1] == "Bea Builder queried one of your ledger entries"
    assert f"/ledger/{PID}#e-e1" in sent[0][2]


def test_dispute_message_emails_partner(client, pair, sent):
    client.post(f"/ledger/{PID}/disputes/d1/message", data={"body": "Here's the receipt"})
    assert len(to_grower(sent)) == 1
    assert f"/ledger/{PID}/disputes/d1" in sent[0][2]


def test_dispute_message_failure_sends_nothing(client, pair, sent):
    pair.rpc_results["add_dispute_message"] = Exception("closed")
    client.post(f"/ledger/{PID}/disputes/d1/message", data={"body": "Here's the receipt"})
    assert sent == []


def test_every_event_has_wording():
    for subject, sentence in attention.EVENTS.values():
        assert "{who}" in subject and "{title}" in sentence


# ---- Settings switch -----------------------------------------------------------------
def test_settings_switch_saves(client, pair):
    page = client.get("/settings/").get_data(as_text=True)
    assert 'id="emails"' in page and 'name="attention_emails"' in page and "checked" in page
    client.post("/settings/emails", data={})
    assert next(p for p in pair.rows("profiles") if p["id"] == BUILDER)["attention_emails"] is False
    page = client.get("/settings/").get_data(as_text=True)
    assert 'name="attention_emails" value="1" >' in page or 'value="1" checked' not in page
    client.post("/settings/emails", data={"attention_emails": "1"})
    assert next(p for p in pair.rows("profiles") if p["id"] == BUILDER)["attention_emails"] is True


def test_settings_title_is_plain(client, pair):
    page = client.get("/settings/").get_data(as_text=True)
    title = page.split("<title>")[1].split("</title>")[0]
    assert title.strip() == "Account — Crescopus"
    assert page.count('id="close-account"') == 1


# ---- one pending request per app and grower ---------------------------------------------
@pytest.fixture()
def grower_signed_in(client, db):
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower")
    db.rows("listings").append({"id": LISTING, "developer_id": BUILDER, "title": "Appy"})
    sign_in(client, GROWER)
    return db


def test_second_request_while_pending_sends_nothing(client, grower_signed_in, sent):
    form = {"consent_acknowledged": "1", "message": "Hello"}
    client.post(f"/connect/listing/{LISTING}/new", data=form)
    client.post(f"/connect/listing/{LISTING}/new", data=form)
    assert len(grower_signed_in.rows("connection_requests")) == 1
    assert len(sent) == 1


def test_double_click_clash_in_database_sends_nothing(client, grower_signed_in, sent, monkeypatch):
    """Two posts racing past the page check: the unique index refuses the second insert."""
    from tests import fake_supabase
    real = fake_supabase.Query.execute

    def refuse_insert(self):
        if self.table == "connection_requests" and self.action == "insert":
            raise Exception('duplicate key value violates unique constraint "connection_requests_one_pending" (23505)')
        return real(self)
    monkeypatch.setattr(fake_supabase.Query, "execute", refuse_insert)
    res = client.post(f"/connect/listing/{LISTING}/new", data={"consent_acknowledged": "1", "message": "Hello"})
    assert res.status_code == 302 and res.headers["Location"].endswith(f"/connect/listing/{LISTING}/new")
    assert sent == []


def test_migration_adds_one_pending_index():
    from pathlib import Path
    sql = Path("sql/migration_attention_emails.sql").read_text()
    assert "create unique index if not exists connection_requests_one_pending" in sql
    assert "where status = 'pending'" in sql
