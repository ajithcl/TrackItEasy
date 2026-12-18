import datetime
import json

from Models.HealthModel import Sickness


def illness(**changes):
    return dict({"Illness": " Viral  fever ", "StartDate": "2026-03-01", "EndDate": "2026-03-04",
                 "Severity": "moderate", "AbleToWalk": "yes", "Hospitalised": "no", "Notes": ""}, **changes)


def saved(db):
    return db.Sickness.find({"UserId": "demo"})


def test_saves_and_lists_an_illness(db, logged_in, post):
    assert post("/save_sickness", illness()) == "success"

    row = saved(db)[0]
    assert (row["Illness"], row["AbleToWalk"], row["Hospitalised"]) == ("Viral fever", True, False)

    data = json.loads(logged_in.get("/getsickness").get_data(as_text=True))
    assert data["records"][0]["Days"] == 4
    assert data["days_per_year"] == {"2026": 4}


def test_ongoing_illness_can_be_closed(db, logged_in, post):
    post("/save_sickness", illness(EndDate=""))
    assert saved(db)[0]["EndDate"] is None

    assert post("/save_sickness", illness(Id=str(saved(db)[0]["_id"]))) == "success"

    assert len(saved(db)) == 1
    assert saved(db)[0]["EndDate"] == datetime.datetime(2026, 3, 4)


def test_counts_overlapping_and_cross_year_days_once(db):
    for start, end in [((2025, 12, 30), (2026, 1, 2)), ((2026, 1, 1), (2026, 1, 3)), ((2026, 3, 9), None)]:
        Sickness().create_sickness({"UserId": "demo", "Illness": "x", "StartDate": datetime.datetime(*start),
                                    "EndDate": datetime.datetime(*end) if end else None, "Severity": "mild",
                                    "AbleToWalk": True, "Hospitalised": False, "Notes": ""})

    overview = Sickness().get_overview("demo", today=datetime.date(2026, 3, 10))

    assert overview["days_per_year"] == {2025: 2, 2026: 5}


def test_rejects_bad_input(db, logged_in, post):
    tomorrow = str(datetime.date.today() + datetime.timedelta(days=1))
    for bad in (illness(Illness=" "), illness(StartDate=""), illness(EndDate="2026-02-01"),
                illness(StartDate=tomorrow, EndDate=""), illness(EndDate=tomorrow),
                illness(Severity="fatal"), illness(Hospitalised="maybe")):
        assert post("/save_sickness", bad) == "error", bad
    assert saved(db) == []


def test_only_your_own_records_change(db, logged_in, post):
    other = str(db.Sickness.insert_one({"UserId": "someone"}).inserted_id)

    assert post("/save_sickness", illness(Id=other)) == "error"
    assert post("/delete_sickness", {"Id": other}) == "error"
    assert len(db.Sickness.find()) == 1


def test_delete(db, logged_in, post):
    post("/save_sickness", illness())
    assert post("/delete_sickness", {"Id": str(saved(db)[0]["_id"])}) == "success"
    assert saved(db) == []


def test_needs_a_login(browser):
    assert browser.get("/getsickness").get_data(as_text=True) == "error"
