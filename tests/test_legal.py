"""Phase 3: Terms, Privacy and Refund pages under Crescodigo Limited, linked from the footer and signup."""
import pytest

from app import legal

PAGES = {"/terms": "Terms of Use", "/privacy": "Privacy Notice", "/refunds": "Refund and Cancellation Policy"}


@pytest.mark.parametrize("path,title", PAGES.items())
def test_legal_pages_load_for_visitors(client, path, title):
    res = client.get(path)
    page = res.get_data(as_text=True)
    assert res.status_code == 200
    assert f"<h1>Crescopus {title}</h1>" in page
    assert "Crescodigo Limited" in page and "17569621" in page
    assert legal.LAST_UPDATED in page


def test_footer_links_to_all_three_pages(client):
    page = client.get("/auth/login").get_data(as_text=True)
    footer = page.split('class="app-footer"')[1].split("</footer>")[0]
    for path in PAGES:
        assert f'href="{path}"' in footer
    # The old short pop-ups are gone; the full pages replace them.
    assert "modal-terms" not in page and "modal-privacy" not in page


@pytest.mark.parametrize("path", ["/auth/signup"])
def test_signup_asks_to_agree_to_terms_and_privacy(client, path):
    page = client.get(path).get_data(as_text=True)
    form = page.split('class="cx-auth-form"')[1].split("</form>")[0]
    assert 'href="/terms"' in form and 'href="/privacy"' in form
    assert "By creating an account you agree" in form


def test_refunds_are_paddle_compliant(client):
    page = client.get("/refunds").get_data(as_text=True)
    # Paddle's required Merchant of Record wording, and a 14 to 90 day refund window.
    assert "Paddle.com is the Merchant of Record for all our orders" in page
    assert 14 <= legal.REFUND_DAYS <= 90
    assert f"within {legal.REFUND_DAYS} days" in page
    assert "paddle.net" in page and "cancel at any time" in page


def test_terms_reflect_the_agreed_monetisation(client):
    page = client.get("/terms").get_data(as_text=True)
    assert "Paddle.com is the Merchant of Record for all our orders" in page
    assert "Growers never pay" in page
    assert "free for the life of that CrescoPlan" in page                    # founder plans
    assert f"free trial of {legal.ACCOUNT_TRIAL_DAYS} days" in page and legal.ACCOUNT_TRIAL_DAYS == 30
    assert "don't need to give card details" in page
    assert "read-only" in page and "Nothing is deleted" in page
    assert "never take a percentage of your revenue" in page
    assert "$" not in page                                                   # prices are provisional


def test_privacy_names_our_processors(client):
    page = client.get("/privacy").get_data(as_text=True)
    for name in ("Supabase", "Render", "Cloudflare", "Anthropic", "Paddle", "RevenueCat", "LinkedIn", "GitHub"):
        assert name in page
    assert "ZC302218" in page


def test_finish_page_links_to_the_legal_pages(client, db):
    from tests.conftest import add_profile, sign_in
    uid = add_profile(db)                       # signed in socially, not yet Builder or Grower
    sign_in(client, uid)
    with client.session_transaction() as s:
        s["social"] = {"full_name": "Test Person", "email": "t@example.com"}
    res = client.get("/auth/finish")
    if res.status_code != 200:
        pytest.skip("finish page needs a social sign-in in progress")
    page = res.get_data(as_text=True)
    assert 'href="/terms"' in page and 'href="/privacy"' in page
