import datetime
from types import SimpleNamespace

import pytest
import requests

from Models import Tmdb
from scripts import tmdb_trial

KEY = "0123456789abcdef0123456789abcdef"


def movie(name, language="Tamil", day=1, **changes):
    return dict({"UserId": "demo", "MovieName": name, "Language": language, "Watched": True,
                 "WatchDate": datetime.datetime(2026, 1, day)}, **changes)


def result(identifier, title, language="ta", year="2020"):
    return {"id": identifier, "title": title, "original_title": title, "original_language": language,
            "release_date": year + "-01-01"}


def test_picks_each_language_in_turn_with_thumbs_up_first():
    movies = [movie("New", day=9), movie("Liked", day=1, Rating="up"), movie("Disliked", Rating="down"),
              movie("Later", Watched=False), movie("new ", day=2), movie("Eng", "English", day=3)]
    assert [m["MovieName"] for m in tmdb_trial.pick(movies, 10)] == ["Liked", "Eng", "New"]
    assert len(tmdb_trial.pick(movies, 2)) == 2


def test_match_prefers_title_and_language():
    hindi, tamil = result(1, "Ghilli", "hi"), result(2, "Ghilli", "ta")
    assert tmdb_trial.best_match([hindi, tamil], "ghilli", "Tamil") == (tamil, True)
    assert tmdb_trial.best_match([hindi], "Ghilli", "Tamil") == (hindi, False)
    remake = result(3, "Ghilli", "ta", "1990")
    assert tmdb_trial.best_match([tamil, remake], "Ghilli", "Tamil") == (tamil, False)
    assert tmdb_trial.best_match([], "Ghilli", "Tamil") == (None, False)


def test_trial_reports_and_changes_nothing(db, capsys, monkeypatch):
    db.ServerConfig.insert_one({"Name": "TmdbApiKey", "Value": KEY})
    db.Movies.insert_one(movie("Found", day=2, Comments="private note"))
    db.Movies.insert_one(movie("Missing"))
    before = db.Movies.find()
    sent = []

    def get(url, params, **options):
        sent.append((url, params))
        if url.endswith("/recommendations"):
            found = [result(9, "Suggested")]
        else:
            found = [result(1, "Found")] if params["query"] == "Found" else []
        return SimpleNamespace(status_code=200, json=lambda: {"results": found})

    monkeypatch.setattr(Tmdb.requests, "get", get)
    assert tmdb_trial.main(["demo"]) == 0
    output = capsys.readouterr().out
    assert "matched: Found (2020, ta)" in output and "Suggested" in output and "no match" in output
    assert db.Movies.find() == before
    assert "private note" not in str(sent)
    assert KEY not in output


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(Tmdb.time, "sleep", lambda seconds: None)


def test_a_dropped_connection_is_retried(monkeypatch):
    calls = []

    def get(url, **options):
        calls.append(url)
        if len(calls) < 3:
            raise requests.ConnectionError()
        return SimpleNamespace(status_code=200, json=lambda: {"results": ["ok"]})

    monkeypatch.setattr(Tmdb.requests, "get", get)
    assert Tmdb.recommendations(KEY, 1) == ["ok"]
    assert len(calls) == 3


@pytest.mark.parametrize("failure, code, message", [
    (requests.ConnectionError("url?api_key=" + KEY), 0, "skipped"),
    (401, 1, "Stopped at")])
def test_trial_handles_failures_without_showing_the_key(db, capsys, monkeypatch, failure, code, message):
    db.ServerConfig.insert_one({"Name": "TmdbApiKey", "Value": KEY})
    db.Movies.insert_one(movie("Found"))

    def get(url, **options):
        if isinstance(failure, Exception):
            raise failure
        return SimpleNamespace(status_code=failure)

    monkeypatch.setattr(Tmdb.requests, "get", get)
    assert tmdb_trial.main(["demo"]) == code
    output = capsys.readouterr().out
    assert message in output and KEY not in output


def test_trial_needs_a_key(db, capsys):
    assert tmdb_trial.main(["demo"]) == 1
    assert "Settings page" in capsys.readouterr().out
