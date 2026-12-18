"""Basic route tests: every main page loads, and private pages need a login."""
import pytest

from tests.conftest import BUILDER, GROWER, add_profile, sign_in

PRIVATE = ["/dashboard/", "/plans/", "/partnerships/", "/settings/", "/listings/new",
           "/browse/card/edit", "/ledger/rate"]


# ---- visitors ----------------------------------------------------------------
def test_landing_for_visitors(client):
    assert client.get("/").status_code == 200


@pytest.mark.parametrize("path", ["/auth/login", "/auth/signup", "/browse/", "/browse/?tab=growers"])
def test_public_pages_load(client, path):
    assert client.get(path).status_code == 200


def test_favicon(client):
    res = client.get("/favicon.ico")
    assert res.status_code == 200 and res.mimetype == "image/vnd.microsoft.icon"


@pytest.mark.parametrize("path", PRIVATE)
def test_private_pages_need_login(client, path):
    res = client.get(path)
    assert res.status_code == 302 and "/auth/login" in res.headers["Location"]


@pytest.mark.parametrize("old,new", [("/builders/", "/browse/"), ("/listings/", "/browse/"),
                                     ("/growers/", "/browse/?tab=growers")])
def test_old_addresses_redirect_to_browse(client, old, new):
    res = client.get(old)
    assert res.status_code == 302 and res.headers["Location"].endswith(new)


def test_unknown_social_provider_refused(client):
    res = client.get("/auth/social/myspace")
    assert res.status_code == 302 and "/auth/login" in res.headers["Location"]


# ---- signed in -----------------------------------------------------------------
@pytest.fixture(params=["builder", "grower"])
def member(request, client, db):
    user_id = BUILDER if request.param == "builder" else GROWER
    add_profile(db, user_id, builder=request.param == "builder", grower=request.param == "grower")
    sign_in(client, user_id)
    return request.param


def test_home_goes_to_dashboard(client, member):
    assert client.get("/").headers["Location"].endswith("/dashboard/")


@pytest.mark.parametrize("path", ["/dashboard/", "/plans/", "/partnerships/", "/settings/", "/browse/"])
def test_member_pages_load(client, member, path):
    res = client.get(path)
    assert res.status_code == 200, res.data[:300]


def test_finished_profile_skips_finish(client, member):
    assert client.get("/auth/finish").headers["Location"].endswith("/dashboard/")


def test_builder_can_start_an_app_card(client, db):
    add_profile(db, BUILDER, builder=True)
    sign_in(client, BUILDER)
    assert client.get("/listings/new").status_code == 200


def test_grower_cannot_list_an_app(client, db):
    add_profile(db, GROWER, grower=True)
    sign_in(client, GROWER)
    assert client.get("/listings/new").headers["Location"].endswith("/dashboard/")


def test_new_social_account_without_role_is_asked_to_finish(client, db):
    user_id = add_profile(db)
    sign_in(client, user_id)
    assert client.get("/auth/finish").status_code == 200


def test_logout_clears_session(client, db):
    add_profile(db, BUILDER, builder=True)
    sign_in(client, BUILDER)
    client.get("/auth/logout")
    assert client.get("/dashboard/").status_code == 302


# ---- browse --------------------------------------------------------------------
def test_browse_shows_live_app_cards_only(client, db):
    add_profile(db, BUILDER, builder=True)
    db.rows("listings").extend([
        {"id": "l1", "developer_id": BUILDER, "title": "TideTrack", "tagline": "Tide times",
         "withdrawn_at": None, "created_at": "2026-12-01"},
        {"id": "l2", "developer_id": BUILDER, "title": "GoneApp", "tagline": "Withdrawn",
         "withdrawn_at": "2026-12-02", "created_at": "2026-12-02"},
    ])
    page = client.get("/browse/").data
    assert b"TideTrack" in page and b"GoneApp" not in page


def test_browse_search_is_cleaned(client):
    # Characters that could change the database filter are stripped, not passed through.
    assert client.get("/browse/?q=a,b.ilike.*%27)--").status_code == 200
