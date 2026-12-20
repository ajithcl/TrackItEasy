"""Settings that belong to this installation, not to one user, so they have no UserId and
aren't part of anyone's backup."""
from pymongo import MongoClient

TMDB_KEY = "TmdbApiKey"


class ServerConfig:
    def __init__(self):
        self.client = MongoClient()
        self.config = self.client.PersonalWebDb.ServerConfig

    def get(self, name):
        document = self.config.find_one({"Name": name})
        return document["Value"] if document else None

    def set(self, name, value):
        return self.config.update_one({"Name": name}, {"$set": {"Value": value}}, upsert=True).acknowledged

    def delete(self, name):
        return self.config.delete_one({"Name": name}).deleted_count == 1
