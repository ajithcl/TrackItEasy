import datetime
import json

import pytest

from scripts import seed_demo_data


def movie(**changes):
    return dict({"UserId": "demo", "MovieName": "Film", "MovieType": "Drama", "Language": "Tamil",
                 "WatchDate": datetime.datetime(2026, 3, 5), "Comments": "", "Watched": True}, **changes)


def add(db, **changes):
    return str(db.Movies.insert_one(movie(**changes)).inserted_id)


def form(movie_id, **changes):
    return dict({"Id": movie_id, "MovieName": "New name", "Type": "Comedy", "Language": "English",
                 "WatchDate": "2026-04-01", "Comments": "Again", "watched": "True"}, **changes)


def test_edits_every_field_and_keeps_others(db, logged_in, post):
    movie_id = add(db, Rating="up", Extra="kept")
    assert post("/update_movie", form(movie_id, Rating="down")) == "success"
    row = db.Movies.find_one()
    assert (row["MovieName"], row["MovieType"], row["Language"], row["Comments"]) == (
        "New name", "Comedy", "English", "Again")
    assert row["WatchDate"] == datetime.datetime(2026, 4, 1)
    assert (row["Rating"], row["Extra"], row["UserId"]) == ("down", "kept", "demo")


@pytest.mark.parametrize("to_watchlist", [False, True])
def test_edit_removes_rating(db, logged_in, post, to_watchlist):
    data = form(add(db, Rating="up"), Rating="up" if to_watchlist else "")
    if to_watchlist:
        del data["watched"]
    assert post("/update_movie", data) == "success"
    row = db.Movies.find_one()
    assert "Rating" not in row and row["Watched"] is not to_watchlist


def test_rejects_bad_edits(db, logged_in, post):
    mine = add(db)
    other = add(db, UserId="someone")
    for bad in (form("nope"), form(""), form(other), form(mine, MovieName=" "), form(mine, WatchDate="soon"),
                form(mine, Rating="great")):
        assert post("/update_movie", bad) == "error", bad
    assert {row["MovieName"] for row in db.Movies.find()} == {"Film"}


def test_deletes_only_own_movie(db, logged_in, post):
    mine = add(db)
    other = add(db, UserId="someone")
    for bad in ("", "nope", other):
        assert post("/delete_movie", {"Id": bad}) == "error", bad
    assert post("/delete_movie", {"Id": mine}) == "success"
    assert [row["UserId"] for row in db.Movies.find()] == ["someone"]


def test_logged_out_can_not_change(browser, db):
    movie_id = add(db)
    for url, data in (("/update_movie", form(movie_id)), ("/delete_movie", {"Id": movie_id})):
        assert browser.post(url, data=data).get_data(as_text=True) == "error"
    assert db.Movies.find_one()["MovieName"] == "Film"


def test_save_watched_in(db, logged_in, post):
    for name, changes in (("Cinema", {"WatchedIn": "theater"}), ("Sofa", {"WatchedIn": "home"}), ("Unknown", {})):
        assert post("/save_movie", form("", MovieName=name, **changes)) == "success"
    watchlist = form("", MovieName="Later", WatchedIn="theater")
    del watchlist["watched"]
    assert post("/save_movie", watchlist) == "success"
    assert post("/save_movie", form("", MovieName="Bad", WatchedIn="plane")) == "error"
    assert {row["MovieName"]: row.get("WatchedIn") for row in db.Movies.find()} == {
        "Cinema": "theater", "Sofa": "home", "Unknown": None, "Later": None}


def test_edit_watched_in(db, logged_in, post):
    movie_id = add(db, Rating="up")
    assert post("/update_movie", form(movie_id, Rating="up", WatchedIn="theater")) == "success"
    assert db.Movies.find_one()["WatchedIn"] == "theater"
    assert post("/update_movie", form(movie_id, WatchedIn="plane")) == "error"
    assert db.Movies.find_one()["WatchedIn"] == "theater"
    assert post("/update_movie", form(movie_id, Rating="up")) == "success"
    row = db.Movies.find_one()
    assert "WatchedIn" not in row and row["Rating"] == "up"


def test_move_to_watchlist_removes_watched_in(db, logged_in, post):
    data = form(add(db, WatchedIn="home"), WatchedIn="home")
    del data["watched"]
    assert post("/update_movie", data) == "success"
    assert "WatchedIn" not in db.Movies.find_one()


def test_movie_list_carries_watched_in(db, logged_in):
    add(db, MovieName="Cinema", WatchedIn="theater")
    add(db, MovieName="Unknown")
    rows = {row["MovieName"]: row for row in json.loads(logged_in.get("/viewallmovies").get_data(as_text=True))}
    assert rows["Cinema"]["WatchedIn"] == "theater"
    assert "WatchedIn" not in rows["Unknown"]


def test_demo_movies_watched_in():
    rows = seed_demo_data.movies()
    assert {row.get("WatchedIn") for row in rows if row["Watched"]} == {"theater", "home", None}
    watchlist = [row for row in rows if not row["Watched"]]
    assert watchlist and all("WatchedIn" not in row for row in watchlist)


def test_demo_watched_in_leaves_other_demo_data_alone():
    # A draw from the shared generator would change every record made after the movies.
    state = seed_demo_data.rng.getstate()
    day = datetime.datetime(2020, 5, 1)
    assert seed_demo_data.watched_in("Film", 2019, day) == seed_demo_data.watched_in("Film", 2019, day)
    assert seed_demo_data.rng.getstate() == state
