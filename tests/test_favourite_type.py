"""The favourite movie type on the Summary page."""
import datetime
import re

from Models.MoviesModel import Movies

NOW = datetime.datetime(2026, 12, 24)


def add(db, movie_type, days_ago, now=NOW, **changes):
    db.Movies.insert_one({"UserId": "demo", "MovieName": "Film", "MovieType": movie_type, "Language": "Tamil",
                          "WatchDate": now - datetime.timedelta(days=days_ago), "Watched": True, **changes})


def favourite():
    return Movies().get_favourite_type("demo", NOW)


def test_uses_the_last_year_when_there_are_enough_movies(db):
    for days in range(400, 410):
        add(db, "Drama", days)
    for days in range(1, 5):
        add(db, "Thriller", days)
    add(db, "Comedy", 5)
    add(db, "Comedy", 6, Watched=False)
    add(db, "Comedy", 7, UserId="someone")
    assert favourite() == "Thriller"


def test_uses_all_time_when_there_are_few_recent_movies(db):
    for days in (400, 401):
        add(db, "Drama", days)
    add(db, "Thriller", 1)
    assert favourite() == "Drama"


def test_ties(db):
    add(db, "Drama", 2)
    add(db, "Thriller", 1)
    assert favourite() == "Thriller and Drama"
    add(db, "Comedy", 3)
    assert favourite() == "Thriller"


def test_ignores_blank_types_and_missing_dates(db):
    assert favourite() is None
    add(db, "", 1)
    add(db, "Drama", 1, WatchDate=None)
    assert favourite() is None


def summary_text(browser):
    html = browser.get("/summary").get_data(as_text=True)
    return " ".join(re.sub(r"<[^>]+>", " ", html).replace("&middot;", "·").split())


def test_summary_card(db, logged_in):
    assert "Favourite type" not in summary_text(logged_in)
    today = datetime.datetime.now()
    add(db, "Sci-Fi <b>", 0, now=today)
    assert "Favourite type: <strong>Sci-Fi &lt;b&gt;</strong>" in logged_in.get("/summary").get_data(as_text=True)
    for _ in range(2):
        add(db, "Drama", 0, now=today)
    # Only the type follows the count, then the next card.
    assert re.search(r"Movies this year \d+ Favourite type: Drama Learnings this year", summary_text(logged_in))
