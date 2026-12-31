"""Build a Stremio addon from the database, as static files.

Stremio puts the filter and the page in the path, ex:
catalog/movie/latest/skip=100&genre=Drama.json, so there is one file for each.
"""

import json
import logging
import os
import re
import shutil
import sqlite3
from collections import defaultdict

from imdb import imdb_id

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s: %(message)s"
)

PUBLISH = "publish"
CATALOGS = f"{PUBLISH}/catalog"

# What Stremio expects in each page
PAGE_SIZE = 100

# Stremio's own posters, the site only has wide stills
POSTER = "https://images.metahub.space/poster/small/{}/img"

ALL = "All"


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(content, file, ensure_ascii=False, separators=(",", ":"))


def names_by_movie(table):
    """The names of the genres or moods of each movie, in the order of the site."""
    names = defaultdict(list)

    cursor.execute(
        f"""
        select movie_id, name
        from movie_{table}
        join {table} on {table}.id = {table}_id
        order by movie_{table}.rowid
        """
    )

    for movie_id, name in cursor.fetchall():
        names[movie_id].append(name)

    return names


def meta(movie, id, genres):
    title, year = re.match(r"^(.*?)(?:\s*\((\d{4})\))?$", movie["title"].strip()).groups()

    description = [movie["short_summary"]]

    if movie["staff_rating"]:
        description.append(f"Staff rating: {movie['staff_rating'] / 10:g}/10")

    preview = {
        "id": id,
        "type": "movie",
        "name": title,
        "releaseInfo": year,
        "poster": POSTER.format(id),
        "description": "\n\n".join(filter(None, description)),
        "genres": genres,
    }

    return {key: value for key, value in preview.items() if value}


def write_pages(catalog, metas, option=None):
    # The next page Stremio asks for is however many movies it already has, so
    # the last one is empty
    for skip in [*range(0, len(metas), PAGE_SIZE), len(metas)]:
        extra = []

        if skip:
            extra.append(f"skip={skip}")

        if option:
            extra.append(f"genre={option}")

        page = {"metas": metas[skip : skip + PAGE_SIZE]}

        # Not every version of Stremio has them in the same order
        for ordered in (extra, extra[::-1]):
            name = "/" + "&".join(ordered) if ordered else ""
            write(f"{CATALOGS}/movie/{catalog}{name}.json", page)


def write_catalog(id, name, movies, filter_by, on_home=False, has_all=False):
    """The filter is called genre also for the moods, it's the standard one.

    Stremio puts on its home page the catalogs that work without a filter, so
    for the others it is required.
    """
    options = sorted({option for movie in movies for option in movie[filter_by]})

    if on_home:
        write_pages(id, [movie["meta"] for movie in movies])

    if has_all:
        write_pages(id, [movie["meta"] for movie in movies], ALL)

    for option in options:
        if "/" in option:
            raise ValueError(f"can't have a file for {option}")

        write_pages(
            id,
            [movie["meta"] for movie in movies if option in movie[filter_by]],
            option,
        )

    logging.info("%s: %d movies, %d %s", id, len(movies), len(options), filter_by)

    return {
        "type": "movie",
        "id": id,
        "name": name,
        "extra": [
            {
                "name": "genre",
                "options": [ALL, *options] if has_all else options,
                "isRequired": not on_home,
            },
            {"name": "skip", "isRequired": False},
        ],
    }


conn = sqlite3.connect("agoodmovietowatch.db")
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

genres = names_by_movie("genre")
moods = names_by_movie("mood")

cursor.execute(
    """
    select id, title, short_summary, staff_rating, is_very_best, imdb
    from movie
    where imdb is not null
    order by creation_date desc, id desc
    """
)

movies = []
seen = set()

for movie in cursor.fetchall():
    id = imdb_id(movie["imdb"])

    # The site sometimes publishes the same movie again
    if not id or id in seen:
        continue

    seen.add(id)

    movies.append(
        {
            "meta": meta(movie, id, genres[movie["id"]]),
            "genres": genres[movie["id"]],
            "moods": moods[movie["id"]],
            "is_very_best": movie["is_very_best"],
        }
    )

# Pages from a previous run
shutil.rmtree(CATALOGS, ignore_errors=True)

very_best = [movie for movie in movies if movie["is_very_best"]]
with_mood = [movie for movie in movies if movie["moods"]]

manifest = {
    "id": "io.github.eduardofcgo.agoodmovietowatch",
    "version": "1.2.0",
    "name": "A Good Movie to Watch",
    "description": "Every movie from agoodmovietowatch.com, by genre and by mood. Unofficial, updated daily.",
    "resources": ["catalog"],
    "types": ["movie"],
    "idPrefixes": ["tt"],
    "catalogs": [
        write_catalog("latest", "A Good Movie to Watch", movies, "genres", on_home=True),
        write_catalog(
            "very-best",
            "A Good Movie to Watch: Very Best",
            very_best,
            "genres",
            has_all=True,
        ),
        write_catalog("moods", "A Good Movie to Watch: Moods", with_mood, "moods"),
    ],
}

write(f"{PUBLISH}/manifest.json", manifest)

logging.info(
    "%d files in %s", sum(len(files) for _, _, files in os.walk(CATALOGS)), CATALOGS
)
