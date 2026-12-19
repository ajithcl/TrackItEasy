import pymongo
from bson import ObjectId
from pymongo import MongoClient
import datetime

from dateutil.relativedelta import relativedelta


class Reminder:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.reminders_collection = self.db.Reminders

    def saveReminder(self, userid, data):
        start_date = datetime.datetime.strptime(data["StartDate"], "%Y-%m-%d")
        start_date = start_date.date()
        reminder_date = self.getReminderDate(start_date=start_date,
                                             interval_type=data["IntervalType"],
                                             interval=int(data["Interval"]))
        str_date = datetime.datetime.strftime(start_date, "%Y-%m-%d")
        str_reminder_date = datetime.datetime.strftime(reminder_date, "%Y-%m-%d")
        data_collection = {
            "UserId": userid,
            "EventName": data["EventName"],
            "StartDate": datetime.datetime.strptime(str_date, "%Y-%m-%d"),
            "IntervalPeriod": data["Interval"],
            "IntervalType": data["IntervalType"],
            "ReminderDate": datetime.datetime.strptime(str_reminder_date, "%Y-%m-%d"),
            "Comments": data["Comments"],
            "ReminderId": self.next_reminder_id(userid)
        }
        try:
            self.reminders_collection.insert_one(data_collection)
            result = "success"
        except:
            result = "error"
            # traceback.print_exc()
        finally:
            return result

    def next_reminder_id(self, userid):
        """One more than this user's highest, so a new reminder never repeats an ID."""
        rows = self.reminders_collection.find({"UserId": userid})
        return max((row.get("ReminderId") or 0 for row in rows), default=0) + 1

    def getReminderDate(self, start_date, interval_type="Days", interval=1):
        """Start date plus the interval, using calendar months/years (31 Jan + 1 month = 28 Feb)."""
        if interval_type == 'Days':
            return start_date + datetime.timedelta(days=interval)
        if interval_type == 'Months':
            return start_date + relativedelta(months=interval)
        return start_date + relativedelta(years=interval)

    def get_n_reminders(self, userid, start_date, record_numbers):
        result = self.reminders_collection.find({"UserId": userid,
                                                 "ReminderDate": {"$gte": start_date}}) \
            .sort('ReminderDate', pymongo.ASCENDING) \
            .limit(record_numbers)
        return result

    def reset_reminder_ids(self):
        result_set = self.reminders_collection.find().sort('ReminderDate', pymongo.ASCENDING)
        count = 0
        for record in result_set:
            print(record)
            count = count + 1
            self.reminders_collection.update_one({"_id": record["_id"]},
                                                 {"$set": {"ReminderId": count}})

    def get_n_pending_reminders(self, userid, record_count=1):
        start_date = datetime.datetime.today()
        result_set = self.reminders_collection.find({"UserId": userid,
                                                     "ReminderDate": {'$lte': start_date}}) \
            .sort('ReminderDate', pymongo.ASCENDING) \
            .limit(record_count)
        return result_set

    def get_all_reminders(self, userid):
        result_set = self.reminders_collection.find({"UserId": userid}).sort('ReminderDate', pymongo.ASCENDING)
        return result_set

    def delete_reminder_by_id(self, record_id):
        result = self.reminders_collection.delete_one({"_id": ObjectId(record_id["_id"])})
        if result.deleted_count > 0:
            return "success"
        else:
            return "error"
