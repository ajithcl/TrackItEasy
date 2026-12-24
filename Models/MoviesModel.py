import pymongo
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient
import datetime
from collections import Counter

from Models import Common

RATINGS = ("up", "down")
WATCHED_IN = ("theater", "home")
RECENT_DAYS, RECENT_MINIMUM = 365, 5


def rank_types(watched, now):
    """[(type, count)], most watched first, for the last year's movies (all of them if there are
    fewer than five). Equal counts put the most recently watched type first; blank types are left out."""
    watched = sorted(watched, key=lambda m: m["WatchDate"], reverse=True)
    recent = [m for m in watched if m["WatchDate"] >= now - datetime.timedelta(days=RECENT_DAYS)]
    pool = recent if len(recent) >= RECENT_MINIMUM else watched
    return Counter(m["MovieType"] for m in pool if m.get("MovieType")).most_common()


class Movies:
    def __init__(self):
        self.client = MongoClient()
        self.personalwebdb = self.client.PersonalWebDb
        self.movies = self.personalwebdb.Movies

    def insert_one_movie(self, movie_data):
        try:
            self.movies.insert_one(movie_data)
            return "success"
        except:
            return "error"

    def get_movies(self, userid):
        return self.movies.find({'UserId': userid}).sort("WatchDate", pymongo.DESCENDING)

    def set_rating(self, userid, movie_id, rating):
        """Rates one of the user's watched movies; an empty rating clears it. False if the
        rating isn't valid or there's no such watched movie."""
        if (rating and rating not in RATINGS) or not movie_id:
            return False
        try:
            object_id = ObjectId(movie_id)
        except (InvalidId, TypeError):
            return False
        change = {"$set": {"Rating": rating}} if rating else {"$unset": {"Rating": ""}}
        result = self.movies.update_one({"_id": object_id, "UserId": userid, "Watched": True}, change)
        return result.matched_count == 1

    def update_movie(self, userid, movie_id, fields):
        """Replaces the editable fields of one of the user's movies; without a Rating or WatchedIn
        the old one is removed. Other fields are kept. False if there's no such movie."""
        query = self._own(userid, movie_id)
        if query is None:
            return False
        change = {"$set": fields}
        cleared = {name: "" for name in ("Rating", "WatchedIn") if name not in fields}
        if cleared:
            change["$unset"] = cleared
        return self.movies.update_one(query, change).matched_count == 1

    def delete_movie(self, userid, movie_id):
        """Deletes one of the user's movies. False if there's no such movie."""
        query = self._own(userid, movie_id)
        return query is not None and self.movies.delete_one(query).deleted_count == 1

    def _own(self, userid, movie_id):
        """The query for one of the user's movies, or None if the ID isn't one."""
        if not movie_id:
            return None
        try:
            return {"_id": ObjectId(movie_id), "UserId": userid}
        except (InvalidId, TypeError):
            return None

    def get_movies_to_watch(self, userid):
        return self.movies.find({'UserId': userid, 'Watched': False}).sort("WatchDate", pymongo.DESCENDING)

    def get_movies_count_current_year(self, userid):
        current_year = datetime.datetime.now().year
        start_date = datetime.datetime(current_year, 1, 1)
        today = datetime.datetime.now().today().date()
        today = datetime.datetime.strftime(today, "%Y-%m-%d")
        today = datetime.datetime.strptime(today, "%Y-%m-%d")
        movies_count = self.get_movies_count(userid,
                                             start_date,
                                             today)
        return movies_count

    def get_movies_current_month(self, userid):
        current_month_dates = Common.getCurrentMonthStartEndDates()
        start_date = current_month_dates["MonthStartDate"]
        end_date = current_month_dates["MonthEndDate"]
        start_date = datetime.datetime.combine(start_date, datetime.time())
        end_date = datetime.datetime.combine(end_date, datetime.time())

        movies_count = self.get_movies_count(userid,
                                             start_date,
                                             end_date)
        return movies_count

    def get_movies_count(self, userid, start_date, end_date):
        movies_count = self.movies.count_documents({"UserId": userid,
                                                    "Watched": True,
                                                    "WatchDate": {"$gte": start_date,
                                                                  "$lte": end_date}})
        return movies_count

    def get_movies_count_for_user(self, userid):
        movies_count = self.movies.count_documents({"UserId": userid,
                                                    "Watched": True})
        return movies_count

    def get_count_by_type(self, userid):
        """Watched movies of each type, as chart data."""
        rows = self.movies.aggregate([{"$match": {"UserId": userid, "Watched": True}},
                                      {"$group": {"_id": "$MovieType", "Count": {"$sum": 1}}}])
        return Common.ranked_series({r["_id"]: r["Count"] for r in rows})

    def get_favourite_type(self, userid, now=None):
        """The most watched type for the Summary page, or None if no watched movie has a type.
        Two types with the same count are both named ("Drama and Comedy"); of three or more,
        only the most recently watched."""
        watched = [m for m in self.movies.find({"UserId": userid, "Watched": True})
                   if isinstance(m.get("WatchDate"), datetime.datetime)]
        ranked = rank_types(watched, now or datetime.datetime.now())
        types = [name for name, count in ranked if count == ranked[0][1]]
        return (" and ".join(types) if len(types) == 2 else types[0]) if types else None

    def get_count_per_month(self, userid):
        """Movies watched per month this year, as chart data."""
        current_year = datetime.date.today().year
        rows = self.movies.aggregate(
            [{"$match": {"UserId": userid, "Watched": True,
                         "WatchDate": {"$gte": datetime.datetime(current_year, 1, 1),
                                       "$lt": datetime.datetime(current_year + 1, 1, 1)}}},
             {"$group": {"_id": {"month": {"$month": "$WatchDate"}}, "MovieCount": {"$sum": 1}}}])
        return Common.month_series({r["_id"]["month"]: r["MovieCount"] for r in rows})

    def get_count_per_year(self, userid):
        """Movies watched per year, as chart data."""
        rows = self.movies.aggregate([{"$match": {"UserId": userid, "Watched": True}},
                                      {"$group": {"_id": {"$year": "$WatchDate"}, "MovieCount": {"$sum": 1}}}])
        return Common.year_series({r["_id"]: r["MovieCount"] for r in rows if r["_id"] is not None})

    def get_count_by_language(self, userid):
        """Movies watched in each language, as chart data."""
        rows = self.movies.aggregate([{"$match": {"UserId": userid, "Watched": True}},
                                      {"$group": {"_id": {"Language": "$Language"}, "Count": {"$sum": 1}}}])
        return Common.ranked_series({r["_id"].get("Language"): r["Count"] for r in rows})

    def get_start_end_dates(self, userid):
        pass


