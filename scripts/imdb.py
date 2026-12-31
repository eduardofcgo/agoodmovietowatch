import re


def imdb_id(url):
    """Extract the IMDb id from any flavour of IMDb link, or None if it isn't one."""
    match = re.search(r"imdb\.com/.*?\btt(\d+)", url or "")

    # Some links on the site have extra leading zeros, ex: tt00418763
    return f"tt{int(match.group(1)):07d}" if match else None


def imdb_url(url):
    id = imdb_id(url)

    return f"https://www.imdb.com/title/{id}/" if id else None
