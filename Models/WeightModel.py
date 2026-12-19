"""Body weight: one reading per day in kg, and one goal per user.

Daily readings jump around, so progress is judged on the 7-day average (the mean of the
readings in the seven days ending on a given day).
"""
import datetime

import pymongo
from pymongo import MongoClient

MIN_KG, MAX_KG = 20, 300
AVERAGE_DAYS = 7
TREND_DAYS = 30
JUMP_DAYS = 14   # how old a reading can be and still be compared with a new one


def as_date_time(day):
    return datetime.datetime.combine(day, datetime.time())


def week_average(weights, end):
    """Mean of the readings in the seven days ending on end, or None if there are none.
    weights is {date: kg}."""
    found = [weights[day] for day in (end - datetime.timedelta(n) for n in range(AVERAGE_DAYS)) if day in weights]
    return round(sum(found) / len(found), 1) if found else None


def goal_progress(goal, weights, today):
    """Where the user stands against a goal. The direction (lose or gain) comes from the
    weight when the goal was set."""
    start, target = goal["StartWeight"], goal["TargetWeight"]
    sign = -1 if target < start else 1
    latest = max(weights) if weights else None
    current = week_average(weights, latest) if latest else start
    total = round(abs(target - start), 1)
    done = round((current - start) * sign, 1)
    left = max(round((target - current) * sign, 1), 0)
    target_date = goal["TargetDate"].date() if goal["TargetDate"] else None

    needed = None
    if target_date and left and target_date > today:
        needed = round(left / max((target_date - today).days / 7, 1), 2)
    # Change per week over the last four weeks, positive when moving towards the target.
    actual = None
    if latest:
        earlier = week_average(weights, latest - datetime.timedelta(28))
        if earlier is not None:
            actual = round((current - earlier) * sign / 4, 2)

    return {"target": target, "start": start,
            "start_date": goal["StartDate"].date().isoformat(),
            "target_date": target_date.isoformat() if target_date else "",
            "direction": "loss" if sign < 0 else "gain",
            "total": total, "done": done, "left": left, "reached": left == 0,
            "percent": max(min(round(done * 100 / total), 100), 0),
            "needed_per_week": needed, "actual_per_week": actual}


class Weight:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.weights = self.db.Weight
        self.goals = self.db.WeightGoals

    def get_weights(self, userid):
        """{date: kg} for every reading."""
        rows = self.weights.find({"UserId": userid}).sort("RecordDate", pymongo.ASCENDING)
        return {row["RecordDate"].date(): row["Weight"] for row in rows}

    def save_weight(self, userid, day, weight):
        """Records the day's reading, replacing one already there."""
        return self.weights.update_one({"UserId": userid, "RecordDate": as_date_time(day)},
                                       {"$set": {"Weight": weight}}, upsert=True).acknowledged

    def delete_weight(self, userid, day):
        return self.weights.delete_one({"UserId": userid, "RecordDate": as_date_time(day)}).deleted_count > 0

    def save_goal(self, userid, target, target_date=None, today=None):
        """Sets the goal. A new target starts again from the current 7-day average; changing
        only the date keeps the starting point. False if there's no reading to start from, or
        the target equals the current weight."""
        today = today or datetime.date.today()
        ends = as_date_time(target_date) if target_date else None
        old = self.goals.find_one({"UserId": userid})
        if old and old["TargetWeight"] == target:
            return self.goals.update_one({"UserId": userid}, {"$set": {"TargetDate": ends}}).acknowledged
        weights = self.get_weights(userid)
        if not weights:
            return False
        current = week_average(weights, max(weights))
        if current == target:
            return False
        goal = {"TargetWeight": target, "StartWeight": current, "StartDate": as_date_time(today),
                "TargetDate": ends}
        return self.goals.update_one({"UserId": userid}, {"$set": goal}, upsert=True).acknowledged

    def delete_goal(self, userid):
        return self.goals.delete_one({"UserId": userid}).deleted_count > 0

    def get_overview(self, userid, today=None):
        """Everything the Health page's Weight section shows. Entries are oldest first."""
        today = today or datetime.date.today()
        weights = self.get_weights(userid)
        entries = [{"date": day.isoformat(), "weight": kg, "average": week_average(weights, day)}
                   for day, kg in sorted(weights.items())]
        goal = self.goals.find_one({"UserId": userid})
        return {"entries": entries,
                "week": week_average(weights, today),
                "last_week": week_average(weights, today - datetime.timedelta(AVERAGE_DAYS)),
                "month_ago": week_average(weights, today - datetime.timedelta(30)),
                "goal": goal_progress(goal, weights, today) if goal else None}

    def get_summary(self, userid, today=None):
        """What the Summary page's weight card shows. "trend" is (days since the first day of the
        last 30, 7-day average) for each day with a reading; "previous" is the latest reading
        before today, if it's recent enough to check a new one against."""
        today = today or datetime.date.today()
        overview = self.get_overview(userid, today)
        first = today - datetime.timedelta(TREND_DAYS - 1)
        trend, previous = [], None
        for entry in overview["entries"]:   # oldest first
            day = datetime.date.fromisoformat(entry["date"])
            if first <= day <= today:
                trend.append(((day - first).days, entry["average"]))
            if day < today and (today - day).days <= JUMP_DAYS:
                previous = entry
        logged = [e["weight"] for e in overview["entries"] if e["date"] == today.isoformat()]

        week, goal = overview["week"], overview["goal"]

        def change(since):
            earlier = overview[since]
            return None if week is None or earlier is None else round(week - earlier, 1)

        week_change = change("last_week")
        towards = bool(goal and week_change and not goal["reached"]
                       and (week_change < 0) == (goal["direction"] == "loss"))
        return {"week": week, "week_change": week_change, "month_change": change("month_ago"),
                "towards_goal": towards, "goal": goal, "today": logged[0] if logged else None,
                "previous": previous, "trend": trend}
