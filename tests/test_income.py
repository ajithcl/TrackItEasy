import datetime
import json

from Models.IncomeModel import DEFAULT_SOURCES, Income


def sources(db, userid="demo"):
    return [d["Content"] for d in db.Settings.find({"UserId": userid, "Module": "Income", "Attribute": "Source"})]


def entry(**changes):
    return dict({"IncomeDate": "2026-03-05", "Amount": "50000", "Source": "Salary", "Note": " March "}, **changes)


def test_default_sources_are_added_once_and_stay_removed(db, logged_in, post):
    logged_in.get("/income")
    assert sources(db) == DEFAULT_SOURCES

    assert post("/deletesetting", {"Module": "Income", "Attribute": "Source", "Content": "Rent"}) == "success"
    logged_in.get("/income")
    logged_in.get("/settings")
    assert sources(db) == ["Salary", "Interest"]


def test_settings_page_lists_income_sources(logged_in):
    page = logged_in.get("/settings").get_data(as_text=True)
    assert "Income sources" in page
    assert "Interest" in page


def test_custom_source_can_be_used(logged_in, post):
    logged_in.get("/settings")
    assert post("/addsetting", {"Module": "Income", "Attribute": "Source", "Content": "Dividend"}) == "success"
    assert post("/save_income", entry(Source="Dividend")) == "success"


def test_saves_income(db, logged_in, post):
    logged_in.get("/income")
    assert post("/save_income", entry()) == "success"

    rows = db.Income.find({"UserId": "demo"})
    assert len(rows) == 1
    assert rows[0]["IncomeDate"] == datetime.datetime(2026, 3, 5)
    assert rows[0]["Amount"] == 50000
    assert rows[0]["Source"] == "Salary"
    assert rows[0]["Note"] == "March"


def test_rejects_bad_entries(db, logged_in, post):
    logged_in.get("/income")
    tomorrow = str(datetime.date.today() + datetime.timedelta(days=1))
    for bad in (entry(Amount="0"), entry(Amount="-5"), entry(Amount="abc"), entry(Amount="10.5"),
                entry(IncomeDate=""), entry(IncomeDate=tomorrow), entry(IncomeDate="0005-01-01"),
                entry(Source="Nope")):
        assert post("/save_income", bad) == "error", bad
    assert db.Income.find() == []


def test_logged_out_can_not_save(browser, db):
    response = browser.post("/save_income", data=entry())
    assert response.get_data(as_text=True) == "error"
    assert db.Income.find() == []


def test_deletes_only_your_own_entry(db, logged_in, post):
    logged_in.get("/income")
    post("/save_income", entry())
    other = db.Income.insert_one({"UserId": "someone", "Amount": 1}).inserted_id
    mine = db.Income.find({"UserId": "demo"})[0]["_id"]

    assert post("/delete_income", {"Id": str(other)}) == "error"
    assert post("/delete_income", {"Id": "not-an-id"}) == "error"
    assert post("/delete_income", {"Id": str(mine)}) == "success"
    assert [r["UserId"] for r in db.Income.find()] == ["someone"]


def test_overview_totals(db):
    income = Income()
    for year, month, source, amount in [(2025, 3, "Salary", 900), (2026, 1, "Salary", 1000),
                                        (2026, 3, "Salary", 1000), (2026, 3, "Rent", 300),
                                        (2026, 2, "Salary", 1000)]:
        income.create_income({"UserId": "demo", "IncomeDate": datetime.datetime(year, month, 1),
                              "Source": source, "Amount": amount})
    income.create_income({"UserId": "someone", "IncomeDate": datetime.datetime(2026, 3, 1),
                          "Source": "Salary", "Amount": 99999})

    overview = income.get_overview("demo", today=datetime.date(2026, 3, 20))

    # The average covers April 2025 to March 2026; March 2025 is too old.
    assert overview["totals"] == {"month": 1300, "year": 3300, "average": 1100, "all": 4200}
    assert overview["months"]["2026"]["Salary"][:3] == [1000, 1000, 1000]
    assert overview["months"]["2026"]["Rent"][2] == 300
    assert overview["entries"][0]["IncomeDate"] == "2026-03-01"
    assert income.get_month_totals("demo")[2026][:3] == [1000, 1000, 1300]


def test_pages_need_a_login(browser):
    assert "Track your income" in browser.get("/income").get_data(as_text=True)
    assert browser.get("/getincome").get_data(as_text=True) == "error"


def test_get_income_returns_json(logged_in, post):
    logged_in.get("/income")
    post("/save_income", entry())
    data = json.loads(logged_in.get("/getincome").get_data(as_text=True))
    assert data["totals"]["all"] == 50000
    assert data["entries"][0]["Source"] == "Salary"


def test_income_page_shows_sources(logged_in):
    page = logged_in.get("/income").get_data(as_text=True)
    assert '<option value="Salary">' in page
    assert 'href="/income"' in page and 'href="/cashflow"' in page   # sidebar links
