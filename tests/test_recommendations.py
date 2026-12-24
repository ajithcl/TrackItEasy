import datetime
import json
from types import SimpleNamespace

import pytest
import requests

from Models import BackupModel, RecommendationModel, Tmdb

KEY = "0123456789abcdef0123456789abcdef"
NOW = datetime.datetime.now()


def watched(db, name, genre="Thriller", days_ago=1, **changes):
    db.Movies.insert_one(dict({"UserId": "demo", "MovieName": name, "MovieType": genre, "Language": "Tamil",
                               "Watched": True, "Comments": "secret note",
                               "WatchDate": NOW - datetime.timedelta(days=days_ago)}, **changes))


def result(identifier, title, genres=(), language="ta"):
    return {"id": identifier, "title": title, "original_title": title, "original_language": language,
            "release_date": "2019-05-01", "poster_path": "/p.jpg", "genre_ids": list(genres)}


@pytest.fixture
def tmdb(monkeypatch):
    """Every search finds an exact match; .similar is what TMDB recommends; .calls records requests."""
    fake = SimpleNamespace(similar=[result(100, "Pick A"), result(101, "Pick B", [53])], status=200,
                           error=None, calls=[])

    def get(url, params, **options):
        fake.calls.append((url, params))
        if fake.error:
            raise fake.error
        found = fake.similar if url.endswith("/recommendations") else [result(len(fake.calls), params["query"])]
        return SimpleNamespace(status_code=fake.status, json=lambda: {"results": found})

    monkeypatch.setattr(Tmdb.requests, "get", get)
    monkeypatch.setattr(Tmdb.time, "sleep", lambda seconds: None)
    return fake


@pytest.fixture
def ready(db, logged_in, post, tmdb):
    """Logged in, key saved, switched on and one movie watched."""
    db.ServerConfig.insert_one({"Name": "TmdbApiKey", "Value": KEY})
    db.Settings.insert_one({"UserId": "demo", "Module": "Movies", "Attribute": "Type", "Content": "Thriller"})
    db.Settings.insert_one({"UserId": "demo", "Module": "Movies", "Attribute": "Language", "Content": "Tamil"})
    watched(db, "Seed")
    assert post("/save_recommendation_setting", {"Enabled": "on"}) == "success"


def fetch(post):
    return json.loads(post("/get_recommendations"))


def titles(post):
    return [m["Title"] for m in fetch(post)["movies"]]


def test_off_by_default_and_sends_nothing(db, logged_in, post, tmdb):
    db.ServerConfig.insert_one({"Name": "TmdbApiKey", "Value": KEY})
    watched(db, "Seed")
    assert fetch(post) == {"status": "off", "movies": [], "hasKey": True}
    assert tmdb.calls == []
    post("/save_recommendation_setting", {"Enabled": "on"})
    post("/save_recommendation_setting", {"Enabled": "off"})
    assert fetch(post)["status"] == "off"
    assert tmdb.calls == []


def test_page_shows_loading_only_when_switched_on_with_a_key(db, logged_in, post, browser):
    def page():
        return browser.get("/movies").get_data(as_text=True)

    post("/save_recommendation_setting", {"Enabled": "on"})
    assert 'data-on="no"' in page()
    db.ServerConfig.insert_one({"Name": "TmdbApiKey", "Value": KEY})
    assert 'data-on="yes"' in page()
    assert "The Movie Database (TMDB) logo" in page()  # TMDB's terms require it
    post("/save_recommendation_setting", {"Enabled": "off"})
    assert 'data-on="no"' in page()


def test_needs_a_key(db, logged_in, post, tmdb):
    post("/save_recommendation_setting", {"Enabled": "on"})
    assert fetch(post) == {"status": "nokey", "movies": [], "hasKey": False}


def test_recommends_genre_matches_first_and_caches(db, ready, post, tmdb):
    answer = fetch(post)
    assert answer["status"] == "ok"
    assert [m["Title"] for m in answer["movies"]] == ["Pick B", "Pick A"]
    assert answer["movies"][0]["Because"] == ["Seed"]
    calls = len(tmdb.calls)
    fetch(post)
    assert len(tmdb.calls) == calls
    assert "secret note" not in str(tmdb.calls)

    watched(db, "Newer", days_ago=0)
    fetch(post)
    assert len(tmdb.calls) > calls


def test_two_top_genres_give_their_latest_seeds(db):
    for number in range(5):
        watched(db, "T%d" % number, days_ago=number)
    watched(db, "Disliked", days_ago=0, Rating="down")
    for number in range(4):
        watched(db, "D%d" % number, "Drama", days_ago=number)
    watched(db, "C", "Comedy")
    seeds = RecommendationModel.seed_candidates(db.Movies.find(), NOW)
    assert [genre for genre, _ in seeds] == ["Thriller", "Drama"]
    assert [m["MovieName"] for m in seeds[0][1]][:3] == ["T0", "T1", "T2"]


def test_old_history_is_used_when_the_last_year_is_thin(db):
    for number in range(6):
        watched(db, "Old%d" % number, "Drama", days_ago=900 + number)
    watched(db, "Recent", "Comedy")
    assert RecommendationModel.seed_candidates(db.Movies.find(), NOW)[0][0] == "Drama"


def test_buttons_remove_picks(db, ready, post):
    fetch(post)
    assert post("/recommendation_action", {"TmdbId": "101", "Action": "watchlist"}) == "success"
    added = db.Movies.find_one({"MovieName": "Pick B"})
    assert added["Watched"] is False
    assert (added["MovieType"], added["Language"], added["TmdbId"]) == ("Thriller", "Tamil", 101)
    assert titles(post) == ["Pick A"]

    count = db.Movies.count_documents({})
    assert post("/recommendation_action", {"TmdbId": "100", "Action": "seen"}) == "success"
    assert db.Movies.count_documents({}) == count
    assert fetch(post)["status"] == "nothing"


def test_rejects_bad_actions(db, ready, post):
    fetch(post)
    for bad in ({"TmdbId": "999", "Action": "dismiss"}, {"TmdbId": "100", "Action": "delete"}, {}):
        assert post("/recommendation_action", bad) == "error", bad
    assert db.MovieHidden.find() == []
    assert post("/save_recommendation_setting", {"Enabled": "yes"}) == "error"


def test_logged_out_gets_nothing(db, browser, tmdb):
    for path in ("/get_recommendations", "/recommendation_action", "/save_recommendation_setting"):
        assert browser.post(path, data={"Enabled": "on"}).get_data(as_text=True) == "error", path
    assert tmdb.calls == [] and db.Settings.find() == []


def test_failures_are_reported_and_not_cached(db, ready, post, tmdb):
    tmdb.error = requests.ConnectionError()
    assert fetch(post)["status"] == "unreachable"
    tmdb.error, tmdb.status = None, 401
    assert fetch(post)["status"] == "refused"
    assert db.MovieRecommendations.find() == []


def test_gives_up_quickly_when_tmdb_is_down(db, ready, post, tmdb):
    for number in range(8):
        watched(db, "More%d" % number)
    tmdb.error = requests.ConnectionError()
    assert fetch(post)["status"] == "unreachable"
    assert len(tmdb.calls) == RecommendationModel.GIVE_UP_AFTER * Tmdb.ATTEMPTS


def test_saved_list_is_shown_when_tmdb_is_down(db, ready, post, tmdb):
    fetch(post)
    watched(db, "Newer", days_ago=0)
    tmdb.error = requests.ConnectionError()
    assert titles(post) == ["Pick B", "Pick A"]
    calls = len(tmdb.calls)
    assert titles(post) == ["Pick B", "Pick A"]
    assert len(tmdb.calls) == calls


def test_backup_keeps_hidden_movies_but_not_the_cache():
    assert "MovieHidden" in BackupModel.COLLECTIONS
    assert "MovieRecommendations" not in BackupModel.COLLECTIONS
