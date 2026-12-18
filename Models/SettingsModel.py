"""
This model deals with accessing data from Settings table.
Settings tables stores the configuration parameters for each individual web module
"""
from pymongo import MongoClient


class SingletonClass:
    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(SingletonClass, cls).__new__(cls)
        return cls.instance


class Settings(SingletonClass):
    def __init__(self):
        self.client = MongoClient()
        self.personalWebDb = self.client.PersonalWebDb
        self.settings = self.personalWebDb.Settings

    def get_settings(self, userid, module, attribute):
        settings_cursor = self.settings.find({"UserId": userid,
                                              "Module": module,
                                              "Attribute": attribute})
        return settings_cursor

    def add_setting(self, userid, module, attribute, content):
        """Adds one value to a list. Returns "success", "exists" (same value
        already there, ignoring case) or "error"."""
        existing = self.settings.find_one({"UserId": userid,
                                           "Module": module,
                                           "Attribute": attribute,
                                           "Content": content},
                                          collation={"locale": "en", "strength": 2})
        if existing is not None:
            return "exists"
        result = self.settings.insert_one({"UserId": userid,
                                           "Module": module,
                                           "Attribute": attribute,
                                           "Content": content})
        return "success" if result.acknowledged else "error"

    def delete_setting(self, userid, module, attribute, content):
        """Removes one value from a list. Returns True if something was removed."""
        result = self.settings.delete_one({"UserId": userid,
                                           "Module": module,
                                           "Attribute": attribute,
                                           "Content": content})
        return result.deleted_count > 0
