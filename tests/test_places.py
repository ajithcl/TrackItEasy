import datetime
import json

import pytest


def place(**changes):
    return dict({"Name": " Ooty ", "Country": "India", "Latitude": "11.41", "Longitude": "76.69",
                 "Notes": "tea", "Status": "visited", "Type": "visited", "FromDate": "2010-05-02",
                 "ToDate": ""}, **changes)


def saved(db):
    return db.Places.find({"UserId": "demo"})


def test_adds_a_visited_place(db, logged_in, post):
    assert post("/save_place", place()) == "success"

    row = saved(db)[0]
    assert (row["Name"], row["Latitude"]) == ("Ooty", 11.41)
    assert row["Visits"][0]["ToDate"] == datetime.datetime(2010, 5, 2)

    listed = json.loads(logged_in.get("/getplaces").get_data(as_text=True))
    assert listed[0]["Visits"][0]["FromDate"] == "2010-05-02"


def test_a_home_with_no_end_date_is_ongoing(db, logged_in, post):
    assert post("/save_place", place(Type="lived")) == "success"
    assert saved(db)[0]["Visits"][0]["ToDate"] is None


@pytest.mark.parametrize("kind", ["visited", "lived"])
def test_a_new_place_needs_no_date(db, logged_in, post, kind):
    assert post("/save_place", place(Type=kind, FromDate="")) == "success"

    visit = saved(db)[0]["Visits"][0]
    assert (visit["Type"], visit["FromDate"], visit["ToDate"]) == (kind, None, None)
    listed = json.loads(logged_in.get("/getplaces").get_data(as_text=True))
    assert (listed[0]["Visits"][0]["FromDate"], listed[0]["Visits"][0]["ToDate"]) == ("", "")


def test_undated_visits_are_listed_last(db, logged_in, post):
    post("/save_place", place(FromDate=""))
    place_id = str(saved(db)[0]["_id"])
    for start in ("2012-01-01", "2020-01-01"):
        assert post("/save_visit", {"PlaceId": place_id, "Type": "visited", "FromDate": start}) == "success"

    listed = json.loads(logged_in.get("/getplaces").get_data(as_text=True))
    assert [v["FromDate"] for v in listed[0]["Visits"]] == ["2020-01-01", "2012-01-01", ""]


def test_an_added_visit_still_needs_a_date(db, logged_in, post):
    post("/save_place", place(Status="wishlist"))
    place_id = str(saved(db)[0]["_id"])

    assert post("/save_visit", {"PlaceId": place_id, "Type": "visited", "FromDate": ""}) == "error"
    assert saved(db)[0]["Visits"] == []


def test_wish_becomes_visited_and_back(db, logged_in, post):
    assert post("/save_place", place(Status="wishlist", FromDate="")) == "success"
    row = saved(db)[0]
    assert row["Visits"] == []
    place_id = str(row["_id"])

    visit = {"PlaceId": place_id, "Type": "worked", "FromDate": "2020-01-01", "ToDate": "2021-01-01"}
    assert post("/save_visit", visit) == "success"
    visit_id = saved(db)[0]["Visits"][0]["VisitId"]

    assert post("/delete_visit", {"PlaceId": place_id, "VisitId": "nope"}) == "error"
    assert post("/delete_visit", {"PlaceId": place_id, "VisitId": visit_id}) == "success"
    assert saved(db)[0]["Visits"] == []


def test_edit_keeps_visits(db, logged_in, post):
    post("/save_place", place())
    place_id = str(saved(db)[0]["_id"])

    assert post("/save_place", place(Id=place_id, Name="Udhagamandalam")) == "success"

    assert len(saved(db)) == 1
    assert saved(db)[0]["Name"] == "Udhagamandalam"
    assert len(saved(db)[0]["Visits"]) == 1


def test_rejects_bad_input(db, logged_in, post):
    tomorrow = str(datetime.date.today() + datetime.timedelta(days=1))
    for bad in (place(Name="  "), place(Latitude=""), place(Latitude="91"), place(Longitude="nan"),
                place(Type="slept"), place(FromDate="", ToDate="2010-05-02"),
                place(Type="slept", FromDate=""), place(FromDate="1800-01-01"),
                place(FromDate=tomorrow), place(ToDate="2009-01-01"), place(Status="other")):
        assert post("/save_place", bad) == "error", bad
    assert saved(db) == []


def test_cannot_touch_someone_elses_place(db, logged_in, post):
    other = str(db.Places.insert_one({"UserId": "someone", "Visits": []}).inserted_id)

    assert post("/save_place", place(Id=other)) == "error"
    assert post("/save_visit", {"PlaceId": other, "Type": "visited", "FromDate": "2020-01-01"}) == "error"
    assert post("/delete_place", {"Id": other}) == "error"
    assert len(db.Places.find()) == 1


def test_deletes_a_place(db, logged_in, post):
    post("/save_place", place())
    assert post("/delete_place", {"Id": str(saved(db)[0]["_id"])}) == "success"
    assert saved(db) == []


def test_pages_need_a_login(browser):
    assert "Map your life" in browser.get("/places").get_data(as_text=True)
    assert browser.get("/getplaces").get_data(as_text=True) == "error"
