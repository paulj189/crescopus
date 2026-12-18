"""Phase 2 naming: CrescoPlan, the Goals tab, the "exploring" state and Crescodigo Limited."""
import pathlib

import pytest

from app.constants import ACTIVE_STATUSES, EXPLORING
from tests.conftest import BUILDER, GROWER, add_profile, sign_in

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture()
def connected(client, db):
    """A builder's app, a grower's request for it, accepted by the builder."""
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower")
    db.rows("listings").append({"id": "l1", "developer_id": BUILDER, "title": "TideTrack",
                                "tagline": "Tide times", "withdrawn_at": None, "created_at": "2026-12-01"})
    db.rows("connection_requests").append({"id": "r1", "listing_id": "l1", "grower_id": GROWER,
                                           "initiated_by": GROWER, "status": "pending"})
    sign_in(client, BUILDER)
    res = client.post("/connect/r1/accept")
    partnership = db.rows("partnerships")[0]
    partnership.setdefault("started_at", "2026-12-18T10:00:00+00:00")   # a database default
    return partnership, res


def test_accepted_request_starts_an_exploring_plan(connected):
    partnership, res = connected
    assert partnership["status"] == EXPLORING == "exploring"
    assert res.status_code == 302 and f"/plans/{partnership['id']}" in res.headers["Location"]


def test_old_trial_plans_still_count_as_active():
    assert {"exploring", "formalised", "trial"} == set(ACTIVE_STATUSES)


def test_plan_tabs_are_goals_revenue_ledger_messages(client, db, connected):
    partnership, _ = connected
    # In Supabase a trigger creates the empty plan when the partnership is inserted.
    db.rows("cresco_plans").append({"id": "cp1", "partnership_id": partnership["id"], "version": 1})
    page = client.get(f"/plans/{partnership['id']}").get_data(as_text=True)
    tabs = page.split('class="cx-cresco-tabs"')[1].split("</nav>")[0]
    labels = [a.split(">", 1)[1].split("<")[0] for a in tabs.split("<a ")[1:]]
    assert labels == ["Goals", "Revenue", "Ledger", "Messages"]
    assert 'aria-current="page">Goals<' in tabs


@pytest.mark.parametrize("path", ["/dashboard/", "/plans/", "/partnerships/"])
def test_members_see_crescoplans_not_crescos(client, db, path):
    add_profile(db, BUILDER, builder=True)
    sign_in(client, BUILDER)
    page = client.get(path).get_data(as_text=True)
    assert "My CrescoPlans" in page
    assert "Crescos" not in page and "A Cresco " not in page


def test_footer_and_terms_name_crescodigo_limited(client):
    page = client.get("/").get_data(as_text=True)
    assert "&copy; 2026 Crescodigo Limited" in page
    assert "Paul Johnson" not in page
    # Terms, the AI disclaimer and data requests now live on the full legal pages (phase 3).
    for path in ("/terms", "/privacy", "/refunds"):
        legal_page = client.get(path).get_data(as_text=True)
        assert "Crescodigo Limited" in legal_page and "Paul Johnson" not in legal_page


def test_no_personal_owner_name_left_in_app_or_terms():
    files = [p for p in (ROOT / "app").rglob("*") if p.suffix in {".py", ".html", ".js"}
             and "vendor" not in p.parts] + [ROOT / "md" / "TERMS_DRAFT.md"]
    assert not [str(p) for p in files if "Paul Johnson" in p.read_text(errors="ignore")]
