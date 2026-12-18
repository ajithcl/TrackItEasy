import datetime
from types import SimpleNamespace

import pytest

from Models import Common, ExpenseModel, MoviesModel, ReminderModel, SettingsModel, UserAccountModel

D = datetime.date


@pytest.mark.parametrize("today, weeks", [
    (D(2026, 12, 1), 5),
    (D(2026, 12, 18), 3),   # used to come out as -49
    (D(2026, 12, 31), 1),
    (D(2027, 2, 28), 1),
])
def test_remaining_weeks_in_month(today, weeks):
    assert Common.get_remaining_weeknumbers_in_month(today) == weeks


def test_month_start_and_end_dates():
    dates = Common.get_months_start_end_dates(month_n=2, year_n=2028)
    assert dates["StartDate"] == datetime.datetime(2028, 2, 1)
    assert dates["EndDate"] == datetime.datetime(2028, 2, 29)


@pytest.mark.parametrize("start, interval_type, interval, expected", [
    (D(2026, 12, 20), "Days", 15, D(2027, 1, 4)),
    (D(2027, 1, 31), "Months", 1, D(2027, 2, 28)),
    (D(2028, 2, 29), "Year", 1, D(2029, 2, 28)),
])
def test_reminder_dates_follow_the_calendar(start, interval_type, interval, expected):
    assert ReminderModel.Reminder().getReminderDate(start, interval_type, interval) == expected


def test_settings_add_ignores_case_and_delete_reports_what_happened():
    settings = SettingsModel.Settings()
    assert settings.add_setting("demo", "Expenses", "Category", "Food") == "success"
    assert settings.add_setting("demo", "Expenses", "Category", "FOOD") == "exists"
    assert settings.add_setting("other", "Expenses", "Category", "Food") == "success"
    assert settings.delete_setting("demo", "Expenses", "Category", "Food") is True
    assert settings.delete_setting("demo", "Expenses", "Category", "Food") is False
    assert len(settings.get_settings("other", "Expenses", "Category")) == 1


def test_password_is_hashed_and_checked(db):
    login = UserAccountModel.Login()
    assert login.createUser(SimpleNamespace(UserId="demo", Password="correct horse")) == "success"
    assert db.UserData.documents[0]["Password"] != b"correct horse"
    assert login.checkUser(SimpleNamespace(UserId="demo", password="correct horse"))["UserId"] == "demo"
    assert login.checkUser(SimpleNamespace(UserId="demo", password="wrong")) is False
    assert not login.checkUser(SimpleNamespace(UserId="nobody", password="correct horse"))


def test_current_month_totals_only_count_this_user_and_month(db):
    today = datetime.datetime.combine(D.today(), datetime.time())
    last_month = today.replace(day=1) - datetime.timedelta(days=1)
    for userid, amount, when in [("demo", 100, today), ("demo", 50, today),
                                 ("demo", 999, last_month), ("other", 999, today)]:
        db.Expense.insert_one({"UserId": userid, "Amount": amount, "ExpenseDate": when, "Category": "Food"})
    expense = ExpenseModel.Expense()
    assert expense.getCurrentMonthAmount("demo") == 150
    assert expense.getTodaysExpense("demo") == 150
    assert expense.getMonthlyExpenseCategorySplit("demo") == {"Food": 150}


def test_month_series_fills_gaps_up_to_this_month():
    series = Common.month_series({2: 5})
    assert series["labels"][:3] == ["Jan", "Feb", "Mar"]
    assert series["values"][:3] == [0, 5, 0]
    assert len(series["labels"]) == max(D.today().month, 2)
    assert Common.month_series({}) == {"labels": [], "values": []}


def test_year_series_fills_gaps_and_ranked_series_sorts():
    assert Common.year_series({2023: 1, 2025: 3}) == {"labels": ["2023", "2024", "2025"], "values": [1, 0, 3]}
    assert Common.ranked_series({"Drama": 1, None: 4}) == {"labels": ["Not set", "Drama"], "values": [4, 1]}


def test_movie_chart_data(db):
    db.Movies.aggregate_rows = [{"_id": {"Language": "Tamil"}, "Count": 2}, {"_id": {"Language": "Hindi"}, "Count": 7}]
    assert MoviesModel.Movies().get_count_by_language("demo") == {"labels": ["Hindi", "Tamil"], "values": [7, 2]}


def test_expense_trend_groups_months_by_year(db):
    db.Expense.aggregate_rows = [{"_id": {"year": 2026, "month": 2}, "MonthlyTotal": 20},
                                 {"_id": {"year": 2025, "month": 12}, "MonthlyTotal": 10}]
    trend = ExpenseModel.Expense().get_all_expense_trend("demo")
    assert [s["year"] for s in trend["series"]] == [2025, 2026]
    assert trend["series"][0]["values"] == [None] * 11 + [10]
    assert trend["series"][1]["values"][:3] == [None, 20, None]


@pytest.mark.parametrize("day, ok", [
    (D(5, 10, 30), False),
    (D(1999, 12, 31), False),
    (D(2000, 1, 1), True),
    (D.today(), True),
    (D.today() + datetime.timedelta(days=366), True),
    (D.today() + datetime.timedelta(days=367), False),
])
def test_plausible_expense_dates(day, ok):
    assert Common.is_plausible_expense_date(day) is ok
