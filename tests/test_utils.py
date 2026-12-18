"""Rich-text cleaning and form helpers."""
from app import tags
from app.utils import clean_list_html, clean_pitch_html, tags_from_form
from werkzeug.datastructures import MultiDict


def test_list_html_strips_scripts_and_handlers():
    out = clean_list_html('<ul><li onclick="x()">Hi<script>alert(1)</script></li></ul>')
    assert out == "<ul><li>Hi</li></ul>"


def test_list_html_keeps_safe_links_only():
    assert 'rel="noopener noreferrer nofollow"' in clean_list_html('<a href="https://example.com">x</a>')
    assert "javascript" not in clean_list_html('<a href="javascript:alert(1)">x</a>')


def test_list_html_empty_is_none():
    assert clean_list_html("") is None
    assert clean_list_html("<script>x</script>") is None


def test_pitch_html_allows_headings_and_safe_styles():
    out = clean_pitch_html('<h2 style="text-align:center;position:fixed">Title</h2><iframe></iframe>')
    assert out.startswith("<h2") and "text-align" in out
    assert "position" not in out and "iframe" not in out


def test_tags_from_form_keeps_allowed_only():
    form = MultiDict([("needs", "a"), ("needs", "evil"), ("needs", "b")])
    assert tags_from_form(form, "needs", [("a", "A"), ("b", "B")]) == ["a", "b"]


def test_tags_fall_back_to_built_in_list(db):
    # An empty tag_options table falls back to the lists in constants.py.
    from app import create_app
    with create_app().test_request_context():
        assert tags.builder_needs() and tags.grower_offers()
