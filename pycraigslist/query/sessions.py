"""
pycraigslist.query.sessions
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Fetches pages from Craigslist and constructs BeautifulSoup objects.

Craigslist fronts its site with bot mitigation, so a plain request is readily
blocked. Requests are made with curl_cffi impersonating a real browser's TLS
fingerprint (falling back to requests), and - once a block is seen - through an
optional headless browser that can clear the challenge.
"""

import concurrent.futures
import http

import requests as _requests
import tenacity
from bs4 import BeautifulSoup

from pycraigslist.exceptions import BotBlockedError, HTTPError

# Prefer curl_cffi for a browser-grade TLS fingerprint; fall back to requests.
try:
    from curl_cffi import requests as _http

    _IMPERSONATE = "chrome"
except ImportError:
    _http = _requests
    _IMPERSONATE = None

# Browser backend - optional, used only once Craigslist blocks a plain request.
try:
    from pycraigslist.query.browser import browser_get as _browser_get
except ImportError:
    _browser_get = None

_DEFAULT_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# Once a block is encountered, every subsequent request goes through the browser.
_use_browser = False


def is_transient(error):
    """Returns True if a failed request is worth retrying (connection, timeout, throttling)."""
    if isinstance(error, HTTPError):
        # Craigslist rate-limits its search API with a 400, so back off and retry it too.
        return error.status_code in (400, 429) or error.status_code >= 500
    name = type(error).__name__
    return "Connection" in name or "Timeout" in name


# Retry 8 times on transient failures, starting at 1 second and doubling each attempt.
_RETRY_ARGS = {
    "wait": tenacity.wait.wait_random_exponential(multiplier=1, exp_base=2),
    "stop": tenacity.stop.stop_after_attempt(8),
    "retry": tenacity.retry_if_exception(is_transient),
}


def get_json(url, params=None):
    """Gets parsed JSON from a Craigslist API endpoint."""
    return get_response(url, params=params).json()


def get_html(url, params=None):
    """Gets a bs4.BeautifulSoup object from a Craigslist page."""
    return BeautifulSoup(get_response(url, params=params).text, "html.parser")


def yield_html(url, **kwargs):
    """Yields bs4.BeautifulSoup object(s) for one URL or an iterable of URLs.

    A post that has been removed since the search (404/410) is skipped rather than
    ending the batch, so one dead listing never aborts a detailed search."""
    if isinstance(url, str):
        html = get_removable_html(url, **parse_kwargs(kwargs))
        if html is not None:
            yield html
        return
    urls = list(url)
    # Fetch concurrently, preserving input order.
    params = kwargs.get("params") or [{} for _ in urls]
    yield from threaded_get_html(urls, params)


@tenacity.retry(**_RETRY_ARGS)
def get_response(url, params=None):
    """Gets a response for a Craigslist URL, transparently clearing a bot block.

    Uses curl_cffi (or requests) for speed. On the first block, switches to a
    persistent browser for the rest of the process lifetime. Raises HTTPError on a
    client or server error, and BotBlockedError if a block cannot be cleared."""
    response = _make_request(url, params=params)
    status_code = response.status_code
    # Raise exception for either client or server error - most commonly a 403 block.
    if int(status_code / 100) in (4, 5):
        raise HTTPError(status_code, http.HTTPStatus(status_code).phrase)
    return response


def _make_request(url, params=None):
    """Performs a GET request, routing through the browser once blocked."""
    global _use_browser
    if _use_browser:
        return _browser_get(url, params=params)

    headers = {} if _IMPERSONATE else {"User-Agent": _DEFAULT_UA}
    kwargs = {"impersonate": _IMPERSONATE} if _IMPERSONATE else {}
    response = _http.get(url, params=params, headers=headers, timeout=15, **kwargs)

    if _is_blocked(response):
        if _browser_get is None:
            raise BotBlockedError(
                "Craigslist blocked the request for %s. "
                "Install the browser backend with: pip install pycraigslist[browser]" % url
            )
        _use_browser = True
        return _browser_get(url, params=params)

    return response


def _is_blocked(response):
    """Returns True if a response is a bot-mitigation block rather than content."""
    # Craigslist answers a block with 403, sometimes behind a Cloudflare challenge.
    if response.status_code == 403:
        return True
    return response.headers.get("cf-mitigated") == "challenge"


def get_removable_html(url, params=None):
    """Gets a post's BeautifulSoup, or None if the post has been removed (404/410)."""
    try:
        return get_html(url, params=params)
    except HTTPError as error:
        if error.status_code in (404, 410):
            return None
        raise


def threaded_get_html(urls, params):
    """Yields BeautifulSoup objects for `urls` concurrently, preserving order.

    Posts that have been removed since the search (404/410) are skipped."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        for html in executor.map(get_removable_html, urls, params):
            if html is not None:
                yield html


def parse_kwargs(kwargs):
    """Unwraps a single-element list or tuple kwarg value (e.g. params) to a scalar."""
    for key, value in kwargs.copy().items():
        if isinstance(value, (list, tuple)) and len(value) == 1:
            kwargs[key] = value[0]
    return kwargs
