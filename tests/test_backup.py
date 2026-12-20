import datetime
import io
import json
import zipfile

import pytest

from Models.BackupModel import Backup

DAY = datetime.datetime(2026, 3, 4)
PDF = b"%PDF-1.4 test"


def add_data(db, userid="demo"):
    db.Expense.insert_one({"UserId": userid, "ExpenseDate": DAY, "Amount": 10.5, "Category": "Food"})
    db.Sickness.insert_one({"UserId": userid, "Illness": "Flu", "StartDate": DAY, "EndDate": None,
                            "Severity": "Mild", "AbleToWalk": True, "Hospitalised": False, "Notes": ""})
    sickness = db.Sickness.find({"UserId": userid})[0]["_id"]
    db.MedicalRecords.insert_one({"UserId": userid, "Title": "Visit", "SicknessId": str(sickness),
                                  "RecordDate": DAY, "Type": "Consultation", "Doctor": "", "Hospital": "",
                                  "Notes": "", "BillAmount": 0, "NextVisitDate": None, "InExpenses": False,
                                  "ReminderSet": False})
    record = db.MedicalRecords.find({"UserId": userid})[0]["_id"]
    db.MedicalFiles.insert_one({"UserId": userid, "RecordId": str(record), "Name": "a.pdf", "Label": "Bill",
                                "ContentType": "application/pdf", "Size": len(PDF), "Data": PDF})


def restore(browser, content, path="/restore_backup"):
    response = browser.post(path, content_type="multipart/form-data",
                            data={"backup": (io.BytesIO(content), "backup.zip")})
    return json.loads(response.get_data(as_text=True))


def download(browser):
    response = browser.post("/backup")
    assert response.headers["Content-Type"] == "application/zip"
    return response.data


def test_backup_holds_only_this_users_data_and_no_password(db, logged_in):
    add_data(db)
    add_data(db, "someone-else")

    with zipfile.ZipFile(io.BytesIO(download(logged_in))) as archive:
        counts = json.loads(archive.read("manifest.json"))["counts"]
        everything = b"".join(archive.read(name) for name in archive.namelist())
        attached = [name for name in archive.namelist() if name.startswith("files/")]

    assert (counts["Expense"], counts["MedicalFiles"]) == (1, 1)
    assert b"someone-else" not in everything and b"Password" not in everything
    assert len(attached) == 1 and attached[0].endswith("a.pdf")


def test_restore_replaces_data_and_keeps_links(db, logged_in):
    add_data(db)
    content = download(logged_in)
    db.Expense.insert_one({"UserId": "demo", "ExpenseDate": DAY, "Amount": 99, "Category": "Later"})
    add_data(db, "someone-else")

    preview = restore(logged_in, content, "/restore_preview")
    assert ["Expenses", 1] in preview["contents"] and len(db.Expense.find({"UserId": "demo"})) == 2
    assert restore(logged_in, content)["status"] == "success"

    assert [(e["Amount"], e["ExpenseDate"]) for e in db.Expense.find({"UserId": "demo"})] == [(10.5, DAY)]
    record = db.MedicalRecords.find({"UserId": "demo"})[0]
    attached = db.MedicalFiles.find({"UserId": "demo"})[0]
    assert attached["RecordId"] == str(record["_id"]) and bytes(attached["Data"]) == PDF
    assert record["SicknessId"] == str(db.Sickness.find({"UserId": "demo"})[0]["_id"])
    assert len(db.Expense.find({"UserId": "someone-else"})) == 1


def test_restores_into_another_account_without_touching_the_first(db):
    add_data(db)
    manifest, data = Backup.read(io.BytesIO(Backup().create("demo")))

    Backup().restore("new-user", data)

    assert len(db.MedicalRecords.find({"UserId": "demo"})) == 1
    copy = db.MedicalRecords.find({"UserId": "new-user"})[0]
    assert copy["_id"] != db.MedicalRecords.find({"UserId": "demo"})[0]["_id"]


def zipped(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return output.getvalue()


@pytest.mark.parametrize("content", [
    b"not a zip", zipped({"manifest.json": "{}"}),
    zipped({"manifest.json": '{"app": "TrackItEasy", "version": 99}'}),
    zipped({"manifest.json": '{"app": "TrackItEasy", "version": 1}', "data/Expense.json": "{broken"}),
    zipped({"manifest.json": '{"app": "TrackItEasy", "version": 1}',
            "data/MedicalFiles.json": '[{"Name": "x.pdf", "BackupPath": "files/x"}]', "files/x": "<script>"})])
def test_rejects_bad_files_and_changes_nothing(db, logged_in, content):
    add_data(db)

    assert restore(logged_in, content)["status"] == "error"
    assert len(db.Expense.find({"UserId": "demo"})) == 1


def test_a_failed_restore_leaves_the_old_data(db, monkeypatch):
    add_data(db)
    _, data = Backup.read(io.BytesIO(Backup().create("demo")))

    def fail(document):
        raise OSError("disk full")
    monkeypatch.setattr(db.Weight, "insert_one", fail)
    data["Weight"] = [{"Weight": 70}]

    with pytest.raises(OSError):
        Backup().restore("demo", data)

    assert len(db.Expense.find({"UserId": "demo"})) == 1
    assert len(db.MedicalFiles.find({"UserId": "demo"})) == 1


@pytest.mark.parametrize("name,rows", [
    ("Books", '[{"BookName": "No dates"}]'),
    ("Weight", '[{"RecordDate": "2026-03-04", "Weight": 70}]'),
    ("Places", '[{"Name": "X", "Country": "", "Latitude": 0, "Longitude": 0, "Notes": "", "Visits": [{}]}]')])
def test_rejects_records_a_page_could_not_show(db, logged_in, name, rows):
    add_data(db)
    content = zipped({"manifest.json": '{"app": "TrackItEasy", "version": 1}', "data/%s.json" % name: rows})

    result = restore(logged_in, content)

    assert result["status"] == "error" and name in result["message"]
    assert len(db.Expense.find({"UserId": "demo"})) == 1


def test_needs_a_login(db, browser, post):
    assert post("/backup") == "error"
    assert restore(browser, zipped({}))["status"] == "error"


def test_reminds_after_thirty_days(db, logged_in):
    def summary():
        return logged_in.get("/summary").get_data(as_text=True)

    assert "Back up now" not in summary()   # nothing to lose yet
    add_data(db)
    assert "Back up now" in summary()
    download(logged_in)
    assert "Back up now" not in summary()
    later = datetime.date.today() + datetime.timedelta(days=31)
    assert Backup().reminder_due("demo", today=later)


def test_restores_a_visit_with_no_date(db, logged_in):
    db.Places.insert_one({"UserId": "demo", "Name": "Ooty", "Country": "", "Latitude": 0, "Longitude": 0,
                          "Notes": "", "Visits": [{"VisitId": "v", "Type": "visited",
                                                   "FromDate": None, "ToDate": None}]})
    _, data = Backup.read(io.BytesIO(Backup().create("demo")))
    Backup().restore("demo", data)

    assert db.Places.find({"UserId": "demo"})[0]["Visits"][0]["FromDate"] is None
