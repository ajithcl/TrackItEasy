"""Books, journal, learnings and reminders."""
import datetime
import json

import pytest
from bson import ObjectId
from werkzeug.test import Client as BrowserClient

from Models.BookModel import Book
from Models.JournalModel import Journal
from Models.LearningsModel import Learning
from Models.ReminderModel import Reminder

TODAY = datetime.datetime.combine(datetime.date.today(), datetime.time())
OPEN_END = datetime.datetime(9999, 12, 31)
BOOK = {"hiddenbookid": "", "BookName": "Dune", "StartDate": "2026-03-01", "EndDate": "2026-03-10",
        "RelatedTo": "Fiction", "Author": "Herbert", "Comments": "Good"}
NOTE = {"subject": "Plans", "notes": "Secret plans", "radio_priority": "Important"}


def add_book(db, userid="demo", **changes):
    book = dict({"UserId": userid, "BookName": "Emma", "StartDate": datetime.datetime(2026, 1, 1),
                 "EndDate": OPEN_END, "RelatedTo": "", "Author": "Austen", "Comments": "",
                 "PrivateInfo": False}, **changes)
    db.Books.insert_one(book)
    return str(book["_id"])


def add_note(db, userid="demo", **changes):
    note = dict({"UserId": userid, "Subject": "Theirs", "Notes": "Private words", "PriorityLevel": "Normal",
                 "EncodedInformation": False, "CreatedDate": TODAY, "UpdatedDate": TODAY}, **changes)
    db.Journal.insert_one(note)
    return str(note["_id"])


def add_reminder(db, userid="demo"):
    reminder = {"UserId": userid, "EventName": "Renew", "StartDate": TODAY, "ReminderDate": TODAY,
                "IntervalPeriod": "1", "IntervalType": "Days", "Comments": "", "ReminderId": 1}
    db.Reminders.insert_one(reminder)
    return str(reminder["_id"])


def page(browser, path):
    response = browser.get(path)
    assert response.status_code == 200
    return response.get_data(as_text=True)


@pytest.mark.parametrize("path", ["/books", "/journal", "/learnings", "/reminders"])
def test_pages_open_when_logged_out_and_show_nobodys_data(db, browser, path):
    add_book(db, BookName="Hidden book")
    add_note(db, Subject="Hidden note")
    db.Learnings.insert_one({"UserId": "demo", "Subject": "Hidden lesson", "LearnedDate": TODAY})

    assert "Hidden" not in page(browser, path)


@pytest.mark.parametrize("path", ["/savebook", "/createjournal", "/savelearning", "/savereminder",
                                  "/deletebook", "/delete_journal_one", "/delete_reminder_one"])
def test_posts_without_the_csrf_token_are_refused(db, logged_in, path):
    response = BrowserClient.post(logged_in, path, data=BOOK)

    assert response.status_code == 403
    assert not db.Books.find() and not db.Journal.find() and not db.Reminders.find()


# ---- Books ----

def test_adds_edits_reads_and_deletes_a_book(db, logged_in, post):
    assert post("/savebook", BOOK) == "success"
    saved = db.Books.find()[0]
    assert (saved["UserId"], saved["BookName"], saved["EndDate"]) == ("demo", "Dune", datetime.datetime(2026, 3, 10))
    assert saved["PrivateInfo"] is False

    book_id = str(saved["_id"])
    assert post("/savebook", dict(BOOK, hiddenbookid=book_id, BookName="Dune Messiah", PrivateInfo="on")) == "success"
    one = json.loads(page(logged_in, "/getbookone?_id=" + book_id))
    assert (one["BookName"], one["EndDate"], one["PrivateInfo"]) == ("Dune Messiah", "2026-03-10", "True")
    assert len(db.Books.find()) == 1

    assert post("/deletebook", {"_id": book_id}) == "success"
    assert not db.Books.find()
    assert post("/deletebook", {"_id": book_id}) == "error"


def test_blank_book_dates_mean_started_today_and_still_reading(db, logged_in, post):
    post("/savebook", dict(BOOK, StartDate="", EndDate=""))

    saved = db.Books.find()[0]
    assert (saved["StartDate"], saved["EndDate"]) == (TODAY, OPEN_END)
    one = json.loads(page(logged_in, "/getbookone?_id=" + str(saved["_id"])))
    assert (one["EndDate"], one["PrivateInfo"]) == ("", "")


def test_books_page_lists_own_books(db, logged_in):
    add_book(db, BookName="Still reading")
    add_book(db, BookName="Finished one", EndDate=datetime.datetime(2026, 2, 1))
    add_book(db, "other", BookName="Not mine")

    html = page(logged_in, "/books")

    assert "Still reading" in html and "Finished one" in html and "Not mine" not in html


def test_book_counts_and_charts(db):
    add_book(db, BookName="Now")
    add_book(db, BookName="Done", EndDate=datetime.datetime(2026, 2, 1))

    assert Book().getReadInProgressBookList("demo") == [{"Name": "Now"}]
    assert Book().getReadInProgressBookList("nobody") is None
    assert Book().getCompletedBooksCount("demo") == 1

    db.Books.aggregate_rows = [{"_id": 2024, "Count": 2}, {"_id": 2026, "Count": 1},
                               {"_id": 9999, "Count": 5}, {"_id": None, "Count": 1}]
    assert Book().get_books_per_year("demo") == {"labels": ["2024", "2025", "2026"], "values": [2, 0, 1]}
    db.Books.aggregate_rows = [{"_id": 1, "Count": 3}]
    assert Book().get_books_per_month("demo")["values"][0] == 3


def test_book_save_failures_are_reported(db, monkeypatch):
    def fail(document):
        raise OSError("disk full")
    monkeypatch.setattr(db.Books, "insert_one", fail)

    assert Book().createBook1({}) == "error"


# ---- Journal ----

def test_adds_edits_reads_and_deletes_a_note(db, logged_in, post):
    assert post("/createjournal", NOTE) == "success"
    saved = db.Journal.find()[0]
    assert (saved["UserId"], saved["EncodedInformation"], saved["CreatedDate"]) == ("demo", False, TODAY)

    note_id = str(saved["_id"])
    changes = dict(NOTE, objectid_input=note_id, subject="New plans", radio_priority="Normal", encode_data="on")
    assert post("/updatejournal", changes) == "success"
    one = json.loads(post("/getjournalone", {"ObjectId": note_id}))
    assert (one["Subject"], one["EncodedInformation"], one["PriorityLevel"]) == ("New plans", True, "Normal")

    assert post("/delete_journal_one", {"objectid": note_id}) == "success"
    assert post("/delete_journal_one", {"objectid": note_id}) == "error"
    assert post("/getjournalone", {"ObjectId": note_id}) == "error"
    assert post("/getjournalone", {"ObjectId": "not-an-id"}) == "error"


def test_long_notes_are_shortened_in_the_list(db, logged_in):
    add_note(db, Subject="Long", Notes="a" * 240 + "TAIL")

    html = page(logged_in, "/journal")

    assert "a" * 240 + "…" in html and "TAIL" not in html


def test_journal_count_and_save_failures(db, monkeypatch):
    add_note(db)
    add_note(db, "other")
    assert Journal().getCountjournalsForUser("demo") == 1

    def fail(*args, **kwargs):
        raise OSError("disk full")
    monkeypatch.setattr(db.Journal, "insert_one", fail)
    monkeypatch.setattr(db.Journal, "update_one", fail)

    assert Journal().createNewJournal({}) == "error"
    assert Journal().updateJournal(dict(NOTE, objectid_input=str(ObjectId()))) == "error"


# ---- Learnings ----

def test_saves_a_learning_and_lists_only_own(db, logged_in, post):
    db.Learnings.insert_one({"UserId": "other", "Subject": "Not mine", "LearnedDate": TODAY})

    assert post("/savelearning", {"Subject": "  Knots  "}) == "success"

    saved = db.Learnings.find({"UserId": "demo"})[0]
    assert (saved["Subject"], saved["LearnedDate"]) == ("Knots", TODAY)
    html = page(logged_in, "/learnings")
    assert "Knots" in html and "Not mine" not in html


@pytest.mark.parametrize("fields", [{}, {"Subject": ""}, {"Subject": "   "}])
def test_blank_learnings_are_refused(db, logged_in, post, fields):
    assert post("/savelearning", fields) == "error"
    assert not db.Learnings.find()


def test_learning_needs_a_login(db, post):
    assert post("/savelearning", {"Subject": "x"}) == "error"
    assert not db.Learnings.find()


def test_current_month_and_year_boundaries(db):
    this_month = TODAY.replace(day=1)
    last_year = datetime.datetime(TODAY.year - 1, 12, 31)
    for subject, day in (("month start", this_month), ("last year", last_year)):
        db.Learnings.insert_one({"UserId": "demo", "Subject": subject, "LearnedDate": day})

    for rows in (Learning().getLearningsForCurrentMonth("demo"), Learning().getLearningsForCurrentYear("demo")):
        assert [row["Subject"] for row in rows] == ["month start"]


# ---- Reminders ----

def test_saves_lists_and_deletes_a_reminder(db, logged_in, post):
    add_reminder(db, "other")
    fields = {"EventName": "Passport", "StartDate": "2026-01-31", "Interval": "1", "IntervalType": "Months",
              "Comments": "Renew"}

    assert post("/savereminder", fields) == "success"

    rows = [json.loads(row) for row in page(logged_in, "/getallreminders").split("`^`") if row]
    assert [(r["EventName"], r["ReminderDate"]) for r in rows] == [("Passport", "2026-02-28")]
    assert post("/delete_reminder_one", {"_id": rows[0]["_id"]}) == "success"
    assert post("/delete_reminder_one", {"_id": rows[0]["_id"]}) == "error"


@pytest.mark.parametrize("changes", [{"EventName": "  "}, {"StartDate": "soon"}, {"Interval": "0"},
                                     {"Interval": "x"}, {"IntervalType": "Weeks"}])
def test_invalid_reminders_are_refused(db, logged_in, post, changes):
    fields = dict({"EventName": "A", "StartDate": "2026-01-01", "Interval": "1", "IntervalType": "Days"}, **changes)

    assert post("/savereminder", fields) == "error"
    assert not db.Reminders.find()


def test_reminders_need_a_login(db, browser, post):
    add_reminder(db)

    assert post("/savereminder", {"EventName": "A"}) == "error"
    assert page(browser, "/getallreminders") == ""


def test_upcoming_and_overdue_reminders(db):
    add_reminder(db)

    assert [r["EventName"] for r in Reminder().get_n_reminders("demo", TODAY, 5)] == ["Renew"]
    assert [r["EventName"] for r in Reminder().get_n_pending_reminders("demo")] == ["Renew"]


def test_reminder_save_failures_are_reported(db, monkeypatch):
    def fail(document):
        raise OSError("disk full")
    monkeypatch.setattr(db.Reminders, "insert_one", fail)
    fields = {"EventName": "A", "StartDate": "2026-01-01", "Interval": "1", "IntervalType": "Year", "Comments": ""}

    assert Reminder().saveReminder("demo", fields) == "error"


# ---- Known gaps: these handlers don't check who owns the record. Remove the mark when fixed. ----

GAP = pytest.mark.xfail(strict=True, reason="no ownership check, see Known issues in docs/ARCHITECTURE.md")


@GAP
def test_cannot_read_another_users_book(db, logged_in):
    book_id = add_book(db, "other", BookName="Theirs")

    assert "Theirs" not in logged_in.get("/getbookone?_id=" + book_id).get_data(as_text=True)


@GAP
def test_cannot_change_another_users_book(db, logged_in, post):
    book_id = add_book(db, "other")

    post("/savebook", dict(BOOK, hiddenbookid=book_id))

    assert db.Books.find()[0]["UserId"] == "other" and db.Books.find()[0]["BookName"] == "Emma"


@GAP
def test_cannot_delete_another_users_book(db, logged_in, post):
    post("/deletebook", {"_id": add_book(db, "other")})

    assert db.Books.find()


@GAP
def test_cannot_read_another_users_note(db, logged_in, post):
    note_id = add_note(db, "other")

    assert "Private words" not in post("/getjournalone", {"ObjectId": note_id})


@GAP
def test_cannot_change_another_users_note(db, logged_in, post):
    post("/updatejournal", dict(NOTE, objectid_input=add_note(db, "other")))

    assert db.Journal.find()[0]["Subject"] == "Theirs"


@GAP
def test_cannot_delete_another_users_note(db, logged_in, post):
    post("/delete_journal_one", {"objectid": add_note(db, "other")})

    assert db.Journal.find()


@GAP
def test_cannot_delete_another_users_reminder(db, logged_in, post):
    post("/delete_reminder_one", {"_id": add_reminder(db, "other")})

    assert db.Reminders.find()
