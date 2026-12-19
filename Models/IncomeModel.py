"""Income: money received, such as salary, interest or rent.

Amounts are what actually came in (take-home), in whole rupees, so they can be compared with
expenses and savings on the Cash flow page.
"""
import datetime

import pymongo
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

from Models import Common, SettingsModel

DEFAULT_SOURCES = ["Salary", "Interest", "Rent"]


def add_default_sources(userid):
    """Gives a user the starting list of income sources, once. A marker records that it was
    done, so sources the user removes don't come back."""
    settings = SettingsModel.Settings()
    if list(settings.get_settings(userid, "Income", "DefaultsAdded")):
        return
    for content in DEFAULT_SOURCES:
        settings.add_setting(userid, "Income", "Source", content)
    settings.add_setting(userid, "Income", "DefaultsAdded", "yes")


class Income:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.income = self.db.Income

    def create_income(self, data):
        return self.income.insert_one(data)

    def delete_income(self, userid, income_id):
        """Removes one of this user's entries. Returns True if something was removed."""
        try:
            object_id = ObjectId(income_id)
        except (InvalidId, TypeError):
            return False
        return self.income.delete_one({"_id": object_id, "UserId": userid}).deleted_count > 0

    def get_income(self, userid):
        """All of this user's entries, newest first."""
        return list(self.income.find({"UserId": userid}).sort("IncomeDate", pymongo.DESCENDING))

    def get_month_totals(self, userid):
        """{year: [twelve monthly totals]} for every year with an entry."""
        return Common.month_totals_by_year(self.get_income(userid), "IncomeDate")

    def get_overview(self, userid, today=None):
        """Everything the Income page shows.

        "months" has, for each year with entries, twelve totals per source. "average" is the
        mean of the months that had income, over the last twelve months including this one.
        """
        today = today or datetime.date.today()
        months, entries, recent = {}, [], {}
        total = this_month = this_year = 0
        first_recent = (today.year * 12 + today.month - 1) - 11   # months counted from year 0

        for row in self.get_income(userid):
            day, amount = row["IncomeDate"], row["Amount"]
            total += amount
            if day.year == today.year:
                this_year += amount
                if day.month == today.month:
                    this_month += amount
            index = day.year * 12 + day.month - 1
            if first_recent <= index <= first_recent + 11:
                recent[index] = recent.get(index, 0) + amount
            by_source = months.setdefault(str(day.year), {})
            by_source.setdefault(row["Source"], [0] * 12)[day.month - 1] += amount
            entries.append({"_id": str(row["_id"]), "IncomeDate": day.strftime("%Y-%m-%d"),
                            "Source": row["Source"], "Amount": amount, "Note": row.get("Note", "")})

        average = round(sum(recent.values()) / len(recent)) if recent else 0
        return {"totals": {"month": this_month, "year": this_year, "average": average, "all": total},
                "months": months,
                "entries": entries}
