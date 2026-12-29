"""
pycraigslist.query.search
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Gets and parses posts from a Craigslist query.
"""

import itertools

from pycraigslist.query import sapi


def fetch_posts(url, params, **kwargs):
    """Yields every post from a Craigslist query as a dictionary with string values;
    provided a URL and HTTP parameters from the caller."""
    limit = kwargs.get("limit")
    _, area, _ = sapi.parse_base_url(url)
    posts = sapi.yield_posts(sapi.get_data(url, params, limit=limit), area=area)
    # `limit` caps the result size requested from the API; islice honours it exactly
    # after area filtering may have dropped some posts.
    yield from itertools.islice(posts, limit) if limit else posts


def get_total_post_count(url, params):
    """Gets total number of posts from Craigslist URL and HTTP parameters."""
    data = sapi.get_data(url, params, limit=1)
    # The API reports the full match count regardless of how many items it returns.
    return int(data.get("totalResultCount", len(data.get("items", []))))
