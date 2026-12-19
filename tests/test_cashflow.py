import datetime
import json

from Models import CashFlowModel
from Models.CashFlowModel import combine, summarise


def months(**values):
    """Twelve monthly totals, with the named months (jan=..., mar=...) filled in."""
    names = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    return [values.get(name, 0) for name in names]


def test_summarise():
    assert summarise(1000, 600, 300) == {"income": 1000, "expenses": 600, "savings": 300, "leftover": 100,
                                         "savings_rate": 30.0, "expense_rate": 60.0}
    assert summarise(1000, 1200, 100)["leftover"] == -300
    # Negative savings (more withdrawn than saved) adds to what's left over.
    assert summarise(1000, 600, -200)["leftover"] == 600


def test_no_income_gives_no_leftover_or_rates():
    s = summarise(0, 500, 100)
    assert (s["leftover"], s["savings_rate"], s["expense_rate"]) == (None, None, None)


def test_combine():
    today = datetime.date(2026, 3, 20)
    data = combine({2026: months(jan=1000, mar=1000), 2024: months(dec=500)},
                   {2026: months(jan=400, feb=300, mar=700)},
                   {2026: months(jan=200, mar=-100)},
                   today)

    assert list(data["years"]) == ["2024", "2025", "2026"]   # the empty year in between is included
    year = data["years"]["2026"]
    assert year["months"][0]["leftover"] == 400
    assert year["months"][1]["leftover"] is None              # February: expenses but no income
    assert year["months"][2]["savings"] == -100
    assert [m["future"] for m in year["months"][1:4]] == [False, False, True]
    assert year["total"] == summarise(2000, 1400, 100)

    assert data["cards"]["month"] == summarise(1000, 700, -100)
    assert data["cards"]["year"] == year["total"]
    assert data["cards"]["all"] == summarise(2500, 1400, 100)
    assert [y["year"] for y in data["yearly"]] == [2024, 2025, 2026]
    assert data["yearly"][0]["income"] == 500
    assert data["today"] == {"year": 2026, "month": 3}


def test_combine_with_nothing_recorded():
    data = combine({}, {}, {}, datetime.date(2026, 3, 20))
    assert list(data["years"]) == ["2026"]
    assert data["cards"]["all"]["leftover"] is None


def test_reads_the_three_collections_for_one_user(db):
    when = datetime.datetime(2026, 3, 5)
    db.Income.insert_one({"UserId": "demo", "IncomeDate": when, "Source": "Salary", "Amount": 1000})
    db.Income.insert_one({"UserId": "someone", "IncomeDate": when, "Source": "Salary", "Amount": 5000})
    db.Expense.insert_one({"UserId": "demo", "ExpenseDate": when, "Amount": 300, "Category": "Food"})
    db.Expense.insert_one({"UserId": "demo", "ExpenseDate": when, "Amount": "200", "Category": "Food"})  # old text amount
    db.Expense.insert_one({"UserId": "demo", "ExpenseDate": "2026-03-05", "Amount": 999})  # no real date: skipped
    db.Savings.insert_one({"UserId": "demo", "SavingDate": when, "Type": "SIP", "Amount": 250})
    db.Savings.insert_one({"UserId": "demo", "SavingDate": when, "Type": "SIP", "Amount": -50})

    data = CashFlowModel.get_cash_flow("demo", today=datetime.date(2026, 3, 20))

    assert data["cards"]["month"] == summarise(1000, 500, 200)


def test_pages_need_a_login(browser):
    assert "See your cash flow" in browser.get("/cashflow").get_data(as_text=True)
    assert browser.get("/getcashflow").get_data(as_text=True) == "error"


def test_get_cash_flow_returns_json(db, logged_in, post):
    logged_in.get("/income")
    today = str(datetime.date.today())
    post("/save_income", {"IncomeDate": today, "Amount": "1000", "Source": "Salary"})
    logged_in.get("/savings")
    post("/save_saving", {"SavingDate": today, "Amount": "300", "Type": "SIP", "Direction": "deposit"})

    page = logged_in.get("/cashflow").get_data(as_text=True)
    assert 'id="cf-year"' in page

    data = json.loads(logged_in.get("/getcashflow").get_data(as_text=True))
    assert data["cards"]["month"]["income"] == 1000
    assert data["cards"]["month"]["savings"] == 300
    assert data["cards"]["month"]["savings_rate"] == 30.0
