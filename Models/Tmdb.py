"""Calls to The Movie Database (TMDB). Never log a request here: it carries the API key."""
import re

import requests

CHECK_URL = "https://api.themoviedb.org/3/authentication"
# A v3 API key or a v4 read access token: no spaces, only these characters.
KEY_PATTERN = re.compile(r"^[A-Za-z0-9._-]{16,500}$")
_V3_KEY = re.compile(r"^[0-9a-fA-F]{32}$")


def check_key(key):
    """'ok', 'invalid' (TMDB refused it) or 'unreachable'."""
    if _V3_KEY.match(key):
        options = {"params": {"api_key": key}}
    else:
        options = {"headers": {"Authorization": "Bearer " + key}}
    try:
        status = requests.get(CHECK_URL, timeout=5, **options).status_code
    except requests.RequestException:
        return "unreachable"
    if status == 200:
        return "ok"
    return "invalid" if status == 401 else "unreachable"
