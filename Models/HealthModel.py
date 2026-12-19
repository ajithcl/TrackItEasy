import pymongo
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient
import datetime
from Models import Common


def today_date():
    return datetime.datetime.combine(datetime.date.today(), datetime.time())


class Health:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.HealthCollection = self.db.Health

    def get_exercise_status(self, userid, record_date=None):
        record_date = record_date or today_date()
        output = "error"
        try:
            result_set = self.HealthCollection.find_one({"UserId": userid,
                                                         "RecordDate": record_date})
            if result_set:
                output = result_set["ExerciseStatus"]
            else:
                output = "?"
        except Exception:
            # traceback.print_exc()
            output = "error"
        return output

    def update_exercise_status(self, userid, exercise_status, record_date=None):
        record_date = record_date or today_date()
        result = self.HealthCollection.update_one({"UserId": userid,
                                                   "RecordDate": record_date},
                                                  {'$set': {'ExerciseStatus': exercise_status}},
                                                  upsert=True)
        return result

    def get_exercise_dates(self, userid, start_date, end_date):
        """Dates (midnight datetimes) marked as exercised between start_date and end_date inclusive, oldest first."""
        cursor = self.HealthCollection.find({"UserId": userid,
                                             "RecordDate": {"$gte": start_date, "$lte": end_date},
                                             "ExerciseStatus": True},
                                            {"RecordDate": 1, "_id": 0}).sort("RecordDate", pymongo.ASCENDING)
        return [doc["RecordDate"] for doc in cursor]

    def get_current_year_counts(self, userid):
        """Days exercised in each month this year, as chart data."""
        current_year = datetime.date.today().year
        rows = self.HealthCollection.aggregate(
            [{"$match": {"UserId": userid,
                         "RecordDate": {"$gte": datetime.datetime(current_year, 1, 1),
                                        "$lte": datetime.datetime(current_year, 12, 31)},
                         "ExerciseStatus": True}},
             {"$group": {"_id": {"month": {"$month": "$RecordDate"}}, "MonthlyCount": {"$sum": 1}}}])
        return Common.month_series({r["_id"]["month"]: r["MonthlyCount"] for r in rows})


SEVERITIES = ["mild", "moderate", "severe"]


class Sickness:
    """One record per illness. An EndDate of None means it's still going on."""

    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.sickness = self.db.Sickness

    def _query(self, userid, sickness_id):
        try:
            return {"_id": ObjectId(sickness_id), "UserId": userid}
        except (InvalidId, TypeError):
            return None

    def create_sickness(self, data):
        return self.sickness.insert_one(data).acknowledged

    def update_sickness(self, userid, sickness_id, changes):
        """False if it isn't this user's record."""
        query = self._query(userid, sickness_id)
        if query is None:
            return False
        return self.sickness.update_one(query, {"$set": changes}).matched_count > 0

    def delete_sickness(self, userid, sickness_id):
        query = self._query(userid, sickness_id)
        if query is None:
            return False
        return self.sickness.delete_one(query).deleted_count > 0

    def get_overview(self, userid, today=None):
        """Every illness, newest first, and the number of sick days in each year.
        A day covered by two illnesses is counted once."""
        today = today or datetime.date.today()
        records, sick_days = [], set()
        for row in self.sickness.find({"UserId": userid}).sort("StartDate", pymongo.DESCENDING):
            first = row["StartDate"].date()
            last = row["EndDate"].date() if row["EndDate"] else today
            days = (last - first).days + 1
            sick_days.update(first + datetime.timedelta(days=n) for n in range(days))
            records.append({"_id": str(row["_id"]), "Illness": row["Illness"],
                            "StartDate": first.isoformat(),
                            "EndDate": row["EndDate"].date().isoformat() if row["EndDate"] else "",
                            "Days": days, "Severity": row["Severity"], "AbleToWalk": row["AbleToWalk"],
                            "Hospitalised": row["Hospitalised"], "Notes": row["Notes"]})
        per_year = {}
        for day in sick_days:
            per_year[day.year] = per_year.get(day.year, 0) + 1
        return {"records": records, "days_per_year": per_year}
