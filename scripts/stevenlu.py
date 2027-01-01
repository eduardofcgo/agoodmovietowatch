import sqlite3
import json
import logging
import os
import re

from imdb import imdb_id

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s: %(message)s"
)


conn = sqlite3.connect("agoodmovietowatch.db")
cursor = conn.cursor()

cursor.execute(
    """
    select title, imdb
    from movie
    where imdb is not null
    order by creation_date desc, id desc
    """
)
movies = cursor.fetchall()

stevenlu_movies = []
seen = set()


for title, imdb_url in movies:
    id = imdb_id(imdb_url)

    # The site sometimes publishes the same movie again
    if id in seen:
        continue

    seen.add(id)

    title_without_year = re.match(r"^(.*?)\s*\(\d+\)$", title)

    if title_without_year:
        title_without_year = title_without_year.group(1)
    else:
        title_without_year = title

    stevenlu_movie = {
        "title": title_without_year,
        "imdb_id": id,
    }

    stevenlu_movies.append(stevenlu_movie)


os.makedirs("publish", exist_ok=True)

with open("publish/stevenlu.json", "w") as stevenlu:
    stevenlu_json = json.dumps(stevenlu_movies, indent=4)

    stevenlu.write(stevenlu_json)


with open("publish/stevenlu-latest.json", "w") as stevenlu_latest:
    stevenlu_movies_latest = stevenlu_movies[:50]
    stevenlu_json = json.dumps(stevenlu_movies_latest, indent=4)

    stevenlu_latest.write(stevenlu_json)


logging.info(
    "%d movies in stevenlu.json, latest: %s",
    len(stevenlu_movies),
    ", ".join(movie["title"] for movie in stevenlu_movies[:5]),
)
