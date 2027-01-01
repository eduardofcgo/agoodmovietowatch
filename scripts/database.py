import os
import re
import shutil
import sqlite3

import base
from imdb import imdb_id
from log import log

conn = sqlite3.connect("agoodmovietowatch.db")
cursor = conn.cursor()

# Always rebuilt from base.json
cursor.executescript(
    """
    drop view if exists unique_movie;
    drop table if exists movie;
    drop table if exists mood;
    drop table if exists genre;
    drop table if exists movie_mood;
    drop table if exists movie_genre;

    create table movie(
        id integer primary key,
        slug text,
        type text,
        title text,
        name text,
        year integer,
        thumbnail text,
        detailed_image text,
        creation_date integer,
        staff_rating integer,
        short_summary text,
        is_very_best integer,
        is_premium integer,
        wikilink text,
        imdb text,
        imdb_id text,
        runtime text
    );
    create table mood(
        id integer primary key,
        slug text,
        name text
    );
    create table genre(
        id integer primary key,
        slug text,
        name text
    );
    create table movie_mood(
        movie_id integer,
        mood_id integer
    );
    create table movie_genre(
        movie_id integer,
        genre_id integer
    );

    -- The movies that can be published: the ones with an IMDb id, and only the
    -- latest when the site has published the same movie again
    create view unique_movie as
    select *
    from (
        select
            *,
            row_number() over (
                partition by imdb_id order by creation_date desc, id desc
            ) as position
        from movie
        where imdb_id is not null
    )
    where position = 1;
    """
)

known = base.load()

for table in ("mood", "genre"):
    cursor.executemany(
        f"insert into {table}(id, slug, name) values (:id, :slug, :name)",
        known[table + "s"].values(),
    )

columns = [
    "id",
    "slug",
    "title",
    "name",
    "year",
    "thumbnail",
    "detailed_image",
    "creation_date",
    "staff_rating",
    "short_summary",
    "is_very_best",
    "is_premium",
    "wikilink",
    "imdb",
    "imdb_id",
    "runtime",
]

for movie in known["movies"].values():
    # The title on the site has the year, ex: Ever After (1998)
    name, year = re.match(
        r"^(.*?)(?:\s*\((\d{4})\))?$", movie["title"].strip()
    ).groups()
    movie = {**movie, "name": name, "year": year, "imdb_id": imdb_id(movie["imdb"])}

    cursor.execute(
        f"""
        insert into movie (type, {", ".join(columns)})
        values ('movie', {", ".join("?" for _ in columns)})
        """,
        [movie.get(column) for column in columns],
    )
    cursor.executemany(
        "insert into movie_mood(movie_id, mood_id) values (?, ?)",
        [(movie["id"], mood_id) for mood_id in movie.get("moods") or []],
    )
    cursor.executemany(
        "insert into movie_genre(movie_id, genre_id) values (?, ?)",
        [(movie["id"], genre_id) for genre_id in movie.get("genres") or []],
    )


conn.commit()

for table in ("movie", "mood", "genre", "movie_mood", "movie_genre"):
    count = cursor.execute(f"select count(*) from {table}").fetchone()[0]
    log.info("%s: %d rows", table, count)

conn.execute("vacuum")
conn.close()

os.makedirs("publish", exist_ok=True)
shutil.copy("agoodmovietowatch.db", "publish/agoodmovietowatch.sqlite")
