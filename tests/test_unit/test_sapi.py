"""
pycraigslist.tests.test_unit.test_sapi
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Tests decoding of Craigslist's compact search API responses, offline, against a
captured real response in tests/fixtures/sapi_apa_sample.json.
"""

import json
import os

from pytest import mark, param

from pycraigslist.query import sapi

_FIXTURE = os.path.join(os.path.dirname(__file__), "..", "fixtures", "sapi_apa_sample.json")


def _data():
    """Loads the captured search API `data` object."""
    with open(_FIXTURE) as file:
        return json.load(file)["data"]


def test_yield_posts_decodes_expected_fields():
    """The first post decodes to the values verified against the live site."""
    post = next(sapi.yield_posts(_data()))
    assert post["id"] == "8019455640"  # minPostingId + item[0]
    assert post["site"] == "sfbay"
    assert post["area"] == "eby"
    assert post["category"] == "apa"
    assert post["title"].startswith("2/BD 2/BA")
    assert post["price"] == "$2,868"
    assert post["bedrooms"] == "2"
    assert post["area-ft2"] == "975"
    assert post["lat"] == "37.6374"
    assert post["lon"] == "-122.067"
    assert post["url"] == (
        "https://sfbay.craigslist.org/eby/apa/d/"
        "hayward-bd-ba-two-tone-designer-paint/8019455640.html"
    )


def test_yield_posts_filters_by_area():
    """An area narrows a site-wide result set to posts in that sub-area."""
    assert [post["id"] for post in sapi.yield_posts(_data(), area="sby")] == ["8022938406"]


@mark.parametrize(
    ["base_url", "expected"],
    [
        param("https://sfbay.craigslist.org/search/apa", ("sfbay", "", "apa"), id="No area"),
        param("https://sfbay.craigslist.org/search/eby/apa", ("sfbay", "eby", "apa"), id="Area"),
    ],
)
def test_parse_base_url(base_url, expected):
    """Site, area, and category are parsed from a Craigslist search URL."""
    assert sapi.parse_base_url(base_url) == expected
