"""Medical records (visits, tests, vaccinations) and the papers attached to them.

Each attachment is kept in the database, in its own collection, so it's backed up with
everything else and no file paths depend on the operating system. Every method takes the
user's ID and only ever touches that user's documents.
"""
import datetime
import io

import pymongo
from bson import Binary, ObjectId
from bson.errors import InvalidId
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
from pymongo import MongoClient

from Models import SettingsModel

register_heif_opener()

DEFAULT_TYPES = ["Consultation", "Lab test", "Vaccination", "Dental", "Eye", "Hospital stay", "Other"]
LABELS = ["Prescription", "Bill", "Report", "Other"]
MAX_FILE_BYTES = 10 * 1024 * 1024   # a MongoDB document holds at most 16 MB
HEIF_BRANDS = (b"heic", b"heix", b"heim", b"heis", b"hevc", b"mif1", b"msf1")


class FileRejected(ValueError):
    """An attachment that can't be stored. The message is shown to the user."""


def add_default_types(userid):
    """Gives a user the starting list of record types, once."""
    settings = SettingsModel.Settings()
    if list(settings.get_settings(userid, "Medical", "DefaultsAdded")):
        return
    for content in DEFAULT_TYPES:
        settings.add_setting(userid, "Medical", "Type", content)
    settings.add_setting(userid, "Medical", "DefaultsAdded", "yes")


def _heic_to_jpeg(data):
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        output = io.BytesIO()
        image.convert("RGB").save(output, "JPEG", quality=90)
    except Exception as error:   # Pillow raises many kinds for a damaged file
        raise FileRejected("That photo couldn't be read.") from error
    return output.getvalue()


def prepare_file(name, data):
    """(name, content type, bytes) ready to store. The type comes from the file's contents,
    not its name. HEIC photos become JPEG, which every browser can show."""
    too_big = FileRejected("Each file can be up to 10 MB.")
    if len(data) > MAX_FILE_BYTES:
        raise too_big
    # Only the last part of the name, whichever way the slashes go.
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(c for c in name if c.isprintable() and c != '"').strip()[-120:] or "file"
    if data.startswith(b"%PDF-"):
        return name, "application/pdf", data
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return name, "image/png", data
    if data.startswith(b"\xff\xd8\xff"):
        return name, "image/jpeg", data
    if data[4:8] == b"ftyp" and data[8:12] in HEIF_BRANDS:
        data = _heic_to_jpeg(data)
        if len(data) > MAX_FILE_BYTES:
            raise too_big
        return name.rsplit(".", 1)[0] + ".jpg", "image/jpeg", data
    raise FileRejected("Attach a PDF, JPG, PNG or HEIC file.")


def _object_id(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


class Medical:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.records = self.db.MedicalRecords
        self.files = self.db.MedicalFiles

    def get_record(self, userid, record_id):
        object_id = _object_id(record_id)
        return self.records.find_one({"_id": object_id, "UserId": userid}) if object_id else None

    def create_record(self, data):
        return str(self.records.insert_one(data).inserted_id)

    def update_record(self, userid, record_id, changes):
        """False if it isn't this user's record."""
        object_id = _object_id(record_id)
        if object_id is None:
            return False
        return self.records.update_one({"_id": object_id, "UserId": userid}, {"$set": changes}).matched_count > 0

    def delete_record(self, userid, record_id):
        """Removes the record and its attachments. Expenses and reminders made from it stay."""
        record = self.get_record(userid, record_id)
        if record is None:
            return False
        self.files.delete_many({"UserId": userid, "RecordId": record_id})
        return self.records.delete_one({"_id": record["_id"], "UserId": userid}).deleted_count > 0

    def add_file(self, userid, record_id, name, label, data):
        """Stores an attachment on one of this user's records. Raises FileRejected if the
        file isn't acceptable; False if the record isn't theirs."""
        if self.get_record(userid, record_id) is None:
            return False
        name, content_type, data = prepare_file(name, data)
        return self.files.insert_one({"UserId": userid, "RecordId": record_id, "Name": name, "Label": label,
                                      "ContentType": content_type, "Size": len(data),
                                      "Data": Binary(data)}).acknowledged

    def get_file(self, userid, file_id):
        object_id = _object_id(file_id)
        return self.files.find_one({"_id": object_id, "UserId": userid}) if object_id else None

    def delete_file(self, userid, file_id):
        object_id = _object_id(file_id)
        if object_id is None:
            return False
        return self.files.delete_one({"_id": object_id, "UserId": userid}).deleted_count > 0

    def get_overview(self, userid, today=None):
        """Everything the Medical records page shows: the records, newest first, with their
        attachments' details (not contents), and the totals."""
        today = today or datetime.date.today()
        attached = {}
        for row in self.files.find({"UserId": userid}, {"Data": 0}):
            attached.setdefault(row["RecordId"], []).append(
                {"_id": str(row["_id"]), "Name": row["Name"], "Label": row["Label"],
                 "ContentType": row["ContentType"], "Size": row["Size"]})

        records, spend, visits, upcoming = [], {}, 0, None
        for row in self.records.find({"UserId": userid}).sort("RecordDate", pymongo.DESCENDING):
            day, next_visit = row["RecordDate"].date(), row["NextVisitDate"]
            visits += day.year == today.year
            if row["BillAmount"]:
                spend[day.year] = round(spend.get(day.year, 0) + row["BillAmount"], 2)
            if next_visit and next_visit.date() >= today:
                if upcoming is None or next_visit.date().isoformat() < upcoming["date"]:
                    upcoming = {"date": next_visit.date().isoformat(), "title": row["Title"]}
            record_id = str(row["_id"])
            records.append({"_id": record_id, "RecordDate": day.isoformat(), "Type": row["Type"],
                            "Title": row["Title"], "Doctor": row["Doctor"], "Hospital": row["Hospital"],
                            "SicknessId": row["SicknessId"], "Notes": row["Notes"],
                            "BillAmount": row["BillAmount"],
                            "NextVisitDate": next_visit.date().isoformat() if next_visit else "",
                            "InExpenses": row["InExpenses"], "ReminderSet": row["ReminderSet"],
                            "Files": attached.get(record_id, [])})
        years = sorted(spend, reverse=True)
        return {"records": records,
                "visits_this_year": visits,
                "spend_this_year": spend.get(today.year, 0),
                "spend_by_year": [{"year": year, "amount": spend[year]} for year in years],
                "next_visit": upcoming,
                "labels": LABELS}
