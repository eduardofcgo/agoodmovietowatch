#!/bin/sh

set -e

cd "$(dirname "$0")"

python3 scripts/download.py
python3 scripts/database.py
python3 scripts/stevenlu.py
python3 scripts/publish.py
python3 scripts/stremio.py
python3 scripts/update_readme.py
