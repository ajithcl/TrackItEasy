import datetime
import json

from Models.SavingModel import DEFAULT_TYPES, Saving


def types(db, userid="demo"):
    return [d["Content"] for d in db.Settings.find({"UserId": userid, "Module": "Savings", "Attribute": "Type"})]


def entry(**changes):
    return dict({"SavingDate": "2026-03-05", "Amount": "500", "Type": "Gold", "Direction": "deposit",
                 "Note": " coin "}, **changes)


def test_default_types_are_added_once_and_stay_removed(db, logged_in, post):
    logged_in.get("/savings")
    assert types(db) == DEFAULT_TYPES

    assert post("/deletesetting", {"Module": "Savings", "Attribute": "Type", "Content": "Gold"}) == "success"
    logged_in.get("/savings")
    logged_in.get("/settings")
    assert types(db) == ["Fixed Deposit", "SIP"]


def test_custom_type_can_be_used(db, logged_in, post):
    logged_in.get("/settings")
    assert post("/addsetting", {"Module": "Savings", "Attribute": "Type", "Content": "Chit Fund"}) == "success"
    assert post("/save_saving", entry(Type="Chit Fund")) == "success"


def test_saves_deposits_and_withdrawals(db, logged_in, post):
    assert post("/save_saving", entry()) == "success"
    assert post("/save_saving", entry(Amount="200", Direction="withdrawal")) == "success"

    rows = db.Savings.find({"UserId": "demo"})
    assert [r["Amount"] for r in rows] == [500, -200]
    assert rows[0]["SavingDate"] == datetime.datetime(2026, 3, 5)
    assert rows[0]["Note"] == "coin"


def test_rejects_bad_entries(db, logged_in, post):
    tomorrow = str(datetime.date.today() + datetime.timedelta(days=1))
    for bad in (entry(Amount="0"), entry(Amount="-5"), entry(Amount="abc"), entry(SavingDate=""),
                entry(SavingDate=tomorrow), entry(SavingDate="0005-01-01"), entry(Type="Nope"),
                entry(Direction="other")):
        assert post("/save_saving", bad) == "error", bad
    assert db.Savings.find() == []


def test_deletes_only_your_own_entry(db, logged_in, post):
    post("/save_saving", entry())
    other = db.Savings.insert_one({"UserId": "someone", "Amount": 1}).inserted_id
    mine = db.Savings.find({"UserId": "demo"})[0]["_id"]

    assert post("/delete_saving", {"Id": str(other)}) == "error"
    assert post("/delete_saving", {"Id": "not-an-id"}) == "error"
    assert post("/delete_saving", {"Id": str(mine)}) == "success"
    assert [r["UserId"] for r in db.Savings.find()] == ["someone"]


def test_overview_totals(db):
    saving = Saving()
    for year, month, kind, amount in [(2024, 1, "SIP", 1000), (2026, 3, "SIP", 500), (2026, 3, "Gold", 300),
                                      (2026, 4, "SIP", -200)]:
        saving.create_saving({"UserId": "demo", "SavingDate": datetime.datetime(year, month, 1),
                              "Type": kind, "Amount": amount})

    overview = saving.get_overview("demo", today=datetime.date(2026, 3, 20))

    assert overview["totals"] == {"month": 800, "year": 600, "all": 1600}
    assert overview["months"]["2026"]["SIP"][2:4] == [500, -200]
    assert overview["years"] == {"labels": ["2024", "2025", "2026"], "values": [1000, 0, 600],
                                 "accumulated": [1000, 1000, 1600]}
    assert overview["entries"][0]["SavingDate"] == "2026-04-01"


def test_pages_need_a_login(browser):
    assert "Track your savings" in browser.get("/savings").get_data(as_text=True)
    assert browser.get("/getsavings").get_data(as_text=True) == "error"


def test_get_savings_returns_json(logged_in, post):
    post("/save_saving", entry())
    data = json.loads(logged_in.get("/getsavings").get_data(as_text=True))
    assert data["totals"]["all"] == 500


def test_summary_shows_this_month_and_year(logged_in, post):
    today = str(datetime.date.today())
    post("/save_saving", entry(SavingDate=today, Amount="700"))
    post("/save_saving", entry(SavingDate=today, Amount="900", Direction="withdrawal"))

    page = logged_in.get("/summary").get_data(as_text=True)

    assert 'href="/savings"' in page
    assert 'text-danger" data-inr="-200"' in page
    assert 'This year <span data-inr="-200">' in page
