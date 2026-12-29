"""
pycraigslist.query.sapi
~~~~~~~~~~~~~~~~~~~~~~~~

Queries Craigslist's search API and decodes its compact responses.

Craigslist serves search results as JSON from sapi.craigslist.org rather than from
the HTML listing pages it once did. Each result is a positional array: a few leading
scalars followed by typed sub-arrays whose first value identifies the field. Posting
IDs are delta-encoded against `decode.minPostingId`, and the site is selected by its
numeric `areaId`, read from the site's own search page.
"""

import re
from functools import lru_cache

from pycraigslist.exceptions import HTTPError
from pycraigslist.query import sessions

_SAPI_URL = "https://sapi.craigslist.org/web/v8/postings/search/full"
# Craigslist never returns more than ~3000 results for a single search.
_RESULT_CAP = 3000
# The API is unreliable for very small batches, so always request at least a page.
_MIN_BATCH = 360
# `areaId` identifies a Craigslist site; it is embedded in every site's search page.
_AREA_ID_RE = re.compile(r'areaId"?\s*:\s*(\d+)')

# A result item's trailing elements are typed sub-arrays keyed by their first value.
_TYPE_TOKEN = 13  # [13, canonical_post_token]
_TYPE_HOUSING = 5  # [5, bedrooms, area_ft2]
_TYPE_SLUG = 6  # [6, url_slug]
_TYPE_PRICE = 10  # [10, "$1,234"]


def get_data(base_url, params, limit=None):
    """Queries the search API for `base_url` and returns its decoded `data` object."""
    site, _, category = parse_base_url(base_url)
    size = _RESULT_CAP if not limit else min(max(limit, _MIN_BATCH), _RESULT_CAP)
    query = {
        "cc": "US",
        "lang": "en",
        "searchPath": category,
        "batch": "%s-0-%s-0-0" % (get_area_id(site, category), size),
        **params,
    }
    return sessions.get_json(_SAPI_URL, params=query)["data"]


def yield_posts(data, area=""):
    """Yields decoded post dictionaries from search API `data`, optionally area-filtered."""
    decode = data["decode"]
    min_id = decode["minPostingId"]
    locations = decode["locations"]
    category = data["categoryAbbr"]
    for item in data["items"]:
        post = decode_item(item, min_id, locations, category)
        # `areaId` selects a whole site; narrow to a sub-area here when one was requested.
        if not area or post["area"] == area:
            yield post


def decode_item(item, min_id, locations, category):
    """Decodes a single compact result item into a post dictionary."""
    # Leading scalars are positional; the location field is "loc:...~lat~lon".
    post_id = min_id + item[0]
    location = item[4].split("~")
    # A location row is [code, site, area]; a site with no sub-areas omits the area.
    loc_row = locations[int(location[0].split(":")[0])]
    site = loc_row[1] if len(loc_row) > 1 else ""
    area = loc_row[2] if len(loc_row) > 2 else ""

    slug = token = price = bedrooms = area_ft2 = ""
    title = ""
    for element in item[6:]:
        if isinstance(element, str):
            title = element
        elif isinstance(element, list) and element:
            kind = element[0]
            if kind == _TYPE_SLUG:
                slug = element[1]
            elif kind == _TYPE_TOKEN:
                token = element[1]
            elif kind == _TYPE_PRICE:
                price = element[1]
            elif kind == _TYPE_HOUSING:
                bedrooms = str(element[1]) if len(element) > 1 else ""
                area_ft2 = str(element[2]) if len(element) > 2 else ""

    post = {
        "site": site,
        "area": area,
        "category": category,
        "id": str(post_id),
        "repost_of": "",
        "last_updated": "",
        "title": title,
        "neighborhood": "",
        "price": price,
        "url": post_url(site, area, category, slug, token, post_id),
        "lat": location[1] if len(location) > 1 else "",
        "lon": location[2] if len(location) > 2 else "",
    }
    # Surface housing attributes under the keys the HTML parser used.
    if bedrooms:
        post["bedrooms"] = bedrooms
    if area_ft2:
        post["area-ft2"] = area_ft2
    return post


def post_url(site, area, category, slug, token, post_id):
    """Builds a post's URL.

    A search category like `cta` is an umbrella: its posts live under subcategories
    (e.g. `cto`, `ctd`) that the API never names, so a `/{category}/` path 404s for
    them. The canonical token URL resolves for any post regardless of subcategory, so
    prefer it and fall back to the per-site path only when the token is absent."""
    if token:
        return "https://www.craigslist.org/view/d/%s/%s" % (slug, token)
    return "https://%s.craigslist.org/%s/%s/d/%s/%s.html" % (site, area, category, slug, post_id)


def parse_base_url(base_url):
    """Parses site, area, and category from a Craigslist search URL."""
    # E.g. "https://sfbay.craigslist.org/search/apa" or ".../search/eby/apa".
    site = base_url.split("https://")[1].split(".")[0]
    path = base_url.split("/search/")[1].split("/")
    return (site, "", path[0]) if len(path) == 1 else (site, path[0], path[1])


@lru_cache(maxsize=None)
def get_area_id(site, category):
    """Gets a site's numeric `areaId` from its search page, caching the result."""
    url = "https://%s.craigslist.org/search/%s" % (site, category)
    match = _AREA_ID_RE.search(sessions.get_response(url).text)
    if match is None:
        raise HTTPError(404, "could not resolve areaId for site '%s'" % site)
    return match.group(1)
