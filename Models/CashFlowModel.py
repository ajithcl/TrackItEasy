"""Cash flow: income compared with expenses and savings, month by month and year by year.

Nothing is stored here; it reads the Income, Expense and Savings collections through their
Models. "Left over" is income less expenses less savings (net of withdrawals): money that came
in but isn't recorded anywhere. It isn't a bank balance.
"""
import datetime

from Models import ExpenseModel, IncomeModel, SavingModel


def summarise(income, expenses, savings):
    """One period's figures. With no income, "left over" and the rates can't be worked out,
    so they are None rather than a misleading negative."""
    has_income = income > 0
    return {"income": income,
            "expenses": expenses,
            "savings": savings,
            "leftover": income - expenses - savings if has_income else None,
            "savings_rate": round(savings * 100 / income, 1) if has_income else None,
            "expense_rate": round(expenses * 100 / income, 1) if has_income else None}


def combine(income, expenses, savings, today):
    """Builds the Cash flow page's data from three {year: [twelve monthly totals]} dicts.

    "years" has, for each year from the first record to the last (and this year), twelve
    monthly summaries and the year's total. Months after today are marked "future". "cards"
    has this month, this year and all time. "yearly" is one summary per year, oldest first.
    """
    zero = [0] * 12
    known = set(income) | set(expenses) | set(savings) | {today.year}
    all_years = range(min(known), max(known) + 1)   # years in between included, as zeros
    years, yearly = {}, []
    grand = [0, 0, 0]

    for year in all_years:
        inc, exp, sav = income.get(year, zero), expenses.get(year, zero), savings.get(year, zero)
        months = []
        for m in range(12):
            month = summarise(inc[m], exp[m], sav[m])
            month["month"] = m + 1
            month["future"] = (year, m + 1) > (today.year, today.month)
            months.append(month)
        totals = (sum(inc), sum(exp), sum(sav))
        grand = [g + t for g, t in zip(grand, totals)]
        years[str(year)] = {"months": months, "total": summarise(*totals)}
        yearly.append(dict(summarise(*totals), year=year))

    this_year = years[str(today.year)]
    return {"today": {"year": today.year, "month": today.month},
            "cards": {"month": {k: v for k, v in this_year["months"][today.month - 1].items()
                                if k not in ("month", "future")},
                      "year": this_year["total"],
                      "all": summarise(*grand)},
            "years": years,
            "yearly": yearly}


def get_cash_flow(userid, today=None):
    today = today or datetime.date.today()
    return combine(IncomeModel.Income().get_month_totals(userid),
                   ExpenseModel.Expense().get_month_totals(userid),
                   SavingModel.Saving().get_month_totals(userid),
                   today)
