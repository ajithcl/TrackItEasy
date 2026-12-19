import datetime
import json

from Models import BudgetModel
from Models.BudgetModel import Budget, get_overview, status

TODAY = datetime.date.today()
THIS_MONTH = TODAY.strftime("%Y-%m")


def month_key(count):
    year, month = BudgetModel.add_months(TODAY.year, TODAY.month, count)
    return "%04d-%02d" % (year, month)


def add_categories(db, *names, userid="demo"):
    for name in names:
        db.Settings.insert_one({"UserId": userid, "Module": "Expenses", "Attribute": "Category", "Content": name})


def spend(db, day, category, amount, userid="demo"):
    db.Expense.insert_one({"UserId": userid, "ExpenseDate": datetime.datetime(day.year, day.month, day.day),
                           "Category": category, "Amount": amount, "Description": ""})


# ---- Model ----

def test_add_months():
    assert BudgetModel.add_months(2026, 12, 1) == (2027, 1)
    assert BudgetModel.add_months(2026, 1, -3) == (2025, 10)


def test_status():
    assert status(None, 500) == "none"
    assert status(1000, 500) == "ok"
    assert status(1000, 800) == "near"
    assert status(1000, 1000) == "near"
    assert status(1000, 1001) == "over"
    assert status(0, 0) == "ok"
    assert status(0, 1) == "over"


def test_history_keeps_earlier_months(db):
    budget = Budget()
    budget.set_budgets("demo", 2026, 3, {"Food": 15000, "Fuel": 6000})
    budget.set_budgets("demo", 2026, 6, {"Food": 18000, "Fuel": None})

    assert budget.get_budgets("demo", 2026, 2) == {}
    assert budget.get_budgets("demo", 2026, 5) == {"Food": 15000, "Fuel": 6000}
    assert budget.get_budgets("demo", 2026, 6) == {"Food": 18000}
    assert budget.get_budgets("demo", 2027, 1) == {"Food": 18000}
    assert budget.get_budgets("someone", 2026, 5) == {}


def test_only_changes_are_written_and_a_month_is_updated_in_place(db):
    budget = Budget()
    assert budget.set_budgets("demo", 2026, 3, {"Food": 15000, "Fuel": None}) == 1   # Fuel had none already
    assert budget.set_budgets("demo", 2026, 5, {"Food": 15000}) == 0
    assert budget.set_budgets("demo", 2026, 3, {"Food": 16000}) == 1
    assert len(db.Budgets.find()) == 1
    assert budget.get_budgets("demo", 2026, 4) == {"Food": 16000}


def test_zero_is_a_budget(db):
    Budget().set_budgets("demo", 2026, 3, {"Shopping": 0})
    assert Budget().get_budgets("demo", 2026, 3) == {"Shopping": 0}
    assert Budget().has_budgets("demo", 2026, 3)


def test_overview(db):
    today = datetime.date(2026, 12, 11)      # 31 days, so 21 left including today
    Budget().set_budgets("demo", 2026, 12, {"Food": 10000, "Fuel": 2000, "Old": 500})
    spend(db, datetime.date(2026, 12, 2), "Food", 8500)
    spend(db, datetime.date(2026, 12, 3), "Fuel", 2500)
    spend(db, datetime.date(2026, 12, 4), "Medical", 700)
    spend(db, datetime.date(2026, 11, 30), "Food", 9000)    # the three months before: Sep to Nov
    spend(db, datetime.date(2026, 9, 1), "Food", 3000)
    spend(db, datetime.date(2026, 8, 31), "Food", 99999)    # too early for the average
    spend(db, datetime.date(2026, 12, 4), "Food", 5000, userid="someone")

    data = get_overview("demo", 2026, 12, ["Food", "Fuel", "Medical"], today)

    rows = {r["category"]: r for r in data["rows"]}
    assert [r["category"] for r in data["rows"]] == ["Food", "Fuel", "Medical", "Old"]
    assert rows["Food"] == {"category": "Food", "listed": True, "budget": 10000, "spent": 8500, "left": 1500, "per_day": 71,
                            "pct": 85.0, "status": "near", "avg3": 4000}
    assert rows["Fuel"]["status"] == "over" and rows["Fuel"]["per_day"] is None
    assert rows["Medical"]["status"] == "none" and rows["Medical"]["budget"] is None
    assert rows["Old"]["spent"] == 0 and not rows["Old"]["listed"]
    assert data["total_budget"] == 12500 and data["total_spent"] == 11000   # Medical has no budget
    assert data["unbudgeted_spent"] == 700
    assert data["total_status"] == "near"
    assert (data["current"], data["days_left"], data["pace"]) == (True, 21, round(11 / 31, 3))
    assert data["has_budgets"] and data["label"] == "December 2026"


def test_overview_of_past_and_future_months(db):
    today = datetime.date(2026, 12, 11)
    past = get_overview("demo", 2026, 11, [], today)
    future = get_overview("demo", 2027, 1, [], today)
    assert (past["current"], past["pace"], past["days_left"]) == (False, 1, 0)
    assert (future["pace"], future["days_left"]) == (0, 31)
    assert not past["has_budgets"] and past["total_status"] == "none"


# ---- Endpoints ----

def save(post, budgets, month=THIS_MONTH):
    return post("/save_budgets", {"Month": month, "Budgets": json.dumps(budgets)})


def test_save_and_get(db, logged_in, post):
    add_categories(db, "Food", "Fuel")
    spend(db, TODAY, "Food", 900)
    assert save(post, {"Food": "1000", "Fuel": ""}) == "success"

    data = json.loads(logged_in.get("/getbudgets").get_data(as_text=True))
    rows = {r["category"]: r for r in data["rows"]}
    assert rows["Food"]["budget"] == 1000 and rows["Food"]["status"] == "near"
    assert rows["Fuel"]["budget"] is None
    assert data["month"] == THIS_MONTH


def test_save_for_a_later_month(db, logged_in, post):
    add_categories(db, "Food")
    save(post, {"Food": "1000"})
    assert save(post, {"Food": "800"}, month=month_key(1)) == "success"

    def budget_in(month):
        data = json.loads(logged_in.get("/getbudgets?Month=" + month).get_data(as_text=True))
        return data["rows"][0]["budget"]
    assert (budget_in(THIS_MONTH), budget_in(month_key(1)), budget_in(month_key(5))) == (1000, 800, 800)


def test_rejects_bad_budgets(db, logged_in, post):
    add_categories(db, "Food")
    bad = [({"Food": "-5"}, THIS_MONTH), ({"Food": "10.5"}, THIS_MONTH), ({"Food": "abc"}, THIS_MONTH),
           ({"Food": "10000001"}, THIS_MONTH), ({"Food": 100}, THIS_MONTH), ({"Nope": "100"}, THIS_MONTH), ({"Nope": 5}, THIS_MONTH),
           ({}, THIS_MONTH), ({"Food": "100"}, month_key(-1)), ({"Food": "100"}, month_key(13)),
           ({"Food": "100"}, "2026-13"), ({"Food": "100"}, "")]
    for budgets, month in bad:
        assert save(post, budgets, month) == "error", (budgets, month)
    assert post("/save_budgets", {"Month": THIS_MONTH, "Budgets": "not json"}) == "error"
    assert post("/save_budgets", {"Month": THIS_MONTH, "Budgets": "[1]"}) == "error"
    assert db.Budgets.find() == []


def test_a_removed_category_can_still_be_cleared(db, logged_in, post):
    add_categories(db, "Food")
    save(post, {"Food": "1000"})
    db.Settings.delete_one({"Content": "Food"})
    assert save(post, {"Food": ""}) == "success"
    assert Budget().get_budgets("demo", TODAY.year, TODAY.month) == {}


def test_blank_unknown_categories_are_ignored(db, logged_in, post):
    add_categories(db, "Food")
    assert save(post, {"Food": "1000", "Rent": ""}) == "success"
    assert save(post, {"Rent": "1000"}) == "error"
    assert Budget().get_budgets("demo", TODAY.year, TODAY.month) == {"Food": 1000}


def test_get_rejects_bad_months(logged_in):
    for month in ("abc", "1999-12", month_key(13)):
        assert logged_in.get("/getbudgets?Month=" + month).get_data(as_text=True) == "error"
    assert logged_in.get("/getbudgets?Month=" + month_key(-30)).status_code == 200


def test_needs_a_login(browser, db):
    assert browser.get("/getbudgets").get_data(as_text=True) == "error"
    assert browser.post("/save_budgets", data={"Month": THIS_MONTH, "Budgets": "{}"}).get_data(as_text=True) == "error"


def test_expenses_page_has_the_budget_card(logged_in):
    page = logged_in.get("/expenses").get_data(as_text=True)
    assert 'id="budget-card"' in page and 'id="budgetModal"' in page and "budgets.js" in page


# ---- Summary ----

def test_summary_shows_budget_alerts_instead_of_the_old_warning(db, logged_in, post):
    add_categories(db, "Food", "Fuel", "Rent")
    save(post, {"Food": "1000", "Fuel": "1000", "Rent": "100000"})
    spend(db, TODAY, "Food", 1500)
    spend(db, TODAY, "Fuel", 850)

    page = logged_in.get("/summary").get_data(as_text=True)

    assert "Over budget in" in page and "Food (over by" in page
    assert "Close to the limit:" in page and "Fuel (85%)" in page
    assert "Spending is running high" not in page
    assert "Past your monthly budget" not in page    # 2,350 of 102,000 spent
    assert "of <span data-inr=\"102000\">" in page   # weekly budget is worked out from the budget


def test_summary_weekly_budget_ignores_unbudgeted_spending(db, logged_in, post):
    add_categories(db, "Food", "Rent")
    save(post, {"Food": "10000"})
    spend(db, TODAY, "Rent", 50000)

    page = logged_in.get("/summary").get_data(as_text=True)

    assert "Past your monthly budget" not in page
    assert "Over budget in" not in page


def test_summary_without_budgets_is_unchanged(db, logged_in):
    page = logged_in.get("/summary").get_data(as_text=True)
    assert "Over budget in" not in page and "Close to the limit" not in page
