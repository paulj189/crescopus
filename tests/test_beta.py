"""Public beta: badge, landing banner, welcome note and feedback links (as Crescontent)."""
import pytest

from tests.conftest import BUILDER, GROWER, add_profile, sign_in


def _page(client, path="/"):
    return client.get(path).get_data(as_text=True)


def test_visitor_sees_badge_banner_and_feedback_link(client):
    html = _page(client)
    assert 'class="cx-beta"' in html and "Crescopus is in public beta" in html
    assert 'data-dismiss-key="beta-banner">' in html  # shown without JavaScript
    assert "mailto:info@crescodigo.com?subject=Crescopus%20beta%20feedback" in html


@pytest.mark.parametrize("founder_open", [True, False])
def test_banner_is_a_short_welcome_without_pricing(app, client, founder_open):
    app.config["FOUNDER_OPEN"] = founder_open
    html = _page(client)
    banner = html[html.index('class="cx-beta-banner"'):].split("</div>")[0]
    assert "<strong>Crescopus is in public beta.</strong> Builders, list your Opus. Growers, list your skills. " \
           "Always free to list, so you can find the right partner and grow revenue together.</p>" in banner
    assert "trial" not in banner


@pytest.mark.parametrize("who,role", [(BUILDER, "builder"), (GROWER, "grower")])
def test_welcome_note_on_home_until_dismissed(client, db, who, role):
    add_profile(db, who, **{role: True})
    sign_in(client, who)
    assert "Welcome to the Crescopus beta" in _page(client, "/dashboard/")
    client.set_cookie("cx-dismissed-beta-welcome", "1")
    html = _page(client, "/dashboard/")
    assert "Welcome to the Crescopus beta" not in html and 'class="cx-beta"' in html


def test_dismissed_banner_stays_closed_but_offer_stays(app, client):
    app.config["BETA_OFFER"] = "Founders keep it free."
    client.set_cookie("cx-dismissed-beta-banner", "1")
    html = _page(client)
    assert "Crescopus is in public beta" not in html and "Founders keep it free." in html
    assert "Founders keep it free." in _page(client, "/pricing")


def test_beta_off_removes_everything(app, client, db):
    app.config.update(BETA=False, BETA_OFFER="Founders keep it free.")
    add_profile(db, BUILDER, builder=True)
    pages = [_page(client), _page(client, "/pricing")]
    sign_in(client, BUILDER)
    pages.append(_page(client, "/dashboard/"))
    for html in pages:
        assert "cx-beta" not in html and "beta" not in html.lower()
        assert "Founders keep it free." not in html


def test_privacy_notice_lists_beta_cookies_only_during_beta(app, client):
    assert "cx-dismissed-beta-banner" in _page(client, "/privacy")
    app.config["BETA"] = False
    assert "cx-dismissed" not in _page(client, "/privacy")
