import datetime
import json

import pytest

from Client.ImportExpenses import parse_line
from Models import Common
from Models.HealthModel import Health
from Models.MoviesModel import Movies
from Models.ReminderModel import Reminder


def test_reminder_ids_count_up_per_user(db):
    data = {"EventName": "x", "StartDate": "2026-01-01", "Interval": "1", "IntervalType": "Days", "Comments": ""}
    for user in ("demo", "demo", "other", "demo"):
        Reminder().saveReminder(user, data)

    assert [r["ReminderId"] for r in db.Reminders.find({"UserId": "demo"})] == [1, 2, 3]


@pytest.mark.parametrize("text, amount", [("10.5", 10.5), ("100", 100), ("99.999", 100),
                                          ("nan", None), ("inf", None), ("", None), (None, None)])
def test_parse_amount(text, amount):
    assert Common.parse_amount(text) == amount


def test_expenses_keep_paise(db, logged_in, post):
    today = str(datetime.date.today())
    fields = {"ExpenseDate": today, "Category": "Food", "Description": ""}
    assert post("/save_expense", dict(fields, Amount="10.50")) == "success"
    assert post("/save_expense", dict(fields, Amount="abc")) == "error"

    assert [r["Amount"] for r in db.Expense.find({"UserId": "demo"})] == [10.5]
    assert parse_line(today + ",Food,45.75,Tea", "demo")["Amount"] == 45.75
    listed = logged_in.get("/getcurrentmonthexpensedetails").get_data(as_text=True)
    assert json.loads(listed.split("`^`")[0])["Amount"] == 10.5


def test_movie_charts_count_watched_movies_up_to_new_year(db):
    seen = []
    collection = db.Movies
    collection.aggregate = lambda pipeline: seen.append(pipeline) or []
    Movies().get_count_by_type("demo")
    Movies().get_count_per_month("demo")

    assert seen[0][0]["$match"]["Watched"] is True
    assert seen[1][0]["$match"]["WatchDate"]["$lt"] == datetime.datetime(datetime.date.today().year + 1, 1, 1)


@pytest.mark.parametrize("month, average, last, warned", [
    (100, 0, 0, False), (100, 40000, 0, False), (100, 0, 40000, False),
    (36000, 40000, 0, True), (36000, 0, 40000, True), (100, 3000, 0, True)])
def test_spending_warning_ignores_missing_figures(db, logged_in, monkeypatch, month, average, last, warned):
    from Models.ExpenseModel import Expense
    monkeypatch.setattr(Expense, "getCurrentMonthAmount", lambda self, userid: month)
    monkeypatch.setattr(Expense, "getAverageMonthlyExpense", lambda self, userid: average)
    monkeypatch.setattr(Expense, "get_nth_month_amount", lambda self, **kwargs: last)

    html = logged_in.get("/summary").get_data(as_text=True)

    assert ("Spending is running high" in html) is warned


def test_exercise_defaults_to_the_day_it_is_saved(db, monkeypatch):
    from Models import HealthModel
    monkeypatch.setattr(HealthModel, "today_date", lambda: datetime.datetime(2030, 1, 2))
    Health().update_exercise_status("demo", True)

    assert db.Health.find({"UserId": "demo"})[0]["RecordDate"] == datetime.datetime(2030, 1, 2)
