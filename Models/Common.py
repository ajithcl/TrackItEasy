import calendar
import datetime
import math
from datetime import date
from pymongo import MongoClient


# This is the static function
def getCurrentMonthStartEndDates():
    currentYear = datetime.datetime.now().year
    currentMonth = datetime.datetime.now().month
    nxtdt = datetime.date.today()
    continueloop = True
    # Find the last date of the current month
    while continueloop:
        prevdt = nxtdt
        nxtdt = nxtdt + datetime.timedelta(days=1)
        if nxtdt.month == currentMonth:
            continueloop = True
        else:
            continueloop = False

    startDate = date(currentYear, currentMonth, 1)
    endDate = prevdt
    result = {"MonthStartDate": startDate,
              "MonthEndDate": endDate}
    return result


def get_months_start_end_dates(month_n, year_n):
    date_string = str(year_n) + "-" + str(month_n) + "-1"
    start_date = datetime.datetime.strptime(date_string, "%Y-%m-%d")
    continue_loop = True
    nxt_date = start_date
    while continue_loop:
        prevdt = nxt_date
        nxt_date = nxt_date + datetime.timedelta(days=1)
        if nxt_date.month == month_n:
            continue_loop = True
        else:
            continue_loop = False

    return {
        "StartDate": start_date,
        "EndDate": prevdt
    }


def get_remaining_weeknumbers_in_month(curr_date=None):
    """Number of weeks (Monday to Sunday) left in the month, counting the current week. Always at least 1.

    It used to subtract ISO week numbers, which went wrong in December (it took 31 Dec of the
    previous year as the month end, giving -49) and whenever the month end fell in ISO week 1.
    """
    if curr_date is None:
        curr_date = datetime.date.today()
    days_left = calendar.monthrange(curr_date.year, curr_date.month)[1] - curr_date.day
    return (curr_date.weekday() + days_left) // 7 + 1


def get_start_end_dates(userid,
                        collection_name,
                        field_name):
    client = MongoClient()
    db = client.PersonalWebDb
    collection = db[collection_name]

    minDate = None
    maxDate = None

    # Aggregate pipeline to find minimum and maximum dates
    pipeline = []
    document_field = "$" + field_name
    if collection_name == "Movies":
        pipeline = [{"$match": {"UserId": userid,
                                "Watched": True}},
                    {"$group": {
                        "_id": None,
                        "minDate": {"$min": document_field},
                        "maxDate": {"$max": document_field}
                    }}
                    ]
    elif collection_name == "Books":
        pipeline = [{"$match": {"UserId": userid}},
                    {"$group": {
                        "_id": None,
                        "minDate": {"$min": document_field},
                        "maxDate": {"$max": document_field}
                    }}
                    ]

    collection_cursor = list(collection.aggregate(pipeline))

    if collection_cursor:
        minDate = collection_cursor[0]["minDate"]
        maxDate = collection_cursor[0]["maxDate"]

    return {"minDate": minDate,
            "maxDate": maxDate}


# Expense dates outside this range are taken to be typing mistakes (a year of 0005 or 2062).
EARLIEST_EXPENSE_DATE = datetime.date(2000, 1, 1)
EXPENSE_DATE_MAX_DAYS_AHEAD = 366


def is_plausible_expense_date(value):
    """value is a date or datetime."""
    day = datetime.date(value.year, value.month, value.day)
    latest = datetime.date.today() + datetime.timedelta(days=EXPENSE_DATE_MAX_DAYS_AHEAD)
    return EARLIEST_EXPENSE_DATE <= day <= latest


MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def month_series(totals):
    """Chart data from {month number: value} for this year, January to the current month
    (or later, if there's data further ahead). Empty months are zero; no data gives empty lists."""
    if not totals:
        return {"labels": [], "values": []}
    last = max(datetime.date.today().month, max(totals))
    return {"labels": MONTH_NAMES[:last], "values": [totals.get(m, 0) for m in range(1, last + 1)]}


def year_series(totals):
    """Chart data from {year: value}, with zeros for the years in between."""
    if not totals:
        return {"labels": [], "values": []}
    years = range(min(totals), max(totals) + 1)
    return {"labels": [str(y) for y in years], "values": [totals.get(y, 0) for y in years]}


def ranked_series(totals):
    """Chart data from {name: value}, largest first. Blank names are shown as "Not set"."""
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    return {"labels": [str(name or "Not set") for name, _ in ranked], "values": [value for _, value in ranked]}


def amount_of(row):
    """A record's "Amount" as a number, or None if it isn't one. Amounts stored as text
    (some old expenses) are read as numbers; whole numbers come back as int."""
    try:
        amount = float(row.get("Amount"))
    except (TypeError, ValueError):
        return None
    if amount != amount:   # NaN
        return None
    return int(amount) if amount.is_integer() else amount


def parse_amount(value):
    """An amount from a form or a file, to the paisa (int when whole), or None if it isn't a number."""
    try:
        amount = round(float(value), 2)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(amount):
        return None
    return int(amount) if amount.is_integer() else amount


def month_totals_by_year(rows, date_field):
    """{year: [twelve monthly totals of "Amount"]} from records with a date in date_field.

    Records without a real date, or whose amount isn't a number, are skipped.
    """
    years = {}
    for row in rows:
        day = row.get(date_field)
        amount = amount_of(row)
        if not isinstance(day, datetime.date) or amount is None:
            continue
        years.setdefault(day.year, [0] * 12)[day.month - 1] += amount
    return years


def totals_by_field(rows, field):
    """{value of field: total "Amount"}; records whose amount isn't a number are skipped."""
    totals = {}
    for row in rows:
        amount = amount_of(row)
        if amount is not None:
            # Rounded so adding paise doesn't leave 0.30000000000000004.
            totals[row.get(field)] = round(totals.get(row.get(field), 0) + amount, 2)
    return totals
