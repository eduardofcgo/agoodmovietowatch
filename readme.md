[![github pages](https://github.com/eduardofcgo/agoodmovietowatch/actions/workflows/gh-pages.yml/badge.svg?branch=master)](https://github.com/eduardofcgo/agoodmovietowatch/actions/workflows/gh-pages.yml)

Always updated with new submissions on [agoodmovietowatch](https://agoodmovietowatch.com/). Movies only, no series.

Last extract: 2026-12-31

 - https://eduardofcgo.github.io/agoodmovietowatch/stevenlu.json
 - https://eduardofcgo.github.io/agoodmovietowatch/stevenlu-latest.json
 - https://eduardofcgo.github.io/agoodmovietowatch/agoodmovietowatch.sqlite

Stremio addon, with catalogs by genre and by mood. Paste this in the addons search:

 - https://eduardofcgo.github.io/agoodmovietowatch/manifest.json

## How it works

`base.json` has every movie ever found, including the ones no longer on the site. It was put together from previous scrapes of this script, since 2020.

`run.sh` runs daily:

 1. `scripts/download.py` merges what is currently on the site into `base.json`. Movies are added or updated, never removed.
 2. `scripts/database.py` rebuilds the database from `base.json`.
 3. `scripts/stevenlu.py` and `scripts/stremio.py` build the other published files from the database.

The workflow then commits `base.json` and the date of the extract.

`history-unverified.json` is not used. It has the IMDb ids that were only published before 2023, when they were guessed by searching for the title, so many are wrong.
