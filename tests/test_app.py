import datetime
import io
import json

import pandas as pd
import pytest
from werkzeug.test import Client

PAGES = ["/", "/summary", "/expenses", "/books", "/movies", "/journal", "/reminders",
         "/learnings", "/health", "/feelings", "/settings", "/login", "/register"]
TODAY = datetime.datetime.combine(datetime.date.today(), datetime.time())


def get(controller, path):
    response = controller.app.request(path)
    assert response.status.startswith("200"), (path, response.status)
    return response.data.decode()


@pytest.mark.parametrize("path", PAGES)
def test_page_renders_logged_out(controller, path):
    assert "<html" in get(controller, path)


@pytest.mark.parametrize("path", PAGES)
def test_page_renders_logged_in_with_no_data(logged_in, path):
    assert "<html" in get(logged_in, path)


@pytest.mark.parametrize("path, fields", [
    ("/savelearning", {"Subject": "pytest"}),
    ("/savereminder", {"EventName": "x", "StartDate": "2026-01-01", "Interval": "1", "IntervalType": "Days"}),
    ("/updateExerciseStatus", {"ExerciseDate": "2026-01-01"}),
    ("/savefeeling", {"Feeling": "good"}),
    ("/addsetting", {"Module": "Expenses", "Attribute": "Category", "Content": "Food"}),
    ("/deletesetting", {"Module": "Expenses", "Attribute": "Category", "Content": "Food"}),
])
def test_saving_needs_a_login(db, post, path, fields):
    assert post(path, fields) == "error"
    for name in ("Learnings", "Reminders", "Health", "Feelings", "Settings"):
        assert db[name].documents == []


@pytest.mark.parametrize("path, fields", [
    ("/savelearning", {"Subject": "   "}),
    ("/savereminder", {"EventName": "x", "StartDate": "bad", "Interval": "1", "IntervalType": "Days"}),
    ("/savereminder", {"EventName": "x", "StartDate": "2026-01-01", "Interval": "0", "IntervalType": "Days"}),
    ("/updateExerciseStatus", {"ExerciseDate": "2999-01-01"}),
    ("/updateExerciseStatus", {}),
    ("/savefeeling", {"Feeling": "ecstatic"}),
    ("/savefeeling", {"Feeling": "good", "Note": "x" * 281}),
    ("/addsetting", {"Module": "Users", "Attribute": "Password", "Content": "x"}),
    ("/addsetting", {"Module": "Expenses", "Attribute": "Category", "Content": "x" * 41}),
])
def test_bad_input_is_rejected(logged_in, post, path, fields):
    assert post(path, fields) == "error"


@pytest.mark.parametrize("fields", [
    {"UserId": "ab", "Password": "longenough"},
    {"UserId": "has space", "Password": "longenough"},
    {"UserId": "demo", "Password": "short"},
    {"UserId": "demo", "Password": "x" * 73},
    {},
])
def test_registration_rules(db, post, fields):
    assert post("/postregistration", fields) == "invalid"
    assert db.UserData.documents == []


def test_register_then_log_in(controller, post):
    assert post("/postregistration", {"UserId": "demo", "Password": "longenough"}) == "success"
    assert post("/checklogin", {"UserId": "demo", "password": "wrong-password"}) == "error"
    assert controller.session_data["user"] is None
    assert post("/checklogin", {"UserId": "demo", "password": "longenough"}) == "success"
    assert controller.session_data["user"]["UserId"] == "demo"


def test_user_text_is_escaped(db, logged_in):
    db.Learnings.insert_one({"UserId": "demo", "Subject": "<script>alert(1)</script>", "LearnedDate": TODAY})
    html = get(logged_in, "/learnings")
    assert "&lt;script&gt;alert(1)" in html
    assert "<script>alert(1)" not in html


def test_feeling_is_saved_once_per_day_and_note_can_be_cleared(db, logged_in, post):
    assert post("/savefeeling", {"Feeling": "good", "Note": "first"}) == "success"
    assert post("/savefeeling", {"Feeling": "low"}) == "success"
    [saved] = db.Feelings.documents
    assert saved["Feelings"] == "low"
    assert "Note" not in saved


def test_sensitive_journal_text_is_not_sent_to_the_list(logged_in, post):
    fields = {"subject": "Private", "notes": "top-secret-text", "radio_priority": "Normal", "encode_data": "on"}
    assert post("/createjournal", fields) == "success"
    html = get(logged_in, "/journal")
    assert "Private" in html
    assert "top-secret-text" not in html


def test_excel_upload_saves_good_rows_and_reports_bad_ones(db, logged_in):
    db.Settings.insert_one({"UserId": "demo", "Module": "Expenses", "Attribute": "Category", "Content": "Food"})
    workbook = io.BytesIO()
    pd.DataFrame([{"Category": "Food", "Amount": 120, "ExpenseDate": "2026-12-01"},
                  {"Category": "Nope", "Amount": 5, "ExpenseDate": "2026-12-01"}]).to_excel(workbook, index=False)
    workbook.seek(0)
    # web.py's app.request can't send binary bodies, so go through WSGI directly.
    response = Client(logged_in.app.wsgifunc()).post("/upload_expenses",
                                                     data={"expense_file": (workbook, "e.xlsx")})
    result = json.loads(response.get_data())
    assert (result["ok"], result["failed"]) == (1, 1), result
    assert [e["Amount"] for e in db.Expense.documents] == [120]
