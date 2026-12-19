"""Monthly budgets per expense category, with history.

Each document says "from this month on, this category's budget is Amount". The budget for a
month is the latest entry for the category that starts on or before it. Amount None means
"no budget from this month on" (the budget was cleared), and 0 means "spend nothing".
Changing a budget adds or updates an entry for the month it applies from, so earlier months
keep the budget they had.
"""
import datetime

from pymongo import MongoClient

from Models import ExpenseModel, IncomeModel

BUDGET_MAX = 10_000_000   # ₹1 crore a month for one category is taken to be a typing mistake


def month_start(year, month):
    return datetime.datetime(year, month, 1)


class Budget:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.budgets = self.db.Budgets

    def get_entries(self, userid):
        """All of this user's entries, oldest first."""
        return sorted(self.budgets.find({"UserId": userid}), key=lambda d: d["EffectiveFrom"])

    @staticmethod
    def budgets_from_entries(entries, year, month):
        """{category: amount} in force in that month, from get_entries' list. Cleared budgets
        are left out."""
        start = month_start(year, month)
        current = {}
        for entry in entries:   # oldest first, so later entries win
            if entry["EffectiveFrom"] <= start:
                current[entry["Category"]] = entry.get("Amount")
        return {category: amount for category, amount in current.items() if amount is not None}

    def get_budgets(self, userid, year, month):
        return self.budgets_from_entries(self.get_entries(userid), year, month)

    def has_budgets(self, userid, year, month):
        return bool(self.get_budgets(userid, year, month))

    def set_budgets(self, userid, year, month, amounts):
        """Sets budgets from the given month on. amounts is {category: whole number or None}.
        Only categories whose budget actually changes are written. Returns how many changed."""
        start = month_start(year, month)
        entries = self.get_entries(userid)
        in_force = {}
        for entry in entries:
            if entry["EffectiveFrom"] <= start:
                in_force[entry["Category"]] = entry.get("Amount")

        changed = 0
        for category, amount in amounts.items():
            if in_force.get(category) == amount:
                continue
            key = {"UserId": userid, "Category": category, "EffectiveFrom": start}
            self.budgets.update_one(key, {"$set": {"Amount": amount}}, upsert=True)
            changed += 1
        return changed


NEAR_LIMIT = 0.8   # "close to the budget" from 80% of it


def add_months(year, month, count):
    index = year * 12 + month - 1 + count
    return index // 12, index % 12 + 1


def status(budget, spent):
    """"none" (no budget), "over", "near" (80% or more of it) or "ok"."""
    if budget is None:
        return "none"
    if spent > budget:
        return "over"
    if budget > 0 and spent >= budget * NEAR_LIMIT:
        return "near"
    return "ok"


def get_overview(userid, year, month, categories, today=None):
    """Budget against actual spending for one month, for the Expenses page and Summary.

    categories is the user's expense categories (Settings order). Categories that have a
    budget or spending that month but aren't in the list (any more) are added after them,
    with "listed" False.
    "avg3" is the average spent per month over the three months before this one (today's
    month), with a month of no spending counted as 0, for setting realistic budgets.
    """
    today = today or datetime.date.today()
    expense = ExpenseModel.Expense()
    start = month_start(year, month)
    end = month_start(*add_months(year, month, 1))
    spent = expense.get_category_totals(userid, start, end)
    budgets = Budget().get_budgets(userid, year, month)
    avg_from = month_start(*add_months(today.year, today.month, -3))
    recent = expense.get_category_totals(userid, avg_from, month_start(today.year, today.month))

    names = list(categories) + sorted(c for c in set(budgets) | set(spent)
                                      if c not in categories and c is not None)
    days_in_month = (end - start).days
    if (year, month) == (today.year, today.month):
        days_left = days_in_month - today.day + 1
        pace = today.day / days_in_month
    elif (year, month) < (today.year, today.month):
        days_left, pace = 0, 1
    else:
        days_left, pace = days_in_month, 0

    rows = []
    for name in names:
        budget, used = budgets.get(name), spent.get(name, 0)
        left = None if budget is None else budget - used
        rows.append({"category": name, "listed": name in categories, "budget": budget, "spent": used,
                     "left": left,
                     "per_day": round(left / days_left) if left is not None and left > 0 and days_left else None,
                     "pct": round(used * 100 / budget, 1) if budget else None,
                     "status": status(budget, used),
                     "avg3": round(recent.get(name, 0) / 3)})

    budgeted = [r for r in rows if r["budget"] is not None]
    total_budget = sum(r["budget"] for r in budgeted)
    total_spent = sum(r["spent"] for r in budgeted)   # spending in categories without a budget isn't held against it
    return {"month": start.strftime("%Y-%m"),
            "label": start.strftime("%B %Y"),
            "current": start.strftime("%Y-%m") == today.strftime("%Y-%m"),
            "pace": round(pace, 3),
            "days_left": days_left,
            "has_budgets": bool(budgeted),
            "rows": rows,
            "total_budget": total_budget,
            "total_spent": total_spent,
            "unbudgeted_spent": sum(r["spent"] for r in rows if r["budget"] is None),
            "total_status": status(total_budget, total_spent) if budgeted else "none",
            "income_average": IncomeModel.Income().get_overview(userid, today)["totals"]["average"]}
