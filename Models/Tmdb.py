"""Calls to The Movie Database (TMDB). Never log a request here: it carries the API key."""
import re
import time

import requests

API = "https://api.themoviedb.org/3"
CHECK_URL = API + "/authentication"
# A v3 API key or a v4 read access token: no spaces, only these characters.
KEY_PATTERN = re.compile(r"^[A-Za-z0-9._-]{16,500}$")
ATTEMPTS = 5   # connections to TMDB can drop now and then
_V3_KEY = re.compile(r"^[0-9a-fA-F]{32}$")


class TmdbError(Exception):
    """A request that failed. The message never contains the key."""


class KeyRefused(TmdbError):
    pass


def _options(key, **params):
    if _V3_KEY.match(key):
        return {"params": dict(params, api_key=key)}
    return {"params": params, "headers": {"Authorization": "Bearer " + key}}


def _results(key, path, **params):
    """The "results" of a GET, retried when the connection fails or TMDB is busy."""
    problem = "Couldn't read a reply from TMDB."
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(0.5 * attempt)
        try:
            response = requests.get(API + path, timeout=10, **_options(key, **params))
            if response.status_code == 200:
                return response.json()["results"]
        except (requests.RequestException, ValueError, KeyError):
            # Not re-raised or chained: it can quote the URL, which may hold the key.
            continue
        if response.status_code == 401:
            raise KeyRefused("TMDB refused the key.")
        problem = "TMDB answered %d." % response.status_code
        if response.status_code != 429 and response.status_code < 500:
            break
    raise TmdbError(problem)


def search_movie(key, title):
    """TMDB's movies matching a title, most relevant first."""
    return _results(key, "/search/movie", query=title, include_adult="false")


def recommendations(key, movie_id):
    return _results(key, "/movie/%d/recommendations" % movie_id)


def check_key(key):
    """'ok', 'invalid' (TMDB refused it) or 'unreachable'."""
    options = _options(key)
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(0.5 * attempt)
        try:
            status = requests.get(CHECK_URL, timeout=5, **options).status_code
        except requests.RequestException:
            continue
        if status == 200:
            return "ok"
        if status == 401:
            return "invalid"
        if status != 429 and status < 500:
            break
    return "unreachable"
