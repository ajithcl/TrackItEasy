import datetime
import json

import pytest

from scripts import rate_movies


def movie(**changes):
    return dict({"UserId": "demo", "MovieName": "Film", "MovieType": "Drama", "Language": "Tamil",
                 "WatchDate": datetime.datetime(2026, 3, 5), "Comments": "", "Watched": True}, **changes)


def add(db, **changes):
    return str(db.Movies.insert_one(movie(**changes)).inserted_id)


def form(**changes):
    return dict({"MovieName": "Film", "Type": "Drama", "Language": "Tamil", "WatchDate": "2026-03-05",
                 "Comments": "", "watched": "True"}, **changes)


def test_rates_switches_and_clears(db, logged_in, post):
    movie_id = add(db)
    assert post("/rate_movie", {"Id": movie_id, "Rating": "up"}) == "success"
    assert db.Movies.find_one()["Rating"] == "up"
    assert post("/rate_movie", {"Id": movie_id, "Rating": "down"}) == "success"
    assert db.Movies.find_one()["Rating"] == "down"
    assert post("/rate_movie", {"Id": movie_id, "Rating": ""}) == "success"
    assert "Rating" not in db.Movies.find_one()


def test_rejects_bad_ratings(db, logged_in, post):
    mine = add(db)
    watchlist = add(db, Watched=False)
    other = add(db, UserId="someone")
    for bad in ({"Id": mine, "Rating": "great"}, {"Id": "", "Rating": "up"}, {"Id": "nope", "Rating": "up"},
                {"Id": watchlist, "Rating": "up"}, {"Id": other, "Rating": "up"}):
        assert post("/rate_movie", bad) == "error", bad
    assert all("Rating" not in row for row in db.Movies.find())


def test_logged_out_can_not_rate(browser, db):
    response = browser.post("/rate_movie", data={"Id": add(db), "Rating": "up"})
    assert response.get_data(as_text=True) == "error"
    assert "Rating" not in db.Movies.find_one()


def test_add_form_takes_an_optional_rating(db, logged_in, post):
    assert post("/save_movie", form(MovieName="Rated", Rating="down")) == "success"
    assert post("/save_movie", form(MovieName="Unrated")) == "success"
    watchlist = form(MovieName="Later", Rating="up")
    del watchlist["watched"]
    assert post("/save_movie", watchlist) == "success"
    assert post("/save_movie", form(MovieName="Bad", Rating="great")) == "error"

    saved = {row["MovieName"]: row.get("Rating") for row in db.Movies.find()}
    assert saved == {"Rated": "down", "Unrated": None, "Later": None}


def test_movie_list_carries_id_and_rating(db, logged_in):
    movie_id = add(db, Rating="up")
    rows = json.loads(logged_in.get("/viewallmovies").get_data(as_text=True))
    assert rows[0]["Id"] == movie_id
    assert rows[0]["Rating"] == "up"
    assert "_id" not in rows[0] and "UserId" not in rows[0]


@pytest.mark.parametrize("note", [
    "Boring", "Total waste of time", "disappointing ending", "Not good", "not that great", "Didn\u2019t like it",
    "did not like the climax", "Not worth it", "not bad, but predictable"])
def test_negative_notes_are_thumbs_down(note):
    assert rate_movies.rating_for(note) == "down"


@pytest.mark.parametrize("note", [
    None, "", "Loved it", "average", "slow start", "Not bad", "never boring", "Not a waste", "not too bad",
    "badminton story"])
def test_other_notes_are_thumbs_up(note):
    assert rate_movies.rating_for(note) == "up"


def test_backfill_previews_then_saves(db, capsys):
    add(db, MovieName="Liked", Comments="Loved it")
    add(db, MovieName="Dull one", Comments="dull", WatchDate=datetime.datetime(2026, 2, 1))
    add(db, MovieName="Flipped", Comments="boring", WatchDate=datetime.datetime(2026, 1, 1))
    add(db, MovieName="Kept", Comments="boring", Rating="up")
    add(db, MovieName="Later", Watched=False)
    add(db, MovieName="Theirs", UserId="someone")

    assert rate_movies.main(["demo"]) == 0
    assert "thumbs up 1, thumbs down 2" in capsys.readouterr().out
    assert [row for row in db.Movies.find() if row.get("Rating")] == db.Movies.find({"MovieName": "Kept"})

    assert rate_movies.main(["demo", "--apply", "--up", "2"]) == 0
    saved = {row["MovieName"]: row.get("Rating") for row in db.Movies.find()}
    assert saved == {"Liked": "up", "Dull one": "down", "Flipped": "up", "Kept": "up", "Later": None,
                     "Theirs": None}


def test_backfill_rejects_an_unknown_number(db):
    add(db, Comments="boring")
    with pytest.raises(SystemExit):
        rate_movies.main(["demo", "--apply", "--up", "3"])
    assert "Rating" not in db.Movies.find_one()
