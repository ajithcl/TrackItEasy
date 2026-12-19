"""Savings: money set aside, and withdrawals from it.

A withdrawal is stored as a negative Amount, so every total is a plain sum. Amounts are
what was paid in or taken out, not what an investment is worth today.
"""
import datetime

import pymongo
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

from Models import Common, SettingsModel

DEFAULT_TYPES = ["Fixed Deposit", "SIP", "Gold"]


def add_default_types(userid):
    """Gives a user the starting list of savings types, once. A marker records that it was
    done, so types the user removes don't come back."""
    settings = SettingsModel.Settings()
    if list(settings.get_settings(userid, "Savings", "DefaultsAdded")):
        return
    for content in DEFAULT_TYPES:
        settings.add_setting(userid, "Savings", "Type", content)
    settings.add_setting(userid, "Savings", "DefaultsAdded", "yes")


class Saving:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.savings = self.db.Savings

    def create_saving(self, data):
        return self.savings.insert_one(data)

    def delete_saving(self, userid, saving_id):
        """Removes one of this user's entries. Returns True if something was removed."""
        try:
            object_id = ObjectId(saving_id)
        except (InvalidId, TypeError):
            return False
        return self.savings.delete_one({"_id": object_id, "UserId": userid}).deleted_count > 0

    def get_savings(self, userid):
        """All of this user's entries, newest first."""
        return list(self.savings.find({"UserId": userid}).sort("SavingDate", pymongo.DESCENDING))

    def get_month_totals(self, userid):
        """{year: [twelve monthly totals]}, net of withdrawals, for every year with an entry."""
        return Common.month_totals_by_year(self.get_savings(userid), "SavingDate")

    def get_overview(self, userid, today=None):
        """Everything the Savings page shows.

        "months" has, for each year with entries, twelve totals per type. "years" is the
        net amount per year and "accumulated" the running total at the end of each.
        """
        today = today or datetime.date.today()
        rows = self.get_savings(userid)
        months, yearly, entries = {}, {}, []
        total = this_month = this_year = 0

        for row in rows:
            day, amount = row["SavingDate"], row["Amount"]
            total += amount
            if day.year == today.year:
                this_year += amount
                if day.month == today.month:
                    this_month += amount
            yearly[day.year] = yearly.get(day.year, 0) + amount
            by_type = months.setdefault(str(day.year), {})
            by_type.setdefault(row["Type"], [0] * 12)[day.month - 1] += amount
            entries.append({"_id": str(row["_id"]), "SavingDate": day.strftime("%Y-%m-%d"),
                            "Type": row["Type"], "Amount": amount, "Note": row.get("Note", "")})

        years = Common.year_series(yearly)
        accumulated, running = [], 0
        for value in years["values"]:
            running += value
            accumulated.append(running)

        return {"totals": {"month": this_month, "year": this_year, "all": total},
                "months": months,
                "years": dict(years, accumulated=accumulated),
                "entries": entries}
