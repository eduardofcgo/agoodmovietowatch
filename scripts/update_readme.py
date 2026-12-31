import logging
import re
from datetime import datetime, timezone

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s: %(message)s"
)

today = datetime.now(timezone.utc).date().isoformat()

with open("readme.md", encoding="utf-8") as readme_file:
    readme = readme_file.read()

readme, replaced = re.subn(r"(?m)^Last extract: .*$", f"Last extract: {today}", readme)

if not replaced:
    raise SystemExit("There is no 'Last extract: ' line in readme.md to update")

with open("readme.md", "w", encoding="utf-8") as readme_file:
    readme_file.write(readme)

logging.info("Last extract: %s", today)
