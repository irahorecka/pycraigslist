# pycraigslist

<p align="center">
  <img src="https://upload.wikimedia.org/wikipedia/commons/c/c6/Craigslist.svg?utm_source=commons.wikimedia.org&utm_campaign=index&utm_content=original" width="50%"/>
</p>

<br>

[Craigslist](https://www.craigslist.org/about/sites) API wrapper

[![pypiv](https://img.shields.io/pypi/v/pycraigslist.svg)](https://pypi.python.org/pypi/pycraigslist)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![Licence](https://img.shields.io/badge/license-MIT-blue.svg)](https://raw.githubusercontent.com/irahorecka/pycraigslist/main/LICENSE)

## Disclaimer

-   I do not work or have an affiliation with Craigslist.
-   This library is intended for educational purposes.

## Installation

``` bash
pip install pycraigslist             # core: curl_cffi browser-grade requests
pip install pycraigslist[browser]    # + headless browser fallback (selenium)
```

## Handling bot mitigation

Craigslist fronts its site with bot mitigation that blocks naive requests.
pycraigslist clears this for you:

1.  **curl_cffi** — requests are sent with a real browser's TLS fingerprint,
    which clears most blocks without launching a browser.
2.  **selenium** (optional) — if a block is still served, a headless browser
    clears it and the rest of the session is routed through it. Install with
    `pip install pycraigslist[browser]`.
3.  **Fallback** — without the browser extra, an unclearable block raises
    `BotBlockedError`.

## Quick start

Find cars & trucks for sale with keyword \"Mazda Miata\" in the East Bay
Area, California:

``` python
import pycraigslist

miatas = pycraigslist.forsale.cta(site="sfbay", area="eby", query="Mazda Miata")
for miata in miatas.search():
    print(miata)

>>> {'site': 'sfbay',
    'area': 'eby',
    'category': 'cta',
    'id': '8022635883',
    'repost_of': '',
    'last_updated': '',
    'title': '2021 Mazda MX-5 Miata Grand Touring',
    'neighborhood': '',
    'price': '$22,000',
    'url': 'https://www.craigslist.org/view/d/berkeley-2021-mazda-mx-miata-grand/oajJT6TrihJtdqzypa9C59',
    'lat': '37.8585',
    'lon': '-122.268'}
    # ...
```

## Background

Search for anything on Craigslist with Python!

### pycraigslist classes

-   `pycraigslist.community`             (craigslist.org \> community)
-   `pycraigslist.events`                   (craigslist.org \> event
    calendar)
-   `pycraigslist.forsale`                 (craigslist.org \> for sale)
-   `pycraigslist.gigs`                       (craigslist.org \> gigs)
-   `pycraigslist.housing`                 (craigslist.org \> housing)
-   `pycraigslist.jobs`                       (craigslist.org \> jobs)
-   `pycraigslist.resumes`                 (craigslist.org \> resumes)
-   `pycraigslist.services`               (craigslist.org \> services)

Search for posts in parent classes for a broader query. For example,
finding paid gigs in Portland, Oregon:

``` python
import pycraigslist

paid_gigs = pycraigslist.gigs(site="portland", is_paid=True)
for gig in paid_gigs.search():
    print(gig)

>>> {'site': 'portland',
    'area': 'mlt',
    'category': 'ggg',
    'id': '8022920589',
    'repost_of': '',
    'last_updated': '',
    'title': 'Need Laundry service for a local pottery',
    'neighborhood': '',
    'price': '',
    'url': 'https://www.craigslist.org/view/d/portland-need-laundry-service-for-local/vgrJQXEH6etTQ3ZmoYJ2oU',
    'lat': '45.484',
    'lon': '-122.6365'}
    # ...
```

### pycraigslist subclasses

Most pycraigslist classes have subclasses to allow for a targeted query.
For example:

-   `pycraigslist.forsale.bia`         (craigslist.org \> for sale \>
    bikes)
-   `pycraigslist.forsale.cta`         (craigslist.org \> for sale \>
    cars & trucks)
-   `pycraigslist.housing.apa`         (craigslist.org \> housing \>
    apartments / housing for rent)
-   `pycraigslist.housing.roo`         (craigslist.org \> housing \>
    apartments / rooms & shares)

Use class method `.get_categories()` to search for subclasses. The
resulting keys are the subclass names.

``` python
import pycraigslist

print(pycraigslist.housing.get_categories())

>>> {'apa': 'apartments / housing for rent',
    'swp': 'housing swap',
    'off': 'office & commercial',
    'prk': 'parking & storage',
    'rea': 'real estate',
    'reb': 'real estate - by dealer',
    'reo': 'real estate - by owner',
    'roo': 'rooms & shares',
    'sub': 'sublets & temporary',
    'vac': 'vacation rentals',
    'hou': 'wanted: apts',
    'rew': 'wanted: real estate',
    'sha': 'wanted: room/share',
    'sbw': 'wanted: sublet/temp'}
```

E.g., use `pycraigslist.housing.vac` to search for vacation rentals.

### Finding and using filters

Apply search filters to narrow your query. Use `.get_filters()` to find
valid filters for a class or subclass instance.

`.get_filters()` returns the filters valid for a class or subclass. E.g., get
filters for cars & trucks for sale in the SF Bay Area:

``` python
import pycraigslist

bay_autos = pycraigslist.forsale.cta(site="sfbay")
print(bay_autos.get_filters())

>>> {'query': '...', 'search_titles': 'True/False', 'has_image': 'True/False',
    'posted_today': 'True/False', 'bundle_duplicates': 'True/False',
    'search_distance': '...', 'zip_code': '...', 'min_price': '...', 'max_price': '...',
    'make_model': '...', 'min_year': '...', 'max_year': '...', 'min_miles': '...',
    'max_miles': '...', 'min_engine_displacement': '...', 'max_engine_displacement': '...'}
```

E.g., use `min_price` and `max_price` to find cars & trucks between $5,000
and $10,000:

``` python
import pycraigslist

bay_autos = pycraigslist.forsale.cta(site="sfbay", min_price=5000, max_price=10000)
for auto in bay_autos.search():
    print(auto)
```

When applying many filters, pass a dictionary of filters into the
`filters` keyword parameter. Note: keyword argument filters will
override `filters` if there are conflicting keys. For example:

``` python
import pycraigslist

bike_filters = {
    "bicycle_frame_material": "steel",
    # Array of filter values are accepted
    "bicycle_wheel_size": ["650C", "700C"],
    "bicycle_type": "road",
}
# This would search for titanium road bikes with size 650C or 700C wheels
titanium_bikes = pycraigslist.forsale.bia(
    site="sfbay", area="sfc", bicycle_frame_material="titanium", filters=bike_filters
)
```

## Searching for posts

### General search

To search for Craigslist posts, use `.search()`. `.search()` will return
a dictionary of post attributes (type `str`) and will search for every
post by default. Use the `limit` keyword parameter to add a stop limit
to a query. For example, use `limit=50` to get 50 posts. There is a
maximum of 3000 posts per query.

E.g., find the first 20 posts for farming and gardening services in
Denver, Colorado:

``` python
import pycraigslist

gardening_services = pycraigslist.services.fgs(site="denver")
for service in gardening_services.search(limit=20):
    print(service)

>>> {'site': 'denver',
    'area': '',
    'category': 'fgs',
    'id': '8022936213',
    'repost_of': '',
    'last_updated': '',
    'title': "Alex's tree removel FREE ESTIMATE!!!",
    'neighborhood': '',
    'price': '',
    'url': 'https://www.craigslist.org/view/d/aurora-alexs-tree-removel-free-estimate/o4DtHrExmHTAUF3QCDJ6xH',
    'lat': '39.7368',
    'lon': '-104.8646'}
    # ...
```

### Detailed search

Use `.search_detail()` to get detailed Craigslist posts. The `limit`
keyword parameter in `.search` also applies to `.search_detail`. Set
`include_body=True` to include the post\'s body in the output. By
default, `include_body=False`. Disclaimer: `.search_detail` is more time
consuming than `.search`.

E.g., get detailed posts with the post body for apartments for rent in
the East Bay, California:

``` python
import pycraigslist

apartments = pycraigslist.housing.apa(site="sfbay", area="eby", max_price=3000)
for apartment in apartments.search_detail(include_body=True):
    print(apartment)

>>> {'site': 'sfbay',
    'area': 'eby',
    'category': 'apa',
    'id': '8022968994',
    'repost_of': '',
    'last_updated': '',
    'title': 'TMLP 12-mo. | BBQ Grill, Pond Views, Spacious Patio or Balcony',
    'neighborhood': '',
    'price': '$2,749',
    'url': 'https://www.craigslist.org/view/d/pleasant-hill-tmlp-12-mo-bbq-grill-pond/vYa8FDJx6RZ78vy5kh8kpp',
    'lat': '37.957477',
    'lon': '-122.055385',
    'bedrooms': '2',
    'area-ft2': '1019',
    'address': '637 Stonebridge Way near Ellinwood Way',
    'misc': ['2br / 2ba', '1019ft2', 'monthly', 'apartment', 'w/d in unit',
             'detached garage', 'air conditioning'],
    'rent_period': '',
    'cats_ok': 'true',
    'dogs_ok': 'true',
    'no_smoking': 'true',
    'body': 'Beds: 2 Baths: 2 Square Feet: 1019 ...'}
    # ...
```

## Additional attributes

-   `__doc__`: Gets category name.
-   `url`: Gets full URL.
-   `count`: Gets number of posts.

``` python
import pycraigslist

east_bay_apa = pycraigslist.housing.apa(site="sfbay", area="eby", max_price=800)

# 1
print(east_bay_apa.__doc__)
>>> 'apartments / housing for rent'

# 2
print(east_bay_apa.url)
>>> 'https://sfbay.craigslist.org/search/eby/apa?searchNearby=1&s=0&max_price=800'

# 3
print(east_bay_apa.count)
>>> 56
```

## Exceptions

pycraigslist has the following exceptions:

-   `ConnectionError` : exceeded maximum retries for a query
-   `HTTPError` : encountered a client or server error
-   `BotBlockedError` : Craigslist's bot mitigation blocked the request and
    no browser backend was available
-   `InvalidFilterValue` : filter is not recognized or has an invalid
    value

To use pycraigslist exceptions, import / import from
`pycraigslist.exceptions`. For example:

``` python
import pycraigslist
from pycraigslist.exceptions import (
    ConnectionError,
    HTTPError,
    BotBlockedError,
    InvalidFilterValue,
)

try:
    sf_bikes = pycraigslist.forsale.bia(site="sfbay", area="sfc", min_price=50)
    for bike in sf_bikes.search():
        print(bike)
except ConnectionError:
    print("Yikes! Something's up with the network.")
except HTTPError as e:
    print(f"Bad HTTP response encountered: {e.status_code} {e.detail}")
except BotBlockedError:
    print("Craigslist blocked the request. Install the browser backend: pip install pycraigslist[browser]")
except InvalidFilterValue as e:
    print(f"Craigslist filter validation failed. Filter: '{e.name}', Value: '{e.value}'")
```

## Contribute

-   [Issues Tracker](https://github.com/irahorecka/pycraigslist/issues)
-   [Source
    Code](https://github.com/irahorecka/pycraigslist/tree/master/pycraigslist)

## Support

If you are having issues or would like to propose a new feature, please
use the [issues
tracker](https://github.com/irahorecka/pycraigslist/issues).

## License

This project is licensed under the MIT license.
