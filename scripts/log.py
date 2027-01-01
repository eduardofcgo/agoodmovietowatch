"""The log of every script: from log import log"""

import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s: %(message)s"
)

log = logging.getLogger("agoodmovietowatch")
