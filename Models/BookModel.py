import datetime
from bson import ObjectId
from pymongo import MongoClient
from Models import Common


class Book:
    def __init__(self):
        self.client = MongoClient()
        self.personalwebdb = self.client.PersonalWebDb
        self.books = self.personalwebdb.Books

    def createBook1(self, bookdata):
        try:
            self.books.insert_one(bookdata)
            return "success"
        except:
            return "error"

    def getBooks(self, userid):
        return self.books.find({"UserId": userid})

    def getBookOne(self, rowid):
        return self.books.find_one(rowid)

    def deleteBook(self, inputrowid):
        result = self.books.delete_one({"_id": ObjectId(inputrowid["_id"])})
        if result.deleted_count > 0:
            return "success"
        else:
            return "error"

    def updateOneBook(self, identifier, data):
        result = self.books.update_one(identifier,
                                       data)
        if result:
            return "success"
        else:
            return "error"

    def getReadInProgressBookList(self, userid):
        result = self.books.find({"UserId": userid,
                                  "EndDate": datetime.datetime.strptime("9999-12-31", "%Y-%m-%d")})
        book_list = []
        for rec in result:
            item = {"Name": rec["BookName"]}
            book_list.append(item)
        if book_list.__len__() == 0:
            return None
        else:
            return book_list

    def get_books_per_year(self, userid):
        """Books finished per year, as chart data."""
        rows = self.books.aggregate([{"$match": {"UserId": userid}},
                                     {"$group": {"_id": {"$year": "$EndDate"}, "Count": {"$sum": 1}}}])
        # 9999 marks a book that's still being read.
        return Common.year_series({r["_id"]: r["Count"] for r in rows if r["_id"] not in (None, 9999)})

    def get_books_per_month(self, userid):
        """Books finished per month this year, as chart data."""
        start_date = datetime.datetime(datetime.date.today().year, 1, 1)
        end_date = datetime.datetime.combine(Common.getCurrentMonthStartEndDates()["MonthEndDate"], datetime.time())
        rows = self.books.aggregate([{"$match": {"UserId": userid, "EndDate": {"$gte": start_date, "$lte": end_date}}},
                                     {"$group": {"_id": {"$month": "$EndDate"}, "Count": {"$sum": 1}}}])
        return Common.month_series({r["_id"]: r["Count"] for r in rows})

    def getCompletedBooksCount(self, userid):
        result = self.books.count_documents({"UserId": userid,
                                             "EndDate": {"$lt": datetime.datetime.strptime("9999-12-31", "%Y-%m-%d")}})
        # return result.count_documents()
        return result
