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
    # The canonical token URL resolves for any post regardless of its subcategory.
    assert post["url"] == (
        "https://www.craigslist.org/view/d/"
        "hayward-bd-ba-two-tone-designer-paint/sCZKysZ7JbDtdkGJnSszWU"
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


def test_decode_item_handles_site_without_sub_area():
    """A site whose location row omits the sub-area decodes with an empty area."""
    item = [0, 0, 0, 500, "1:0~37.0~-122.0", "code", [sapi._TYPE_SLUG, "a-post"], "A title"]
    locations = [0, ["", "spokane"]]  # row at index 1 has no area element
    post = sapi.decode_item(item, min_id=1000, locations=locations, category="ggg")
    assert post["site"] == "spokane"
    assert post["area"] == ""
    assert post["id"] == "1000"


def test_post_url_prefers_canonical_token():
    """A token builds the subcategory-independent canonical URL."""
    assert sapi.post_url("sfbay", "eby", "cta", "a-honda", "TOKEN", 123) == (
        "https://www.craigslist.org/view/d/a-honda/TOKEN"
    )


def test_post_url_falls_back_to_per_site_path_without_token():
    """Without a token, fall back to the legacy per-site path."""
    assert sapi.post_url("sfbay", "eby", "apa", "a-flat", "", 123) == (
        "https://sfbay.craigslist.org/eby/apa/d/a-flat/123.html"
    )
