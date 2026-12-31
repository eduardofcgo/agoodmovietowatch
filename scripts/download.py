"""Merge the movies currently on agoodmovietowatch.com into base.json.

Movies are only ever added or updated, never removed, so the ones that are taken
down from the site are kept.
"""

import html
import json
import logging
import re
import sys
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import base
from imdb import imdb_url

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s: %(message)s"
)

SITE = "https://agoodmovietowatch.com"
API = SITE + "/wp-json/wp/v2/"
PER_PAGE = 100

# The site starts answering 429 when requests are made faster or in parallel
SECONDS_BETWEEN_REQUESTS = 1


class LoggedRetry(Retry):
    def increment(self, method=None, url=None, response=None, error=None, **kwargs):
        reason = f"status {response.status}" if response else error
        logging.warning("%s on %s, %d retries left", reason, url, self.total)

        return super().increment(method, url, response, error, **kwargs)


session = requests.Session()
session.mount(
    "https://",
    HTTPAdapter(
        max_retries=LoggedRetry(
            total=4, backoff_factor=5, status_forcelist=[429, 500, 502, 503, 504]
        )
    ),
)


def get(url, **params):
    time.sleep(SECONDS_BETWEEN_REQUESTS)
    response = session.get(url, params=params, timeout=60)
    response.raise_for_status()

    return response


def list_all(resource, fields):
    items = []
    page = total_pages = 1

    while page <= total_pages:
        response = get(API + resource, per_page=PER_PAGE, page=page, _fields=fields)
        items += response.json()
        total_pages = int(response.headers["X-WP-TotalPages"])
        logging.info("Listed %s, page %d of %d", resource, page, total_pages)
        page += 1

    return items


def list_terms(taxonomy):
    return {
        term["id"]: {**term, "name": html.unescape(term["name"])}
        for term in list_all(taxonomy, "id,slug,name")
    }


def find_series(slugs):
    """A few series are also listed as movies, find which."""
    series = set()

    for i in range(0, len(slugs), PER_PAGE):
        chunk = ",".join(slugs[i : i + PER_PAGE])
        shows = get(API + "shows", slug=chunk, per_page=PER_PAGE, _fields="slug").json()
        series.update(show["slug"] for show in shows)

    return series


def merge(movie, fields):
    """Update the movie, without replacing known values by missing ones."""
    for name, value in fields.items():
        if value not in (None, "", []):
            movie[name] = value
        else:
            movie.setdefault(name, None if value == "" else value)


def parse_listing(post):
    return {
        "slug": post["slug"],
        "title": html.unescape(post["title"]["rendered"]).strip(),
        "creation_date": post["date_gmt"][:10],
        "short_summary": html.unescape(post["meta"].get("social_headline") or ""),
        "thumbnail": post["jetpack_featured_media_url"],
        "genres": sorted(post["categories"]),
        "moods": sorted(post["mood"]),
    }


def parse_page(page):
    """Get what is missing from the API listing out of the page of the movie."""

    def external_link(name):
        link = re.search(rf'<a\b[^>]*\bv4s-ext-{name}\b[^>]*>', page)
        href = link and re.search(r'href="(https?://[^"]+)"', link.group())

        return html.unescape(href.group(1)) if href else None

    structured_data = re.findall(
        r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page, re.DOTALL
    )
    nodes = [
        node
        for data in structured_data
        for node in json.loads(data, strict=False).get("@graph", [])
    ]

    if not any(node.get("@type") == "Movie" for node in nodes):
        raise ValueError("Not a movie page, or the site has changed")

    ratings = [node["reviewRating"] for node in nodes if "reviewRating" in node]
    rating = round(float(ratings[0]["ratingValue"]) * 10) if ratings else None

    image = re.search(r'class="v4s-hero-img">\s*<img src="(https?://[^"]+)"', page)

    return {
        "detailed_image": html.unescape(image.group(1)) if image else None,
        "staff_rating": rating,
        "is_very_best": None if rating is None else int(rating >= 80),
        "wikilink": external_link("wikipedia"),
        "imdb": imdb_url(external_link("imdb")),
    }


known = base.load()
movies = known["movies"]

known["genres"].update(list_terms("categories"))
known["moods"].update(list_terms("mood"))

posts = list_all(
    "posts",
    "id,slug,link,title,date_gmt,modified_gmt,categories,mood,"
    "jetpack_featured_media_url,meta.social_headline",
)
series = find_series([post["slug"] for post in posts if post["id"] not in movies])
posts = [post for post in posts if post["id"] in movies or post["slug"] not in series]
new_posts = [post for post in posts if post["id"] not in movies]

for post in new_posts:
    logging.info("New movie: %s", html.unescape(post["title"]["rendered"]))

for post in posts:
    merge(movies.setdefault(post["id"], {"id": post["id"]}), parse_listing(post))

# Movies without IMDb are only looked at again if they are edited on the site
incomplete = [
    post
    for post in posts
    if not movies[post["id"]].get("imdb")
    and movies[post["id"]].get("page_read") != post["modified_gmt"]
]

logging.info(
    "%d movies on the site, %d new, reading %d pages",
    len(posts),
    len(new_posts),
    len(incomplete),
)

read = 0
failed_in_a_row = 0

for position, post in enumerate(incomplete, start=1):
    try:
        fields = parse_page(get(post["link"]).text)
    except (requests.RequestException, ValueError) as e:
        logging.error("Unable to read %s: %s", post["link"], e)
        failed_in_a_row += 1

        if failed_in_a_row == 5:
            logging.error("Giving up, the missing pages will be read on the next run")
            break
    else:
        merge(movies[post["id"]], {**fields, "page_read": post["modified_gmt"]})
        read += 1
        failed_in_a_row = 0
        logging.info(
            "Read page %d of %d: %s, %s",
            position,
            len(incomplete),
            post["slug"],
            fields["imdb"] or "no IMDb link",
        )

base.save(known)

logging.info(
    "Done: %d new movies, %d of %d pages read, %d movies in %s, %d without IMDb",
    len(new_posts),
    read,
    len(incomplete),
    len(movies),
    base.PATH,
    sum(not movie.get("imdb") for movie in movies.values()),
)

if failed_in_a_row == 5 and not read:
    sys.exit("Could not read any of the movie pages, the site may have changed")
