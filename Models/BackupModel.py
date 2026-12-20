"""Backup and restore of one user's data, as a ZIP file.

The ZIP holds manifest.json, data/<Collection>.json (MongoDB Extended JSON, which keeps
dates and ids) and the medical attachments as ordinary files under files/. The account and
its password are never in it.

A restore replaces the logged-in user's data. The whole file is read and checked first;
then the new documents are written, and only when that has worked are the old ones removed.
"""
import datetime
import io
import json
import zipfile

from bson import Binary, ObjectId, json_util
from pymongo import MongoClient

from Models import MedicalModel

APP = "TrackItEasy"
VERSION = 1
# Every collection that holds a user's data. A new one must be added here.
COLLECTIONS = ["Books", "Budgets", "Expense", "Feelings", "Health", "Income", "Journal", "Learnings",
               "MedicalFiles", "MedicalRecords", "MovieHidden", "Movies", "Places", "Reminders", "Savings", "Settings",
               "Sickness", "Weight", "WeightGoals"]
DATE, TEXT, NUMBER, ANY = datetime.datetime, str, (int, float), object
BLANK_DATE = (datetime.datetime, type(None))
# What the pages read from each record without a fallback. A restore is refused if one is
# missing or of the wrong kind, since its page would then fail.
REQUIRED = {
    "Books": {"BookName": TEXT, "StartDate": DATE, "EndDate": DATE, "Author": ANY, "RelatedTo": ANY, "Comments": ANY},
    "Budgets": {"EffectiveFrom": DATE, "Category": TEXT},
    "Expense": {"ExpenseDate": (datetime.datetime, str), "Amount": NUMBER, "Category": TEXT},  # old dates are text
    "Feelings": {"FeltDate": DATE, "Feelings": TEXT},
    "Health": {"RecordDate": DATE},
    "Income": {"IncomeDate": DATE, "Source": TEXT, "Amount": NUMBER},
    "MedicalFiles": {"RecordId": TEXT, "Name": TEXT, "Label": TEXT},
    "MedicalRecords": {"RecordDate": DATE, "Type": TEXT, "Title": TEXT, "Doctor": ANY, "Hospital": ANY,
                       "SicknessId": ANY, "Notes": ANY, "BillAmount": ANY, "NextVisitDate": BLANK_DATE,
                       "InExpenses": ANY, "ReminderSet": ANY},
    "MovieHidden": {"TmdbId": ANY, "MovieName": TEXT},
    "Movies": {"MovieName": TEXT, "WatchDate": DATE},
    "Places": {"Name": TEXT, "Country": ANY, "Latitude": ANY, "Longitude": ANY, "Notes": ANY, "Visits": list},
    "Reminders": {"EventName": TEXT, "StartDate": DATE, "ReminderDate": DATE, "IntervalPeriod": ANY,
                  "IntervalType": ANY, "Comments": ANY, "ReminderId": ANY},
    "Savings": {"SavingDate": DATE, "Type": TEXT, "Amount": NUMBER},
    "Sickness": {"Illness": TEXT, "StartDate": DATE, "EndDate": BLANK_DATE, "Severity": ANY,
                 "AbleToWalk": ANY, "Hospitalised": ANY, "Notes": ANY},
    "Weight": {"RecordDate": DATE, "Weight": NUMBER},
    "WeightGoals": {"StartDate": DATE, "StartWeight": NUMBER, "TargetDate": BLANK_DATE, "TargetWeight": NUMBER},
}
VISIT = {"VisitId": TEXT, "Type": TEXT, "FromDate": BLANK_DATE, "ToDate": BLANK_DATE}
MAX_UNPACKED_BYTES = 1024 * 1024 * 1024   # guards against a ZIP that expands without end
REMIND_AFTER_DAYS = 30


class BadBackup(ValueError):
    """A file that can't be restored. The message is shown to the user."""


def _has(row, fields):
    return isinstance(row, dict) and all(name in row and isinstance(row[name], kind)
                                         for name, kind in fields.items())


def _complete(name, row):
    if name == "Settings":
        return "Module" not in row or _has(row, {"Attribute": TEXT, "Content": ANY})
    if not _has(row, REQUIRED.get(name, {})):
        return False
    return name != "Places" or all(_has(visit, VISIT) for visit in row["Visits"])


class Backup:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb

    def _query(self, name, userid):
        query = {"UserId": userid}
        if name == "Settings":   # when the last backup was made belongs to this computer
            return [d for d in self.db[name].find(query) if d.get("Module") != "Backup"]
        return list(self.db[name].find(query))

    def create(self, userid, now=None):
        """The user's backup as ZIP bytes."""
        now = now or datetime.datetime.now()
        output, counts = io.BytesIO(), {}
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in COLLECTIONS:
                rows = self._query(name, userid)
                if name == "MedicalFiles":
                    for row in rows:
                        row["BackupPath"] = "files/%s-%s" % (row["_id"], row["Name"])
                        archive.writestr(row["BackupPath"], bytes(row.pop("Data")))
                counts[name] = len(rows)
                archive.writestr("data/%s.json" % name,
                                 json_util.dumps(rows, json_options=json_util.CANONICAL_JSON_OPTIONS))
            archive.writestr("manifest.json", json.dumps(
                {"app": APP, "version": VERSION, "user": userid,
                 "created": now.strftime("%Y-%m-%d %H:%M"), "counts": counts}))
        return output.getvalue()

    @staticmethod
    def read(source):
        """(manifest, {collection: [documents]}) from a backup file object. Raises BadBackup
        unless the whole of it is readable."""
        damaged = BadBackup("That isn't a TrackItEasy backup, or it's damaged.")
        try:
            with zipfile.ZipFile(source) as archive:
                if sum(item.file_size for item in archive.infolist()) > MAX_UNPACKED_BYTES:
                    raise BadBackup("That backup is too large to restore.")
                manifest = json.loads(archive.read("manifest.json"))
                if manifest["app"] != APP:
                    raise damaged
                if manifest["version"] > VERSION:
                    raise BadBackup("That backup was made by a newer version of the app.")
                data = {}
                for name in COLLECTIONS:
                    # An older backup may not have a collection added since.
                    if "data/%s.json" % name not in archive.namelist():
                        continue
                    rows = json_util.loads(archive.read("data/%s.json" % name).decode("utf-8"),
                                           json_options=json_util.CANONICAL_JSON_OPTIONS)
                    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                        raise damaged
                    if not all(_complete(name, row) for row in rows):
                        raise BadBackup("That backup has an incomplete record in %s, so it can't be restored." % name)
                    data[name] = rows
                for row in data.get("MedicalFiles", []):
                    # Checked again like an upload, so the file's type comes from its contents.
                    name, content_type, content = MedicalModel.prepare_file(
                        row["Name"], archive.read(row.pop("BackupPath")))
                    row.update(Name=name, ContentType=content_type, Size=len(content), Data=Binary(content))
        except BadBackup:
            raise
        except Exception as error:   # a damaged ZIP or JSON can fail in many ways
            raise damaged from error
        return {"user": str(manifest.get("user", "")), "created": str(manifest.get("created", "")),
                "counts": {name: len(rows) for name, rows in data.items()}}, data

    def restore(self, userid, data):
        """Replaces the user's data with what read() returned. If writing fails, what was
        there before is left as it was."""
        # New ids, so restoring into another account on the same computer can't collide.
        ids = {str(row["_id"]): ObjectId() for rows in data.values() for row in rows if "_id" in row}
        old = {name: [row["_id"] for row in self._query(name, userid)] for name in COLLECTIONS}
        written = []
        try:
            for name, rows in data.items():
                for row in rows:
                    if name == "Settings" and row.get("Module") == "Backup":
                        continue
                    document = dict(row, _id=ids.get(str(row.get("_id"))) or ObjectId(), UserId=userid)
                    # Links between records follow the new ids.
                    for field in ("RecordId", "SicknessId"):
                        if document.get(field) in ids:
                            document[field] = str(ids[document[field]])
                    self.db[name].insert_one(document)
                    written.append((name, document["_id"]))
        except Exception:
            for name, document_id in written:
                self.db[name].delete_one({"_id": document_id, "UserId": userid})
            raise
        for name, document_ids in old.items():
            for document_id in document_ids:
                self.db[name].delete_one({"_id": document_id, "UserId": userid})

    def record_backup(self, userid, today=None):
        today = today or datetime.date.today()
        self.db.Settings.update_one({"UserId": userid, "Module": "Backup", "Attribute": "LastBackup"},
                                    {"$set": {"Content": today.isoformat()}}, upsert=True)

    def last_backup(self, userid):
        """The date of the last download, or None."""
        row = self.db.Settings.find_one({"UserId": userid, "Module": "Backup", "Attribute": "LastBackup"})
        return datetime.date.fromisoformat(row["Content"]) if row else None

    def reminder_due(self, userid, today=None):
        """True when there's data and no backup from the last 30 days."""
        today = today or datetime.date.today()
        last = self.last_backup(userid)
        if last and (today - last).days <= REMIND_AFTER_DAYS:
            return False
        return any(self.db[name].find_one({"UserId": userid}) for name in COLLECTIONS if name != "Settings")
