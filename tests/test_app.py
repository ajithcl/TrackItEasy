import datetime
import io
import json

import pandas as pd
import pytest
from werkzeug.test import Client as BrowserClient

PAGES = ["/", "/medical", "/summary", "/expenses", "/books", "/movies", "/journal", "/reminders",
         "/learnings", "/health", "/feelings", "/settings", "/login", "/register"]
TODAY = datetime.datetime.combine(datetime.date.today(), datetime.time())


def get(browser, path):
    response = browser.get(path)
    assert response.status_code == 200, (path, response.status)
    return response.get_data(as_text=True)


@pytest.mark.parametrize("path", PAGES)
def test_page_renders_logged_out(browser, path):
    assert "<html" in get(browser, path)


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


def test_register_then_log_in(browser, post):
    assert post("/postregistration", {"UserId": "demo", "Password": "longenough"}) == "success"
    assert post("/checklogin", {"UserId": "demo", "password": "wrong-password"}) == "error"
    assert "logout-link" not in get(browser, "/")
    assert post("/checklogin", {"UserId": "demo", "password": "longenough"}) == "success"
    assert "logout-link" in get(browser, "/")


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
                  {"Category": "Nope", "Amount": 5, "ExpenseDate": "2026-12-01"},
                  {"Category": "Food", "Amount": 7, "ExpenseDate": "1925-12-01"}]).to_excel(workbook, index=False)
    workbook.seek(0)
    response = logged_in.post("/upload_expenses", data={"expense_file": (workbook, "e.xlsx")})
    result = json.loads(response.get_data())
    assert (result["ok"], result["failed"]) == (1, 2), result
    assert [e["Amount"] for e in db.Expense.documents] == [120]


def test_each_browser_has_its_own_login(db, new_browser, log_in):
    alice, bob, stranger = new_browser(), new_browser(), new_browser()
    log_in(alice, "alice")
    assert stranger.post("/savelearning", data={"Subject": "x"}).get_data(as_text=True) == "error"
    assert "alice" not in get(stranger, "/learnings")
    log_in(bob, "bob")
    alice.post("/savelearning", data={"Subject": "from alice"})
    bob.post("/savelearning", data={"Subject": "from bob"})
    assert [(d["UserId"], d["Subject"]) for d in db.Learnings.documents] == [
        ("alice", "from alice"), ("bob", "from bob")]
    assert "from bob" not in get(alice, "/learnings")


def test_logout_only_logs_out_that_browser(new_browser, log_in):
    first, second = new_browser(), new_browser()
    log_in(first, "alice")
    log_in(second, "bob")
    assert first.post("/logout").get_data(as_text=True) == "success"
    assert "logout-link" not in get(first, "/")
    assert "logout-link" in get(second, "/")


def test_session_holds_no_password_and_id_changes_at_login(controller, browser, log_in):
    get(browser, "/")
    before = browser.get_cookie("webpy_session_id").value
    log_in(browser)
    after = browser.get_cookie("webpy_session_id").value
    assert before != after
    assert before not in controller.session.store
    assert set(controller.session.store[after]["account"]) == {"UserId", "LastLoggedInTime"}


def test_session_saved_before_the_fix_is_not_trusted(controller, browser):
    get(browser, "/")
    session_id = browser.get_cookie("webpy_session_id").value
    old = dict(controller.session.store[session_id], user={"UserId": "alice"})
    del old["account"]
    controller.session.store[session_id] = old
    assert "logout-link" not in get(browser, "/learnings")


# Every handler that accepts a POST, so a new one is covered without editing the tests.
def post_routes():
    import Controller
    urls = Controller.urls
    return [path for path, name in zip(urls[::2], urls[1::2]) if hasattr(getattr(Controller, name), "POST")]


@pytest.mark.parametrize("path", post_routes())
def test_post_without_the_token_is_refused(logged_in, path):
    # The plain Werkzeug client method: no X-CSRF-Token header.
    assert BrowserClient.post(logged_in, path).status_code == 403


@pytest.mark.parametrize("token", [None, "", "wrong", "other browser's"])
def test_nothing_is_saved_without_this_browsers_token(db, new_browser, log_in, token):
    victim, other = new_browser(), new_browser()
    log_in(victim, "alice")
    if token == "other browser's":
        token = other.csrf_token()
    headers = {} if token is None else {"X-CSRF-Token": token}
    response = BrowserClient.post(victim, "/savelearning", data={"Subject": "forged"}, headers=headers)
    assert response.status_code == 403
    assert db.Learnings.documents == []


def test_token_changes_at_login(browser, log_in):
    before = browser.csrf_token()
    log_in(browser)
    assert browser.csrf_token() != before


def test_logout_cannot_be_triggered_by_a_link(logged_in):
    assert logged_in.get("/logout").status_code == 405
    assert "logout-link" in get(logged_in, "/")


@pytest.mark.parametrize("path", ["/", "/login", "/register"])
def test_both_layouts_carry_the_token(browser, path):
    assert browser.csrf_token() in get(browser, path)


def test_summary_embeds_chart_data_safely(db, logged_in):
    db.Movies.aggregate = lambda pipeline: (
        [{"_id": "</script><b>x", "Count": 3}] if "$MovieType" in str(pipeline) else [])
    html = get(logged_in, "/summary")
    assert "</script><b>x" not in html
    assert "\\u003c/script>" in html
    assert 'data-chart="MoviesTypes"' in html
    assert 'data-chart="BooksPerYear"' not in html


@pytest.mark.parametrize("day", ["0005-10-30", "2062-01-01", "not a date"])
def test_expense_with_an_implausible_date_is_not_saved(db, logged_in, post, day):
    fields = {"ExpenseDate": day, "Amount": "5", "Category": "Food", "Description": ""}
    assert post("/save_expense", fields) == "error"
    assert db.Expense.documents == []
