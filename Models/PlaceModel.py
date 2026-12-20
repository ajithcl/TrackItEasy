"""Places a person has been to, and places they want to visit.

One document per place. Its visits are kept inside it, so a place with visits has been
visited and a place without any is on the wish list.
"""
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

VISIT_TYPES = ["visited", "lived", "studied", "worked"]
# For these, a visit with no end date is still going on. A plain visit ends the day it started.
ONGOING_TYPES = ["lived", "studied", "worked"]


class Place:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.places = self.db.Places

    def _find_one(self, userid, place_id):
        try:
            object_id = ObjectId(place_id)
        except (InvalidId, TypeError):
            return None
        return self.places.find_one({"_id": object_id, "UserId": userid})

    def _save_visits(self, place, visits):
        result = self.places.update_one({"_id": place["_id"], "UserId": place["UserId"]},
                                        {"$set": {"Visits": visits}})
        return result.acknowledged

    def create_place(self, data, visit=None):
        document = dict(data, Visits=[dict(visit, VisitId=str(ObjectId()))] if visit else [])
        return self.places.insert_one(document).acknowledged

    def update_place(self, userid, place_id, changes):
        """Changes a place's details, not its visits. False if it isn't this user's place."""
        place = self._find_one(userid, place_id)
        if place is None:
            return False
        return self.places.update_one({"_id": place["_id"], "UserId": userid}, {"$set": changes}).acknowledged

    def add_visit(self, userid, place_id, visit):
        place = self._find_one(userid, place_id)
        if place is None:
            return False
        return self._save_visits(place, place["Visits"] + [dict(visit, VisitId=str(ObjectId()))])

    def delete_visit(self, userid, place_id, visit_id):
        """Removes one visit. A place left with none goes back to the wish list."""
        place = self._find_one(userid, place_id)
        if place is None:
            return False
        visits = [v for v in place["Visits"] if v["VisitId"] != visit_id]
        if len(visits) == len(place["Visits"]):
            return False
        return self._save_visits(place, visits)

    def delete_place(self, userid, place_id):
        place = self._find_one(userid, place_id)
        if place is None:
            return False
        return self.places.delete_one({"_id": place["_id"], "UserId": userid}).deleted_count > 0

    def get_places(self, userid):
        """This user's places by name, ready to send to the page. Visits are newest first, undated last."""
        output = []
        for place in self.places.find({"UserId": userid}):
            visits = [{"VisitId": v["VisitId"], "Type": v["Type"],
                       "FromDate": v["FromDate"].strftime("%Y-%m-%d") if v["FromDate"] else "",
                       "ToDate": v["ToDate"].strftime("%Y-%m-%d") if v["ToDate"] else ""}
                      for v in sorted(place["Visits"], key=lambda v: v["FromDate"] or datetime.min, reverse=True)]
            output.append({"_id": str(place["_id"]), "Name": place["Name"], "Country": place["Country"],
                           "Latitude": place["Latitude"], "Longitude": place["Longitude"],
                           "Notes": place["Notes"], "Visits": visits})
        return sorted(output, key=lambda p: p["Name"].casefold())
