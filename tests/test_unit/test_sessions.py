"""
pycraigslist.tests.test_unit.test_sessions
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Tests the fetch layer's handling of removed posts, offline, by stubbing get_html.
"""

import pytest

from pycraigslist.exceptions import HTTPError
from pycraigslist.query import sessions


def _stub_get_html(monkeypatch, outcomes):
    """Stubs sessions.get_html so each URL returns a marker or raises its outcome."""

    def fake_get_html(url, params=None):
        outcome = outcomes[url]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(sessions, "get_html", fake_get_html)


def test_removed_post_is_skipped(monkeypatch):
    """A post removed since the search (404) yields nothing instead of aborting the batch."""
    _stub_get_html(monkeypatch, {"gone": HTTPError(404, "Not Found")})
    assert sessions.get_removable_html("gone") is None


def test_live_post_is_returned(monkeypatch):
    """A post still live is returned unchanged."""
    _stub_get_html(monkeypatch, {"live": "soup"})
    assert sessions.get_removable_html("live") == "soup"


@pytest.mark.parametrize("status_code", [400, 403, 429, 500])
def test_non_removal_error_propagates(monkeypatch, status_code):
    """A block or throttle is a real failure and must surface, not be mistaken for a removal."""
    _stub_get_html(monkeypatch, {"blocked": HTTPError(status_code, "boom")})
    with pytest.raises(HTTPError):
        sessions.get_removable_html("blocked")


def test_yield_html_skips_removed_posts_in_order(monkeypatch):
    """A dead listing in the middle of a detailed search is skipped; the rest are preserved."""
    _stub_get_html(
        monkeypatch,
        {"a": "soup_a", "b": HTTPError(404, "Not Found"), "c": "soup_c"},
    )
    htmls = list(sessions.yield_html(["a", "b", "c"], params=[{}, {}, {}]))
    assert htmls == ["soup_a", "soup_c"]
