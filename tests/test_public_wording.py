"""The pages visitors see describe every kind of Opus, not only apps."""
import importlib
import re
from pathlib import Path

import pytest

PAGES = ("/", "/pricing", "/terms", "/privacy", "/refunds")


@pytest.mark.parametrize("path", PAGES)
def test_no_app_only_wording(client, path):
    page = client.get(path).get_data(as_text=True)
    assert "Grow your Opus together" in page                                # footer, on every page
    text = re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", page, flags=re.S)
    assert not re.search(r"grow apps|your apps?\b|listing (an )?apps?\b|app developers|\bASO\b|RevenueCat", text, re.I)


@pytest.mark.parametrize("path", ("/", "/pricing", "/terms", "/refunds"))
def test_opus_is_explained(client, path):
    page = client.get(path).get_data(as_text=True)
    assert "app, product, service or small business" in page


def test_landing_page_shows_the_four_types(client):
    page = client.get("/").get_data(as_text=True)
    assert "<h1>Grow your Opus <em>together</em></h1>" in page
    assert "<li>App</li><li>Product</li><li>Service</li><li>Business</li>" in page


def test_terms_say_what_cannot_be_listed_and_who_is_responsible(client):
    page = client.get("/terms").get_data(as_text=True)
    rules = page[page.index('id="not-allowed"'):].split("</ol>")[0]
    for banned in ("illegal", "adult content", "gambling", "weapons", "investment or get-rich schemes"):
        assert banned in rules
    assert "The Builder is responsible for their Opus" in page


@pytest.mark.parametrize("module", ("crescopus_pages_v1", "crescopus_pages_growers"))
def test_help_guide_drafts_are_up_to_date(module):
    pages = importlib.import_module(module).PAGES
    assert len({p["key"] for p in pages}) == len(pages)
    for p in pages:
        text = f"{p['title']} {p['summary']} {p['body']}"
        assert not re.search(r"CONFIRM|RevenueCat|CrescoPact|My Crescos|platform fee|proposals?\b|your app\b(?!,)", text), p["key"]


def test_the_readable_help_guide_matches_the_pages():
    import crescopus_pages_v1 as guide
    readable = Path(guide.__file__).with_suffix(".md").read_text(encoding="utf-8")
    assert readable == guide.as_markdown()
