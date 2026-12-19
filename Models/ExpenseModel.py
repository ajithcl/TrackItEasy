import pymongo
import datetime
from pymongo import MongoClient
from Models import Common
class Expense:
    def __init__(self):
        self.client = MongoClient()
        self.db = self.client.PersonalWebDb
        self.expensedata = self.db.Expense

    def createExpense(self, data):
        result = self.expensedata.insert_one(data)
        return result

    def getCurrentMonthAmount(self, userid=None):
        monthDates = Common.getCurrentMonthStartEndDates()
        strStartDate = str(monthDates["MonthStartDate"])
        strEndDate = str(monthDates["MonthEndDate"])
        results = self.expensedata.find({"UserId": userid,
                                         "ExpenseDate":
                                             {"$gte": datetime.datetime.strptime(strStartDate, "%Y-%m-%d"),
                                              "$lte": datetime.datetime.strptime(strEndDate, "%Y-%m-%d")}})
        totalAmount = 0.0
        if results:
            for row in results:
                totalAmount += Common.amount_of(row) or 0

        return totalAmount

    def get_nth_month_amount(self, userid, year_n, month_n):
        month_dates = Common.get_months_start_end_dates(month_n=month_n, year_n=year_n)
        results = self.expensedata.find({"UserId": userid,
                                         "ExpenseDate":
                                             {
                                                 "$gte": month_dates["StartDate"],
                                                 "$lte": month_dates["EndDate"]
                                             }})
        total_amount = 0
        if results:
            for row in results:
                total_amount += Common.amount_of(row) or 0

        return total_amount

    def getCurrentMonthExpenseDetails(self, userid=None):
        monthDates = Common.getCurrentMonthStartEndDates()
        strStartDate = str(monthDates["MonthStartDate"])
        strEndDate = str(monthDates["MonthEndDate"])
        results = self.expensedata.find({"UserId": userid,
                                         "ExpenseDate":
                                             {
                                                 "$gte": datetime.datetime.strptime(strStartDate, "%Y-%m-%d"),
                                                 "$lte": datetime.datetime.strptime(strEndDate, "%Y-%m-%d")
                                             }

                                         }).sort('ExpenseDate', pymongo.DESCENDING)
        if results:
            return results
        else:
            return "error"

    def getMonthlyExpenseCategorySplit(self, userid=None):
        monthDates = Common.getCurrentMonthStartEndDates()
        strStartDate = str(monthDates["MonthStartDate"])
        strEndDate = str(monthDates["MonthEndDate"])
        category_list = self.expensedata.distinct("Category")
        output_dict = {}
        for category in category_list:
            result_set = self.expensedata.find({"UserId": userid,
                                                "ExpenseDate":
                                                    {
                                                        "$gte": datetime.datetime.strptime(strStartDate, "%Y-%m-%d"),
                                                        "$lte": datetime.datetime.strptime(strEndDate, "%Y-%m-%d")
                                                    },
                                                "Category": category
                                                })
            total_amount = 0
            for record in result_set:
                total_amount += record["Amount"]
            if total_amount > 0:
                output_dict[category] = total_amount

        return output_dict

    def deleteExpense(self, data):
        pass

    def updateExpense(self, data):
        pass

    def getTodaysExpense(self, userid):
        currentdate = datetime.datetime.now()
        currentdate = datetime.datetime.strftime(currentdate, "%Y-%m-%d")
        currentdate = datetime.datetime.strptime(currentdate, "%Y-%m-%d")
        result = self.expensedata.find({"UserId": userid,
                                        "ExpenseDate": currentdate})
        total_amount = 0
        for record in result:
            total_amount += record["Amount"]
        return total_amount

    def getAverageMonthlyExpense(self, userid):
        current_year = datetime.date.today().year
        current_month = datetime.date.today().month
        start_date = str(current_year) + "-01-01"
        start_date = datetime.datetime.strptime(start_date, "%Y-%m-%d")
        end_date = str(current_year) + "-" + str(current_month) + "-1"
        end_date = datetime.datetime.strptime(end_date, "%Y-%m-%d")
        result = self.expensedata.aggregate([{"$match": {"UserId": userid,
                                                         "ExpenseDate": {"$gte": start_date,
                                                                         "$lt": end_date}}},
                                             {"$group": {
                                                 "_id": {"month": {"$month": "$ExpenseDate"}},
                                                 "MonthlyTotal": {"$sum": "$Amount"}
                                             }}
                                             ])
        amount_list = []
        for record in result:
            amount_list.append(record["MonthlyTotal"])

        average_amount = 0
        if len(amount_list) > 0:
            average_amount = sum(amount_list) / len(amount_list)
        return average_amount

    def get_current_year_totals(self, userid):
        """Total spent in each month from 1 January, as chart data."""
        start_date = datetime.datetime(datetime.date.today().year, 1, 1)
        rows = self.expensedata.aggregate([{"$match": {"UserId": userid, "ExpenseDate": {"$gte": start_date}}},
                                           {"$group": {"_id": {"month": {"$month": "$ExpenseDate"}},
                                                       "MonthlyTotal": {"$sum": "$Amount"}}}])
        return Common.month_series({r["_id"]["month"]: r["MonthlyTotal"] for r in rows})

    def get_all_expense_trend(self, userid):
        """Monthly totals for every year, as chart data: {"labels": months, "series":
        [{"year": 2025, "values": [12 totals, None where nothing was recorded]}]}, oldest year first."""
        rows = self.expensedata.aggregate([{"$match": {"UserId": userid, "ExpenseDate": {"$type": "date"}}},
                                           {"$group": {"_id": {"year": {"$year": "$ExpenseDate"},
                                                               "month": {"$month": "$ExpenseDate"}},
                                                       "MonthlyTotal": {"$sum": "$Amount"}}}])
        years = {}
        for row in rows:
            months = years.setdefault(row["_id"]["year"], [None] * 12)
            months[row["_id"]["month"] - 1] = row["MonthlyTotal"]
        return {"labels": Common.MONTH_NAMES,
                "series": [{"year": year, "values": years[year]} for year in sorted(years)]}

    def get_month_totals(self, userid):
        """{year: [twelve monthly totals]} for every year with an expense."""
        return Common.month_totals_by_year(self.expensedata.find({"UserId": userid}), "ExpenseDate")

    def get_category_totals(self, userid, start, end):
        """{category: total} for this user's expenses on or after start and before end."""
        rows = self.expensedata.find({"UserId": userid, "ExpenseDate": {"$gte": start, "$lt": end}})
        return Common.totals_by_field(rows, "Category")
