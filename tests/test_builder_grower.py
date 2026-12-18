"""Phase 6: builder and grower experience."""
import pytest

from tests.conftest import BUILDER, GROWER, add_profile, sign_in

APP1 = "33333333-3333-4333-8333-333333333331"
APP2 = "33333333-3333-4333-8333-333333333332"
GONE = "33333333-3333-4333-8333-333333333333"
REQ = "44444444-4444-4444-8444-444444444444"


def _listing(db, lid, title, withdrawn=None, created="2026-12-01"):
    builder = next(p for p in db.rows("profiles") if p["id"] == BUILDER)
    db.rows("listings").append({"id": lid, "developer_id": BUILDER, "title": title, "tagline": f"{title} tagline",
                                "withdrawn_at": withdrawn, "created_at": created,
                                "profiles": dict(builder, profile_verifications=[])})


@pytest.fixture()
def people(db):
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower", bio="I grow apps")
    return db


# ---- Home ---------------------------------------------------------------------
def test_builder_home_list_your_app_first(client, people):
    sign_in(client, BUILDER)
    html = client.get("/dashboard/").get_data(as_text=True)
    assert "List your app" in html
    assert html.index("List your app") < html.index("Needs your attention")


def test_builder_home_with_apps_says_list_another(client, people):
    _listing(people, APP1, "Appy")
    sign_in(client, BUILDER)
    html = client.get("/dashboard/").get_data(as_text=True)
    assert "List another app" in html
    assert html.index("List another app") < html.index("Needs your attention")


@pytest.mark.parametrize("who,heading", [(BUILDER, "Your cards"), (GROWER, "Your card")])
def test_home_cards_before_plans(client, people, who, heading):
    sign_in(client, who)
    html = client.get("/dashboard/").get_data(as_text=True)
    assert html.index(heading) < html.index("My CrescoPlans</h2>")


def test_grower_home_has_no_list_your_app(client, people):
    sign_in(client, GROWER)
    assert "List your app" not in client.get("/dashboard/").get_data(as_text=True)


# ---- Browse by role -----------------------------------------------------------
def test_grower_sees_only_builders(client, people):
    sign_in(client, GROWER)
    html = client.get("/browse/?tab=growers").get_data(as_text=True)
    assert 'aria-label="Browse"' not in html  # no tab switcher
    assert "Search apps" in html


def test_builder_sees_only_growers(client, people):
    sign_in(client, BUILDER)
    html = client.get("/browse/").get_data(as_text=True)
    assert 'aria-label="Browse"' not in html
    assert "Search growers" in html and "Gus Grower" in html


def test_visitor_sees_both_tabs(client, people):
    html = client.get("/browse/").get_data(as_text=True)
    assert 'aria-label="Browse"' in html


def test_same_role_browse_setting(app, client, people):
    app.config["SAME_ROLE_BROWSE"] = True
    sign_in(client, BUILDER)
    html = client.get("/browse/?tab=builders").get_data(as_text=True)
    assert 'aria-label="Browse"' in html and "Search apps" in html


def test_both_roles_see_both_tabs(client, db):
    add_profile(db, BUILDER, builder=True, grower=True)
    sign_in(client, BUILDER)
    assert 'aria-label="Browse"' in client.get("/browse/").get_data(as_text=True)


# ---- Other apps by this builder ------------------------------------------------
def test_app_card_lists_other_live_apps(client, people):
    _listing(people, APP1, "Appy")
    _listing(people, APP2, "Second App")
    _listing(people, GONE, "Old App", withdrawn="2026-12-02")
    html = client.get(f"/browse/app/{APP1}").get_data(as_text=True)
    assert "Other apps by this builder" in html
    assert "Second App" in html and f"/browse/app/{APP2}" in html
    assert "Old App" not in html


def test_app_card_without_other_apps(client, people):
    _listing(people, APP1, "Appy")
    assert "Other apps by this builder" not in client.get(f"/browse/app/{APP1}").get_data(as_text=True)


# ---- Connection request page ----------------------------------------------------
def _request(db, from_grower=True, status="pending"):
    db.rows("connection_requests").append({
        "id": REQ, "listing_id": APP1, "grower_id": GROWER,
        "initiated_by": GROWER if from_grower else BUILDER, "message": "Shall we?", "status": status})


def test_request_from_grower_shows_full_card(client, people):
    _listing(people, APP1, "Appy")
    _request(people, from_grower=True)
    sign_in(client, BUILDER)
    html = client.get(f"/connect/{REQ}/respond").get_data(as_text=True)
    assert "Accept: start a CrescoPlan (no obligation)" in html
    assert "cu-profile" in html and "I grow apps" in html  # the grower's card itself
    assert 'data-close' not in html  # no popup close button on the page


def test_request_from_builder_shows_app_card(client, people):
    _listing(people, APP1, "Appy")
    _listing(people, APP2, "Second App")
    _request(people, from_grower=False)
    sign_in(client, GROWER)
    html = client.get(f"/connect/{REQ}/respond").get_data(as_text=True)
    assert "Accept: start a CrescoPlan (no obligation)" in html
    assert "Their app card" in html and "Appy tagline" in html
    assert "Other apps by this builder" in html


def test_answered_request_has_no_accept_button(client, people):
    _listing(people, APP1, "Appy")
    _request(people, status="accepted")
    sign_in(client, BUILDER)
    html = client.get(f"/connect/{REQ}/respond").get_data(as_text=True)
    assert "no obligation" not in html


def test_accept_still_starts_exploring_plan(client, people):
    _listing(people, APP1, "Appy")
    _request(people)
    sign_in(client, BUILDER)
    res = client.post(f"/connect/{REQ}/accept")
    assert res.status_code == 302 and "/plans/" in res.headers["Location"]
    assert people.rows("partnerships")[0]["status"] == "exploring"


def test_builder_home_always_says_your_cards(client, people):
    sign_in(client, BUILDER)
    _listing(people, APP1, "Appy")
    assert "Your cards</h2>" in client.get("/dashboard/").get_data(as_text=True)


# ---- Active CrescoPlans badge ---------------------------------------------------
def _plan(db, status, lid=APP1):
    import uuid
    db.rows("partnerships").append({"id": str(uuid.uuid4()), "listing_id": lid, "status": status, "developer_id": BUILDER,
                                    "grower_id": GROWER, "started_at": "2026-12-01T00:00:00+00:00", "listings": {"title": "Appy"}})


def test_badge_counts_only_active_plans(client, people):
    _listing(people, APP1, "Appy")
    _plan(people, "exploring")
    _plan(people, "formalised")
    _plan(people, "ended")
    _plan(people, "paused")
    _plan(people, "disconnected")
    sign_in(client, GROWER)
    grid = client.get("/browse/").get_data(as_text=True)
    assert "2 active CrescoPlans" in grid
    card = client.get(f"/browse/app/{APP1}").get_data(as_text=True)
    assert "2 active CrescoPlans" in card
    assert "Builders can work with several growers. You're welcome to apply." in card
    assert "Gus Grower" not in card  # partners are never named


def test_badge_singular(client, people):
    _listing(people, APP1, "Appy")
    _plan(people, "formalised")
    assert "1 active CrescoPlan<" in client.get("/browse/").get_data(as_text=True)


def test_no_badge_without_active_plans(client, people):
    _listing(people, APP1, "Appy")
    _plan(people, "ended")
    assert "active CrescoPlan" not in client.get("/browse/").get_data(as_text=True)
    card = client.get(f"/browse/app/{APP1}").get_data(as_text=True)
    assert "active CrescoPlan" not in card and "welcome to apply" not in card
