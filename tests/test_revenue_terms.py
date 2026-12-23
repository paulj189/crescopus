"""Revenue terms for every type of Opus: which revenue is shared, evidence and starting points."""
import pytest

from app.ledger import ai_summary
from app.revenue.routes import DEFAULT_TERMS, missing_detail, parse_terms, plain_english, starting_terms
from tests.conftest import BUILDER, GROWER, add_profile, sign_in

PID = "66666666-6666-4666-8666-666666666661"
URL = f"/revenue/{PID}"


@pytest.fixture()
def plan(db):
    """Returns a function that sets up a CrescoPlan for a listing of the given type."""
    add_profile(db, BUILDER, builder=True, full_name="Bea")
    add_profile(db, GROWER, grower=True, full_name="Gus")
    db.rpc_results["save_revenue_agreement"] = 1

    def make(kind, terms=None):
        db.rows("partnerships").append({
            "id": PID, "developer_id": BUILDER, "grower_id": GROWER, "listing_id": "l1", "status": "exploring",
            "started_at": "2026-12-20", "free_for_life": True,
            "listings": {"id": "l1", "title": "Loaf", "listing_type": kind},
            "cresco_plans": [{"id": "cp1", "ledger_currency": "GBP", "version": 1}]})
        if terms is not None:
            db.rows("revenue_agreements").append({"id": "a1", "partnership_id": PID, "version": 1, "terms": terms,
                                                  "updated_by": BUILDER, "updated_at": "2026-12-20",
                                                  "revenue_signoffs": []})
    return make


def _saved(db):
    return [p for n, p in db.rpc_calls if n == "save_revenue_agreement"]


@pytest.mark.parametrize("kind,scope,basis,rofr", [
    ("app", "all", "net", True), ("product", "all", "profit", True),
    ("service", "introduced", "net", False), ("business", "baseline", "net", False)])
def test_starting_points(kind, scope, basis, rofr):
    t = starting_terms(kind)
    assert (t["scope"], t["basis"], t["rofr"]) == (scope, basis, rofr) and t["evidence"]


def test_first_draft_uses_the_types_starting_point(client, db, plan):
    plan("business")
    sign_in(client, BUILDER)
    html = client.get(URL + "/edit").get_data(as_text=True)
    assert 'name="scope" value="baseline" checked' in html
    assert "App Store" not in html and "Apple" not in html


def test_app_keeps_the_store_calculator(client, db, plan):
    plan("app")
    sign_in(client, BUILDER)
    html = client.get(URL + "/edit").get_data(as_text=True)
    assert 'id="rv-ios"' in html and 'name="scope" value="all" checked' in html


@pytest.mark.parametrize("form,message", [
    ({"scope": "baseline"}, "enter the monthly baseline"),
    ({"scope": "introduced", "intro_how": "  "}, "which sales the grower brought in")])
def test_chosen_scope_needs_its_detail(client, db, plan, form, message):
    plan("service")
    sign_in(client, BUILDER)
    html = client.post(URL + "/edit", data={**form, "base_version": "0", "confirm": "1"}).get_data(as_text=True)
    assert message in html and 'data-start-step="0"' in html and not _saved(db)


def test_saving_keeps_only_the_chosen_scopes_detail(client, db, plan):
    plan("service")
    sign_in(client, BUILDER)
    client.post(URL + "/edit", data={"scope": "introduced", "intro_how": "Code GUS10", "baseline": "500",
                                     "evidence": "Invoices", "base_version": "0", "confirm": "1"})
    terms = _saved(db)[0]["p_terms"]
    assert (terms["scope"], terms["intro_how"], terms["baseline"], terms["evidence"], terms["kind"]) == (
        "introduced", "Code GUS10", 0, "Invoices", "service")


@pytest.mark.parametrize("bad", ["nan", "inf", "-5", "abc"])
def test_odd_baselines_are_refused(bad):
    assert missing_detail(parse_terms({"scope": "baseline", "baseline": bad}))


def test_terms_saved_before_the_choice_existed_mean_all_revenue(client, db, plan):
    old = {k: v for k, v in DEFAULT_TERMS.items() if k not in ("scope", "baseline", "intro_how", "evidence")}
    plan("business", old)           # even if the listing is now a business
    sign_in(client, GROWER)
    html = client.get(URL).get_data(as_text=True)
    assert "All revenue" in html and "Not specified" in html and "store and payment fees" in html


def test_plain_english():
    text = plain_english({**starting_terms("business"), "baseline": 2000}, "Bea", "Gus", "Loaf", "£", "business")
    assert "after payment fees and refunds, counting only the amount above £2,000 a month." in text
    assert "Bea shares this evidence monthly: Monthly sales report or accounts summary." in text
    assert "statement" not in text and "stores" not in text and "first chance to buy" not in text
    text = plain_english({**starting_terms("service"), "intro_how": "code GUS10."}, "Bea", "Gus", "Loaf", "£", "service")
    assert "counting only sales Gus brings in." in text and "identified by: code GUS10. " in text


def test_dispute_prompt_includes_type_and_revenue_terms():
    ctx = {"partnership": {"developer_id": BUILDER, "grower_id": GROWER}, "currency": "GBP",
           "name_of_role": {"builder": "Bea", "grower": "Gus"}, "listing": {"title": "Loaf", "listing_type": "product"}}
    rates = {"builder": {"current": None}, "grower": {"current": None}}
    prompt = ai_summary.build_prompt(ctx, {"reason": "x"}, [], [], rates, revenue_terms="Agreed by both: Gus receives 25%.")
    assert "growing: product." in prompt and "<revenue_terms>\nAgreed by both: Gus receives 25%." in prompt
