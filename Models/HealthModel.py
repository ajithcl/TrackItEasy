import pymongo
from pymongo import MongoClient
import datetime
from Models import Common

# Get the current date
current_date = datetime.datetime.strftime(datetime.date.today(), "%Y-%m-%d")
current_date = datetime.datetime.strptime(current_date, "%Y-%m-%d")


class Health:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.HealthCollection = self.db.Health

    def get_exercise_status(self, userid, record_date=current_date):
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

    def update_exercise_status(self, userid, exercise_status, record_date=current_date):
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
