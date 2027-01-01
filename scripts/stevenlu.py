import json
import os
import sqlite3

from log import log

conn = sqlite3.connect("agoodmovietowatch.db")
cursor = conn.cursor()

cursor.execute(
    """
    select name, imdb_id
    from unique_movie
    order by creation_date desc, id desc
    """
)

stevenlu_movies = [
    {"title": name, "imdb_id": imdb_id} for name, imdb_id in cursor.fetchall()
]


os.makedirs("publish", exist_ok=True)

with open("publish/stevenlu.json", "w") as stevenlu:
    stevenlu_json = json.dumps(stevenlu_movies, indent=4)

    stevenlu.write(stevenlu_json)


with open("publish/stevenlu-latest.json", "w") as stevenlu_latest:
    stevenlu_movies_latest = stevenlu_movies[:50]
    stevenlu_json = json.dumps(stevenlu_movies_latest, indent=4)

    stevenlu_latest.write(stevenlu_json)


log.info(
    "%d movies in stevenlu.json, latest: %s",
    len(stevenlu_movies),
    ", ".join(movie["title"] for movie in stevenlu_movies[:5]),
)
