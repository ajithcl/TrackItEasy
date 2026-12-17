import pymongo
from pymongo import MongoClient
import datetime


class Feelings:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.feelings = self.db.Feelings

    def updateFeeling(self, identifier, data):
        return self.feelings.update_one(identifier, data, upsert=True)

    def getLastUpdatedDate(self, userid):
        result = self.feelings.find({"UserId": userid}).sort("FeltDate", -1).limit(1)
        lastUpdateDate = None
        for rec in result:
            lastUpdateDate = datetime.datetime.date(rec["FeltDate"])
        return lastUpdateDate

    def get_feelings(self, userid, start_date=None, end_date=None):
        """The user's feelings records ({FeltDate, Feelings, Note}) between start_date and end_date inclusive
        (either bound may be None for no limit), oldest first."""
        query = {"UserId": userid}
        date_range = {}
        if start_date is not None:
            date_range["$gte"] = start_date
        if end_date is not None:
            date_range["$lte"] = end_date
        if date_range:
            query["FeltDate"] = date_range
        cursor = self.feelings.find(query, {"FeltDate": 1, "Feelings": 1, "Note": 1, "_id": 0}) \
            .sort("FeltDate", pymongo.ASCENDING)
        return list(cursor)
