import datetime
import io
import json

import pytest
from PIL import Image

from Models import MedicalModel
from Models.MedicalModel import Medical

TODAY = datetime.date.today()
PDF = b"%PDF-1.4 test"


def fields(**changes):
    return dict({"RecordDate": str(TODAY), "Type": "Consultation", "Title": " Fever  check-up ",
                 "BillAmount": "450.50"}, **changes)


def save(post, **changes):
    return json.loads(post("/save_medical", fields(**changes)))


def upload(browser, record_id, name, data, label="Report"):
    response = browser.post("/upload_medical_file", content_type="multipart/form-data",
                            data={"RecordId": record_id, "Label": label, "upload": (io.BytesIO(data), name)})
    return json.loads(response.get_data(as_text=True))


def overview(browser):
    return json.loads(browser.get("/getmedical").get_data(as_text=True))


def test_saves_edits_and_totals_a_record(db, logged_in, post):
    saved = save(post)
    assert saved["status"] == "success"
    assert save(post, Id=saved["id"], Title="Follow-up")["status"] == "success"

    data = overview(logged_in)
    assert [r["Title"] for r in data["records"]] == ["Follow-up"]
    assert (data["visits_this_year"], data["spend_this_year"]) == (1, 450.5)
    assert not db.Expense.find({}) and not db.Reminders.find({})


def test_bill_and_reminder_are_created_only_once(db, logged_in, post):
    next_visit = str(TODAY + datetime.timedelta(days=30))
    extra = {"AddExpense": "yes", "Remind": "yes", "NextVisitDate": next_visit}
    saved = save(post, **extra)
    save(post, Id=saved["id"], **extra)

    expenses = db.Expense.find({"UserId": "demo"})
    assert [(e["Category"], e["Amount"]) for e in expenses] == [("Medicine", 450.5)]
    reminders = db.Reminders.find({"UserId": "demo"})
    assert [r["ReminderDate"].date().isoformat() for r in reminders] == [next_visit]
    assert overview(logged_in)["next_visit"]["date"] == next_visit


@pytest.mark.parametrize("bad", [
    {"Title": " "}, {"RecordDate": str(TODAY + datetime.timedelta(1))}, {"Type": "Nope"}, {"BillAmount": "-1"},
    {"NextVisitDate": str(TODAY)}, {"BillAmount": "", "AddExpense": "yes"}, {"Remind": "yes"},
    {"SicknessId": "abc"}])
def test_rejects_bad_input(db, logged_in, post, bad):
    assert save(post, **bad)["status"] == "error"
    assert not db.MedicalRecords.find({}) and not db.Expense.find({}) and not db.Reminders.find({})


def test_attaches_shows_and_deletes_files(db, logged_in, post):
    record = save(post)["id"]

    assert upload(logged_in, record, "C:\\scans\\report.pdf", PDF)["status"] == "success"
    attached = overview(logged_in)["records"][0]["Files"][0]
    assert (attached["Name"], attached["ContentType"], attached["Size"]) == ("report.pdf", "application/pdf", len(PDF))

    shown = logged_in.get("/medical_file?id=" + attached["_id"])
    assert shown.data == PDF and shown.headers["Content-Disposition"].startswith("inline")
    assert shown.headers["X-Content-Type-Options"] == "nosniff"
    download = logged_in.get("/medical_file?id=" + attached["_id"] + "&download=1")
    assert download.headers["Content-Disposition"].startswith("attachment")

    assert post("/delete_medical", {"Id": record}) == "success"
    assert not db.MedicalFiles.find({})


def test_heic_photos_become_jpeg():
    photo = io.BytesIO()
    Image.new("RGB", (64, 64), "red").save(photo, "HEIF")

    name, content_type, data = MedicalModel.prepare_file("IMG_1.HEIC", photo.getvalue())

    assert (name, content_type, data[:3]) == ("IMG_1.jpg", "image/jpeg", b"\xff\xd8\xff")


@pytest.mark.parametrize("data", [b"<html><script>alert(1)</script>", b"", b"\x00\x00\x00\x18ftypheicbroken",
                                  PDF + b"0" * MedicalModel.MAX_FILE_BYTES])
def test_rejects_other_and_oversized_files(db, logged_in, post, data):
    record = save(post)["id"]

    assert upload(logged_in, record, "x.pdf", data)["status"] == "error"
    assert not db.MedicalFiles.find({})


def test_nobody_else_can_see_or_change_a_record(db, logged_in, post, new_browser, log_in):
    record = save(post)["id"]
    upload(logged_in, record, "report.pdf", PDF)
    file_id = str(db.MedicalFiles.find({})[0]["_id"])

    for other in (new_browser(), new_browser()):
        if not db.UserData.find({"UserId": "intruder"}):
            log_in(other, "intruder")
        else:   # logged out
            assert other.get("/getmedical").get_data(as_text=True) == "error"
        assert other.get("/medical_file?id=" + file_id).status_code == 404
        assert other.post("/delete_medical", data={"Id": record}).get_data(as_text=True) == "error"
        assert other.post("/delete_medical_file", data={"Id": file_id}).get_data(as_text=True) == "error"
        assert upload(other, record, "x.pdf", PDF)["status"] == "error"

    assert len(db.MedicalRecords.find({})) == 1 and len(db.MedicalFiles.find({})) == 1
    assert Medical().get_file("intruder", file_id) is None


@pytest.mark.parametrize("argv, address", [([], "127.0.0.1:8080"), (["8081"], "127.0.0.1:8081"),
                                           (["8081", "--network"], "0.0.0.0:8081")])
def test_server_listens_on_this_computer_unless_asked(controller, argv, address):
    assert controller.server_address(argv) == address
