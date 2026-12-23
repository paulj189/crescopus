"""List your Opus: apps, products, services and businesses."""
import pathlib

import pytest

from app import listing_types
from app.constants import GROWTH_TAGS
from tests.conftest import BUILDER, GROWER, add_profile, sign_in

ROOT = pathlib.Path(__file__).resolve().parent.parent
LID = "55555555-5555-4555-8555-555555555551"


@pytest.fixture()
def people(db):
    add_profile(db, BUILDER, builder=True, full_name="Bea Builder")
    add_profile(db, GROWER, grower=True, full_name="Gus Grower")
    return db


def _listing(db, lid=LID, title="Loaf", **extra):
    builder = next(p for p in db.rows("profiles") if p["id"] == BUILDER)
    row = {"id": lid, "developer_id": BUILDER, "title": title, "withdrawn_at": None, "created_at": "2026-12-01",
           "profiles": dict(builder, profile_verifications=[]), **extra}
    db.rows("listings").append(row)
    return row


FORM = {"title": "Loaf", "category": "Food", "platform": "ios", "sells_where": "Village shop", "location": "Henley"}


@pytest.mark.parametrize("kind,platform,sells,location", [
    ("app", "ios", None, None),
    ("product", None, "Village shop", None),
    ("service", None, "Village shop", "Henley"),
    ("business", None, "Village shop", "Henley"),
])
def test_new_listing_saves_only_its_types_fields(client, people, kind, platform, sells, location):
    sign_in(client, BUILDER)
    res = client.post("/listings/new", data={**FORM, "listing_type": kind})
    row = people.rows("listings")[0]
    assert res.status_code == 302 and res.headers["Location"].endswith(f"/browse/opus/{row['id']}/edit")
    assert (row["listing_type"], row["platform"], row["sells_where"], row["location"]) == (kind, platform, sells, location)


@pytest.mark.parametrize("kind", [None, "yacht"])
def test_new_listing_needs_a_real_type_and_keeps_what_was_typed(client, people, kind):
    sign_in(client, BUILDER)
    html = client.post("/listings/new", data={**FORM, **({"listing_type": kind} if kind else {})}).get_data(as_text=True)
    assert people.rows("listings") == []
    assert "Please choose what" in html and 'value="Village shop"' in html


def test_editing_changes_type_and_drops_app_only_tag(client, people):
    row = _listing(people, listing_type="app", platform="ios", revenuecat_project_key="keep-me")
    sign_in(client, BUILDER)
    client.post(f"/browse/opus/{LID}/edit", data={**FORM, "full_name": "Bea", "listing_type": "service",
                                                  "needs_tags": ["app_store_growth", "local_marketing"]})
    assert row["listing_type"] == "service" and row["platform"] is None and row["location"] == "Henley"
    assert row["needs_tags"] == ["local_marketing"]
    assert row["revenuecat_project_key"] == "keep-me"   # no longer on the form, so never wiped


def test_edit_page_has_types_and_no_revenuecat_field(client, people):
    _listing(people, listing_type="product")
    sign_in(client, BUILDER)
    html = client.get(f"/browse/opus/{LID}/edit").get_data(as_text=True)
    assert 'value="product" data-label="Product" checked' in html
    assert 'data-types="app"><input type="checkbox" name="needs_tags" value="app_store_growth"' in html
    assert "RevenueCat" not in html


def test_browse_filters_by_type(client, people):
    _listing(people, title="Tide App")                      # from before types existed
    _listing(people, "l2", "Dog Walks", listing_type="service")
    html = client.get("/browse/").get_data(as_text=True)
    assert "Tide App" in html and "Dog Walks" in html
    assert 'name="type" value="app"' in html and 'name="type" value="service"' in html
    assert 'name="type" value="business"' not in html       # nothing listed, so not offered
    html = client.get("/browse/?type=service").get_data(as_text=True)
    assert "Dog Walks" in html and "Tide App" not in html


def test_type_filter_hidden_when_only_one_type(client, people):
    _listing(people, listing_type="app")
    assert 'name="type"' not in client.get("/browse/").get_data(as_text=True)


def test_card_shows_type_and_details(client, people):
    _listing(people, listing_type="business", category="Bakery", sells_where="High street", location="Henley")
    html = client.get(f"/browse/opus/{LID}").get_data(as_text=True)
    assert '<span class="cu-type-badge">Business</span>' in html
    assert "Bakery · High street · Henley" in html


@pytest.mark.parametrize("old,new", [("", ""), ("/edit", "/edit"), ("/withdraw", "/withdraw"), ("?partial=1", "?partial=1")])
def test_old_app_links_redirect(client, old, new):
    res = client.get(f"/browse/app/{LID}{old}")
    assert res.status_code == 301 and res.headers["Location"].endswith(f"/browse/opus/{LID}{new}")


def test_migration_matches_the_code():
    sql = (ROOT / "sql/migration_opus_types.sql").read_text()
    for value, _ in listing_types.LISTING_TYPES:
        assert f"'{value}'" in sql
    tag_sql = sql + (ROOT / "sql/migration_tag_options.sql").read_text()
    for slug, label in GROWTH_TAGS:
        assert f"('{slug}'" in tag_sql and f"'{label}'" in tag_sql


def test_equity_is_switched_off_but_kept_on_cards_that_have_it(monkeypatch):
    from app import tags
    monkeypatch.setattr(tags, "_cache", {"at": tags.time.time(), "rows": tags._fallback_rows()})
    assert "equity" not in dict(tags.builder_offers()) and "equity" not in dict(tags.grower_needs())
    assert dict(tags.builder_offers(keep=["equity"]))["equity"] == "Equity (retired)"
    assert tags.labels()["equity"] == "Equity"
