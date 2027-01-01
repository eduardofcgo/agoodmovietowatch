import re
from datetime import datetime, timezone

from log import log

today = datetime.now(timezone.utc).date().isoformat()

with open("readme.md", encoding="utf-8") as readme_file:
    readme = readme_file.read()

readme, replaced = re.subn(r"(?m)^Last extract: .*$", f"Last extract: {today}", readme)

if not replaced:
    raise SystemExit("There is no 'Last extract: ' line in readme.md to update")

with open("readme.md", "w", encoding="utf-8") as readme_file:
    readme_file.write(readme)

log.info("Last extract: %s", today)
