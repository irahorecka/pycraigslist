"""
pycraigslist.query.browser
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

An optional browser backend that clears Craigslist's bot challenge.

This module is imported only when Selenium is installed (pycraigslist[browser]). A
single Chrome session is launched on demand and reused for the process lifetime; its
cookies persist, so once a challenge is cleared later requests pass straight through.
"""

import atexit
import json
import time
import urllib.parse

# CDP scripts injected before every page load to mask automation signals.
_STEALTH_SCRIPTS = [
    'Object.defineProperty(navigator, "webdriver", {get: () => undefined})',
    "Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})",
    "Object.defineProperty(navigator, 'hardwareConcurrency', {get: () => 8})",
    "Object.defineProperty(navigator, 'deviceMemory', {get: () => 8})",
]

_CHALLENGE_TITLE = "Just a moment..."

# Persistent browser session - launched once, reused for all requests.
_driver = None
_headless_failed = False  # Once headless fails, go straight to headful.


def _cleanup():
    """Quits the persistent browser session at interpreter exit."""
    global _driver
    if _driver is not None:
        try:
            _driver.quit()
        except Exception:
            pass
        _driver = None


atexit.register(_cleanup)


def launch_driver(headless=True):
    """Creates a Chrome WebDriver with stealth patches, preferring undetected-chromedriver."""
    try:
        import undetected_chromedriver as uc

        options = uc.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        return uc.Chrome(options=options)
    except ImportError:
        pass

    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    driver = webdriver.Chrome(options=options)
    for script in _STEALTH_SCRIPTS:
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": script})
    return driver


def _get_driver():
    """Returns the persistent driver, launching one if needed."""
    global _driver
    if _driver is not None:
        try:
            _driver.title  # Side-effect check that the session is still alive.
            return _driver
        except Exception:
            _driver = None
    _driver = launch_driver(headless=not _headless_failed)
    return _driver


def _wait_for_page(driver, timeout=90):
    """Waits until the challenge clears and the page finishes loading."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            title = driver.title or ""
            ready = driver.execute_script("return document.readyState")
        except Exception:
            time.sleep(1)
            continue
        if title != _CHALLENGE_TITLE and ready == "complete":
            return True
        time.sleep(1)
    return False


def browser_get(url, params=None, timeout=90):
    """Fetches `url` through the persistent browser, clearing a challenge if present."""
    global _driver, _headless_failed
    if params:
        url = "%s?%s" % (url, urllib.parse.urlencode(params, doseq=True))

    driver = _get_driver()
    driver.get(url)
    solved = _wait_for_page(driver, timeout)

    if not solved and not _headless_failed:
        # Headless did not pass - retry with a visible browser.
        _headless_failed = True
        _cleanup()
        _driver = launch_driver(headless=False)
        driver = _driver
        driver.get(url)
        solved = _wait_for_page(driver, timeout)

    return BrowserResponse(text=driver.page_source, url=driver.current_url, ok=solved)


class BrowserResponse:
    """A minimal response object mimicking the parts of requests.Response we use."""

    def __init__(self, text, url, ok=True):
        self.text = text
        self.url = url
        self.status_code = 200 if ok else 403
        self.headers = {}

    def json(self):
        """Parses the page as JSON, unwrapping the browser's <pre> wrapper if present."""
        text = self.text.strip()
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1:
            text = text[start : end + 1]
        return json.loads(text)
