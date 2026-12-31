import logging
import os
import shutil

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s: %(message)s"
)

try:
    os.makedirs("publish")
except FileExistsError:
    pass

shutil.copy("agoodmovietowatch.db", "publish/agoodmovietowatch.sqlite")

shutil.copy("stevenlu.json", "publish/stevenlu.json")
shutil.copy("stevenlu-latest.json", "publish/stevenlu-latest.json")

for name in sorted(os.listdir("publish")):
    logging.info("publish/%s: %d bytes", name, os.path.getsize(f"publish/{name}"))
