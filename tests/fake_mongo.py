"""A small in-memory stand-in for the parts of pymongo the Models use."""
import copy
from unittest.mock import MagicMock

from bson import ObjectId

_OPERATORS = {
    "$gte": lambda value, bound: value is not None and value >= bound,
    "$lte": lambda value, bound: value is not None and value <= bound,
    "$lt": lambda value, bound: value is not None and value < bound,
}


def _matches(document, query, ignore_case=False):
    for field, expected in (query or {}).items():
        value = document.get(field)
        if isinstance(expected, dict):
            if not all(_OPERATORS[op](value, bound) for op, bound in expected.items()):
                return False
        elif ignore_case and isinstance(value, str) and isinstance(expected, str):
            if value.casefold() != expected.casefold():
                return False
        elif value != expected:
            return False
    return True


class Cursor(list):
    def sort(self, field, direction=1):
        return Cursor(sorted(self, key=lambda d: d[field], reverse=direction < 0))

    def limit(self, count):
        return Cursor(self[:count])

    def close(self):
        pass


class Collection:
    def __init__(self):
        self.documents = []
        # aggregate() isn't emulated: a test sets the rows it should return.
        self.aggregate_rows = []

    def insert_one(self, document):
        document.setdefault("_id", ObjectId())
        self.documents.append(copy.deepcopy(document))
        return MagicMock(acknowledged=True, inserted_id=document["_id"])

    def find(self, query=None, projection=None):
        return Cursor(copy.deepcopy(d) for d in self.documents if _matches(d, query))

    def find_one(self, query=None, collation=None):
        ignore_case = bool(collation)
        return next((copy.deepcopy(d) for d in self.documents if _matches(d, query, ignore_case)), None)

    def update_one(self, query, update, upsert=False):
        target = next((d for d in self.documents if _matches(d, query)), None)
        if target is None:
            if not upsert:
                return MagicMock(acknowledged=True, matched_count=0)
            target = dict(query, _id=ObjectId())
            self.documents.append(target)
        target.update(copy.deepcopy(update.get("$set", {})))
        for field in update.get("$unset", {}):
            target.pop(field, None)
        return MagicMock(acknowledged=True, matched_count=1)

    def delete_many(self, query):
        kept = [d for d in self.documents if not _matches(d, query)]
        removed = len(self.documents) - len(kept)
        self.documents[:] = kept
        return MagicMock(deleted_count=removed)

    def delete_one(self, query):
        for index, document in enumerate(self.documents):
            if _matches(document, query):
                del self.documents[index]
                return MagicMock(deleted_count=1)
        return MagicMock(deleted_count=0)

    def count_documents(self, query):
        return len(self.find(query))

    def distinct(self, field):
        return list({d[field] for d in self.documents if field in d})

    def aggregate(self, pipeline):
        return Cursor(copy.deepcopy(self.aggregate_rows))


class Database:
    def __init__(self):
        self._collections = {}

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return self[name]

    def __getitem__(self, name):
        return self._collections.setdefault(name, Collection())


class Client:
    def __init__(self, database):
        self.PersonalWebDb = database
