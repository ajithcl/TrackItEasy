############################
# Author : Ajith kumar CL  #
# Date   : 07 Nov 2019     #
############################

import datetime
import humanize
import json
import web
from bson import ObjectId
from io import BytesIO

import pandas as pd

from Models import UserAccountModel, BookModel, FeelingsModel, LearningsModel, ExpenseModel, ReminderModel, JournalModel
from Models import HealthModel, Common, MoviesModel, SettingsModel
from datetime import date

web.config.debug = False

urls = (
    '/', 'Home',
    '/summary', 'Summary',
    '/login', 'Login',
    '/logout', 'Logout',
    '/checklogin', 'CheckLogin',
    '/register', 'Register',
    '/postregistration', 'PostRegistration',
    '/books', 'Books',
    '/learnings', 'Learnings',
    '/savelearning', 'SaveLearning',
    '/reminders', 'Reminders',
    '/getallreminders', 'GetAllReminders',
    '/savereminder', 'SaveReminder',
    '/delete_reminder_one', 'DeleteReminderOne',
    '/getbookone', 'GetBookOne',
    '/savebook', 'SaveBook',
    '/deletebook', 'DeleteBook',
    '/health', 'Health',
    '/updateExerciseStatus', 'UpdateExerciseStatus',
    '/journal', 'Journal',
    '/createjournal', 'createJournal',
    '/updatejournal', 'updateJournal',
    '/getjournalone', 'GetJournalOne',
    '/delete_journal_one', 'DeleteJournalOne',
    '/feelings', 'Feelings',
    '/savefeeling', 'SaveFeeling',
    '/expenses', 'Expenses',
    '/save_expense', 'Save_Expense',
    '/upload_expenses', 'UploadExpenses',
    '/getcurrentmonthexpensedetails', 'GetCurrentMonthExpenseDetails',
    '/getAllExpenseTrend', 'AllExpenseTrend',
    '/movies', 'Movies',
    '/save_movie', 'SaveMovie',
    '/viewallmovies', 'ViewAllMovies',
    '/viewmoviestowatch', 'ViewMoviesToWatch'
)

app = web.application(urls, globals())
session = web.session.Session(app, web.session.DiskStore("sessions"), initializer={'user': None})
session_data = session._initializer
render = web.template.render("Views/Templates", base="MainLayout",
                             globals={'session': session_data, 'current_user': session_data["user"]})
# Bootstrap 5 app-shell layout; pages are moved onto it one at a time (pilot: Expenses).
render_app = web.template.render("Views/Templates", base="AppLayout",
                                 globals={'session': session_data})


class Home:
    def GET(self):
        return render.Home()


class Login:
    def GET(self):
        return render.Login()


class CheckLogin:
    def POST(self):
        formData = web.input()
        login = UserAccountModel.Login()
        user = login.checkUser(formData)
        if user:
            session_data["user"] = user
            data = {"UserId": session_data["user"]["UserId"],
                    "LastLoggedInTime": datetime.datetime.now()}
            login.updateUser(data)
            return "success"
        return "error"


class Register:
    def GET(self):
        return render.Register()


class PostRegistration:
    def POST(self):
        formData = web.input()
        login = UserAccountModel.Login()
        result = login.createUser(formData)
        return result


class Logout:
    def GET(self):
        session["user"] = None
        session_data["user"] = None
        session.kill()
        return "success"


class Summary:
    def GET(self):
        lastTimeVisit = None
        category_amounts_dict = {}
        book_read_list = None
        books_start_date = None
        completed_books = 0
        books_read_year_graph = "error"
        books_read_per_month_current_year_graph = "error"
        feelings_update_info = ""
        current_month_expense_amount = 0
        last_month_expense_amount = 0
        current_year_expense_graph_loaded = "error"
        reminder_list = []
        pending_reminder_list = []
        learning_list = []
        today_expense = 0
        monthly_avg_expense = 0
        monthly_exp_warning = False
        health_graph_loaded = "error"
        weekly_budget = 0
        journals_count = 0
        current_year_movies_count = 0
        current_movies_count = 0
        all_movies_count = 0
        movietypes_wordcloud_loaded = "error"
        movietypes_bar_created = "error"
        movie_months_graph_created = "error"
        movies_year_graph_created = "error"
        movies_language_graph_created = "error"
        movies_start_date = None
        movies_end_date = None


        if session_data["user"] is not None:
            # Store current userid from user session
            current_user = session_data["user"]["UserId"]
            # Last time visit
            lastTimeVisit = humanize.naturaltime(datetime.datetime.now() - session_data["user"]["LastLoggedInTime"])

            # Expense summary
            expense = ExpenseModel.Expense()
            category_amounts_dict = expense.getMonthlyExpenseCategorySplit(current_user)
            if len(category_amounts_dict.items()) > 0:
                key_of_maxvalue = max(category_amounts_dict, key=category_amounts_dict.get)
                category_amounts_dict[key_of_maxvalue + '__max'] = category_amounts_dict[key_of_maxvalue]
                del category_amounts_dict[key_of_maxvalue]
            # Current month expense
            current_month_expense_amount = expense.getCurrentMonthAmount(current_user)
            # Last month expense
            current_year = datetime.date.today().year
            if datetime.date.today().month == 1:
                prev_month = 12
                prev_year = current_year - 1
            else:
                prev_month = datetime.date.today().month - 1
                prev_year = current_year
            last_month_expense_amount = expense.get_nth_month_amount(userid=current_user,
                                                                     month_n=prev_month,
                                                                     year_n=prev_year)
            current_year_expense_graph_loaded = expense.current_year_total_graph(userid=current_user)

            # Todays expense
            today_expense = expense.getTodaysExpense(current_user)

            # Monthly average expense
            monthly_avg_expense = expense.getAverageMonthlyExpense(current_user)

            # Current month expense warning
            if current_month_expense_amount > 0.00:
                if (current_month_expense_amount >= (monthly_avg_expense - 5000) or
                        current_month_expense_amount >= (last_month_expense_amount - 5000)):
                    monthly_exp_warning = True
                else:
                    monthly_exp_warning = False

            # Weekly budget
            remaining_weeks = Common.get_remaining_weeknumbers_in_month()
            weekly_budget = (monthly_avg_expense - current_month_expense_amount) / remaining_weeks

            # Books details
            books = BookModel.Book()
            book_read_list = books.getReadInProgressBookList(current_user)
            completed_books = books.getCompletedBooksCount(current_user)
            books_read_year_graph = books.getBooksReadPerYearGraph(current_user)
            books_read_per_month_current_year_graph = books.getBooksReadPerMonthCurrentYear(current_user)

            # Feelings details
            feelings = FeelingsModel.Feelings()
            lastUpdateDate = feelings.getLastUpdatedDate(current_user)
            if lastUpdateDate is not None:
                feelings_update_info = "Feelings information updated on " + str(lastUpdateDate)
            else:
                feelings_update_info = "Update your feelings information"

            # Reminders
            reminder_model = ReminderModel.Reminder()
            start_date = datetime.datetime.now()
            reminder_result = reminder_model.get_n_reminders(userid=current_user,
                                                             start_date=start_date,
                                                             record_numbers=10)

            for record in reminder_result:
                reminder_dict = {
                    "ReminderId": record["ReminderId"],
                    "EventName": record["EventName"],
                    "NextDate": datetime.datetime.strftime(record["ReminderDate"], "%Y-%m-%d")
                }
                reminder_list.append(reminder_dict)

            reminder_result = reminder_model.get_n_pending_reminders(userid=current_user,
                                                                     record_count=10)
            for record in reminder_result:
                reminder_dict = {
                    "ReminderId": record["ReminderId"],
                    "EventName": record["EventName"],
                    "NextDate": datetime.datetime.strftime(record["ReminderDate"], "%Y-%m-%d")
                }
                pending_reminder_list.append(reminder_dict)

            # Learnings for the year
            learning_model = LearningsModel.Learning()
            results = learning_model.getLearningsForCurrentYear(userid=current_user)
            month_list = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                          "October", "November", "December"]
            for mnth in month_list:
                learning_list.append({'month': mnth, 'subject': []})
            for rec in results:
                learning_list[rec["LearnedDate"].month - 1]['subject'].append(rec["Subject"])

            # Health details
            health_class = HealthModel.Health()
            health_graph_loaded = health_class.get_current_year_graphics(userid=current_user)

            # Journal Count
            journal_class = JournalModel.Journal()
            journals_count = journal_class.getCountjournalsForUser(userid=current_user)

            # Movies
            movies_class = MoviesModel.Movies()
            current_year_movies_count = movies_class.get_movies_count_current_year(userid=current_user)
            current_movies_count = movies_class.get_movies_current_month(userid=current_user)
            all_movies_count = movies_class.get_movies_count_for_user(userid=current_user)
            movietypes_wordcloud_loaded = movies_class.get_wordcloud_for_movie_types(userid=current_user)
            movietypes_bar_created = movies_class.get_bar_for_movie_types(userid=current_user)
            movie_months_graph_created = movies_class.get_bar_count_per_month(userid=current_user)
            movies_year_graph_created = movies_class.get_graph_count_per_year(userid=current_user)
            movies_language_graph_created = movies_class.get_bar_count_for_languages(userid=current_user)
            movies_start_end_dates = Common.get_start_end_dates(userid=current_user,
                                                                collection_name="Movies",
                                                                field_name="WatchDate")
            movies_start_date = movies_start_end_dates['minDate']
            movies_end_date = movies_start_end_dates['maxDate']
            books_start_end_date = Common.get_start_end_dates(userid=current_user,
                                                              collection_name="Books",
                                                              field_name="StartDate")
            books_start_date = books_start_end_date['minDate']

        data = {"LastTimeVisit": lastTimeVisit,
                "ExpenseCategoryAmounts": category_amounts_dict,
                "ExpenseCurrentMonthAmount": current_month_expense_amount,
                "ExpenseLastMonthAmount": last_month_expense_amount,
                "ExpenseWarning": monthly_exp_warning,
                "ExpenseYearGraph": current_year_expense_graph_loaded,
                "TodaysExpense": today_expense,
                "MonthlyAverageExpense": monthly_avg_expense,
                "BooksStartDate": books_start_date,
                "ReadInProgressBooks": book_read_list,
                "CompletedBooksCount": completed_books,
                "BooksPerYearGraph": books_read_year_graph,
                "BooksPerMonthInCurrentYear" : books_read_per_month_current_year_graph,
                "LastFeelingUpdate": feelings_update_info,
                "ReminderList": reminder_list,
                "PendingReminderList": pending_reminder_list,
                "LearningList": learning_list,
                "ExerciseGraph": health_graph_loaded,
                "WeeklyBudget": weekly_budget,
                "JournalsCount": journals_count,
                "CurrentYearMoviesCount": current_year_movies_count,
                "CurrentMonthMoviesCount": current_movies_count,
                "AllMoviesCount": all_movies_count,
                "MoviesTypesWordCloud": movietypes_wordcloud_loaded,
                "MoviesTypesBar": movietypes_bar_created,
                "MoviesMonthsBar": movie_months_graph_created,
                "MoviesYearGraph": movies_year_graph_created,
                "MoviesLanguageGraph": movies_language_graph_created,
                "MoviesStartDate": movies_start_date,
                "MoviesEndDate": movies_end_date
                }
        return render.Summary(data)


class Learnings:
    def GET(self):
        today = date.today()
        learnings = []
        if session_data["user"] is not None:
            learning = LearningsModel.Learning()
            for rec in learning.getLearningsForCurrentYear(session_data["user"]["UserId"]):
                learned = rec.get("LearnedDate")
                learnings.append({"Subject": rec.get("Subject") or "",
                                  "LearnedDate": learned.strftime("%Y-%m-%d") if learned else "",
                                  "ThisMonth": bool(learned) and learned.month == today.month,
                                  "Id": str(rec["_id"])})
        # Newest first; ObjectIds grow over time, so they break same-day ties.
        learnings.sort(key=lambda r: (r["LearnedDate"], r["Id"]), reverse=True)
        pagedata = {"MonthName": today.strftime("%B"),
                    "Learnings": learnings,
                    "ThisMonthCount": len([r for r in learnings if r["ThisMonth"]]),
                    "ThisYearCount": len(learnings),
                    "ActiveMonths": len({r["LearnedDate"][:7] for r in learnings if r["LearnedDate"]})}
        return render_app.Learning(pagedata)


class SaveLearning:
    def POST(self):
        data = web.input(Subject="")
        subject = data.Subject.strip()
        # A logged-out save or a missing Subject used to raise a 500; blank subjects were saved.
        if session_data["user"] is None or not subject:
            return "error"
        learningData = {"UserId": session_data["user"]["UserId"],
                        "LearnedDate": datetime.datetime.combine(date.today(), datetime.time()),
                        "Subject": subject}
        learning = LearningsModel.Learning()
        return learning.createLearning(learningData)


class Movies:
    def GET(self):
        settings = SettingsModel.Settings()
        if session_data["user"] is not None:
            userid = session_data["user"]["UserId"]
        else:
            userid = ""
        # Load movie types for the html drop down
        movie_cursor = settings.get_settings(userid,
                                             'Movies',
                                             'Type')
        movie_types = []
        if movie_cursor is None:
            movie_types = []
        else:
            for document in movie_cursor:
                movie_types.append(document['Content'])
            movie_cursor.close()

        # Load Movie languages for html drop down
        movie_languages = []
        movie_cursor = settings.get_settings(userid,
                                             'Movies',
                                             'Language')

        if movie_cursor is None:
            movie_languages = []
        else:
            for document in movie_cursor:
                movie_languages.append(document['Content'])
            movie_cursor.close()

        movie_data = {'movie_types': movie_types,
                      'movie_languages': movie_languages}

        return render_app.Movies(movie_data)

class Reminders:
    def GET(self):
        return render_app.Reminders()


class SaveReminder:
    def POST(self):
        data = web.input(EventName="", StartDate="", Interval="", IntervalType="", Comments="")
        if session_data["user"] is None:
            return "error"
        # Validate before saving: a blank or non-numeric interval used to raise a 500.
        try:
            datetime.datetime.strptime(data.StartDate, "%Y-%m-%d")
            interval_ok = int(data.Interval) >= 1
        except ValueError:
            return "error"
        if not data.EventName.strip() or not interval_ok or data.IntervalType not in ("Days", "Months", "Year"):
            return "error"
        reminder_obj = ReminderModel.Reminder()
        result = reminder_obj.saveReminder(session_data["user"]["UserId"], data=data)
        return result


class GetAllReminders:
    def GET(self):
        if session_data["user"] is None:
            return ""
        reminder_obj = ReminderModel.Reminder()
        result_set = reminder_obj.get_all_reminders(userid=session_data["user"]["UserId"])
        json_string = ""
        for record in result_set:
            record["_id"] = str(record["_id"])
            reminder_dict = {'StartDate': datetime.datetime.strftime(record["StartDate"], "%Y-%m-%d"),
                             'IntervalPeriod': record['IntervalPeriod'],
                             'IntervalType': record['IntervalType'],
                             'ReminderDate': datetime.datetime.strftime(record["ReminderDate"], "%Y-%m-%d"),
                             'Comments': record['Comments'],
                             'ReminderId': record['ReminderId'],
                             'EventName': record['EventName'],
                             '_id': record['_id']
                             }
            json_string = json_string + json.dumps(reminder_dict) + "`^`"
        return json_string


class DeleteReminderOne:
    def POST(self):
        web_input = web.input()
        reminder_class = ReminderModel.Reminder()
        result = reminder_class.delete_reminder_by_id(web_input)
        return result


class Books:
    def GET(self):
        book = BookModel.Book()
        result = []
        if session_data["user"] is not None:
            result = book.getBooks(session_data["user"]["UserId"])
        bookList = []
        for bookone in result:
            start_date = bookone["StartDate"]
            end_date = bookone["EndDate"]
            bookone["StartDate"] = str(start_date)[:10]
            if str(end_date)[:10] == "9999-12-31":
                bookone["EndDate"] = ""
                bookone["Days"] = None
            else:
                bookone["EndDate"] = str(end_date)[:10]
                bookone["Days"] = max((end_date - start_date).days, 0) + 1
            bookList.append(bookone)
        bookList.sort(key=lambda b: b["StartDate"], reverse=True)

        current_year = str(date.today().year)
        finished = [b for b in bookList if b["EndDate"]]
        pageinput = {"Books": bookList,
                     "ReadingCount": len(bookList) - len(finished),
                     "FinishedThisYear": len([b for b in finished if b["EndDate"].startswith(current_year)]),
                     "FinishedTotal": len(finished)}

        return render_app.Books(pageinput)


class SaveBook:
    def POST(self):
        data = web.input()
        book = BookModel.Book()
        listKeys = data.keys()
        if data.StartDate == "":
            data.StartDate = str(datetime.datetime.now())
            data.StartDate = data.StartDate[:10]  # get the first 10 digits

        if data.EndDate == "":
            data.EndDate = str(datetime.datetime.strptime("9999-12-31", "%Y-%m-%d"))
            data.EndDate = data.EndDate[:10]

        dtStartDate = datetime.datetime.strptime(data.StartDate, "%Y-%m-%d")
        bookData = {"UserId": session_data["user"]["UserId"], "BookName": data.BookName, "StartDate": dtStartDate,
                    "EndDate": datetime.datetime.strptime(data.EndDate, "%Y-%m-%d"), "RelatedTo": data.RelatedTo,
                    "Author": data.Author,
                    "Comments": data.Comments, "PrivateInfo": listKeys.__contains__("PrivateInfo")}
        # if hiddenbookid is blank, means new record which we need to create
        # else we need to update the existing record
        if data.hiddenbookid == "":
            result = book.createBook1(bookData)
        else:
            result = book.updateOneBook(
                {"_id": ObjectId(data.hiddenbookid)},
                {"$set": bookData}
            )
        return result


class GetBookOne:
    def GET(self):
        data = web.input()
        book = BookModel.Book()
        result = book.getBookOne({"_id": ObjectId(data["_id"])})
        if str(result["EndDate"])[:4] == "9999":
            strEndDate = ""
        else:
            strEndDate = str(result["EndDate"])[:10]

        if result["PrivateInfo"]:
            strPrivateInfo = "True"
        else:
            strPrivateInfo = ""

        dictobj = {"UserId": result["UserId"],
                   "BookName": result["BookName"],
                   "StartDate": str(result["StartDate"])[:10],
                   "EndDate": strEndDate,
                   "RelatedTo": result["RelatedTo"],
                   "Author": result["Author"],
                   "Comments": result["Comments"],
                   "PrivateInfo": strPrivateInfo
                   }
        jsonString = json.dumps(dictobj)
        return jsonString


class DeleteBook:
    def POST(self):
        data = web.input()
        book = BookModel.Book()
        result = book.deleteBook(data)
        return result


class Health:
    def GET(self):
        today = date.today()
        exercise_dates = []
        if session_data["user"] is not None:
            # From 1 Jan last year, so the calendar can go back and a streak can cross New Year.
            start = datetime.datetime(today.year - 1, 1, 1)
            end = datetime.datetime.combine(today, datetime.time())
            health_class = HealthModel.Health()
            dates = health_class.get_exercise_dates(session_data["user"]["UserId"], start, end)
            exercise_dates = sorted({d.strftime("%Y-%m-%d") for d in dates})
        pagedata = {"ExerciseDates": exercise_dates,
                    "Today": today.strftime("%Y-%m-%d"),
                    "RangeStart": "%d-01-01" % (today.year - 1)}
        return render_app.Health(pagedata)


class UpdateExerciseStatus:
    def POST(self):
        data = web.input(ExerciseDate="")
        # A logged-out save used to write a record with an empty UserId; a missing or bad date raised a 500.
        if session_data["user"] is None:
            return "error"
        try:
            record_date = datetime.datetime.strptime(data.ExerciseDate, "%Y-%m-%d")
        except ValueError:
            return "error"
        if record_date.date() > date.today():
            return "error"

        health_class = HealthModel.Health()
        try:
            exercise_update_result = health_class.update_exercise_status(session_data["user"]["UserId"], True, record_date)
            if exercise_update_result.acknowledged:
                return "success"
            else:
                return "error"
        except Exception as ex:
            return "error"


class Journal:
    def GET(self):
        journal_class = JournalModel.Journal()
        if session_data["user"] is not None:
            userid = session_data["user"]["UserId"]
        else:
            userid = ""
        journal_notes = journal_class.getAllJournalsForUser(userid)
        journal_list = []
        for data in journal_notes:
            notes = data.get("Notes") or ""
            sensitive = bool(data.get("EncodedInformation"))
            updated = data.get("UpdatedDate") or data.get("CreatedDate")
            journal_list.append({"subject": data.get("Subject") or "",
                                 # Sensitive notes never have their text sent to the list page.
                                 "preview": "" if sensitive else (notes[:240] + ("…" if len(notes) > 240 else "")),
                                 "sensitive": sensitive,
                                 "important": data.get("PriorityLevel") == "Important",
                                 "updated": str(updated)[:10] if updated else "",
                                 "ObjectId": data["_id"]}
                                )
        # Newest first; ObjectIds grow over time, so they break same-day ties.
        journal_list.sort(key=lambda j: (j["updated"], str(j["ObjectId"])), reverse=True)
        pagedata = {"journal_records": journal_list,
                    "important_count": len([j for j in journal_list if j["important"]])}
        return render_app.Journal(pagedata)


class createJournal:
    def POST(self):
        data = web.input()
        encode_text = True
        try:
            data["encode_data"]
        except Exception as ex:
            encode_text = False
        journal_class = JournalModel.Journal()
        str_current_date = str(date.today())
        current_date = datetime.datetime.strptime(str_current_date, "%Y-%m-%d")
        journal_data = {"UserId": session_data["user"]["UserId"],
                        "CreatedDate": current_date,
                        "UpdatedDate": current_date,
                        "Subject": data["subject"],
                        "Notes": data["notes"],
                        "EncodedInformation": encode_text,
                        "PriorityLevel": data["radio_priority"]
                        }
        result = journal_class.createNewJournal(journal_data)
        return result


class updateJournal:
    def POST(self):
        data = web.input()
        journal_class = JournalModel.Journal()
        str_current_date = str(date.today())
        current_date = datetime.datetime.strptime(str_current_date, "%Y-%m-%d")
        result = journal_class.updateJournal(data)
        return result


class GetJournalOne:
    def POST(self):
        data = web.input()
        journal_class = JournalModel.Journal()
        result = journal_class.getJournalRecord_one(data)
        if not result or result == "error":
            return "error"
        dict_obj = {"ObjectId": str(result["_id"]),
                    "Subject": result.get("Subject") or "",
                    "Notes": result.get("Notes") or "",
                    "EncodedInformation": bool(result.get("EncodedInformation")),
                    "PriorityLevel": result.get("PriorityLevel") or "Normal"
                    }
        json_string = json.dumps(dict_obj)
        return json_string


class DeleteJournalOne:
    def POST(self):
        data = web.input();
        journal_class = JournalModel.Journal()
        result = journal_class.delete_journal_one(data["objectid"])
        return result

# Mood scale for the Feelings page, best first. Records saved before the scale existed hold
# "happy" or "sad"; they're shown as "good" and "low" and are not rewritten.
MOODS = [{"value": "great", "label": "Great", "emoji": "\U0001F604"},
         {"value": "good", "label": "Good", "emoji": "\U0001F642"},
         {"value": "okay", "label": "Okay", "emoji": "\U0001F610"},
         {"value": "low", "label": "Low", "emoji": "\U0001F615"},
         {"value": "bad", "label": "Bad", "emoji": "\U0001F622"}]
LEGACY_MOODS = {"happy": "good", "sad": "low"}


FEELING_NOTE_MAX = 280


class Feelings:
    def GET(self):
        today = date.today()
        entries = {}
        range_start = "%d-01-01" % (today.year - 1)
        if session_data["user"] is not None:
            valid = {m["value"] for m in MOODS}
            feelings = FeelingsModel.Feelings()
            # Every day up to today, so moods added for earlier days always show.
            end = datetime.datetime.combine(today, datetime.time())
            for rec in feelings.get_feelings(session_data["user"]["UserId"], end_date=end):
                mood = LEGACY_MOODS.get(rec.get("Feelings"), rec.get("Feelings"))
                if mood in valid and rec.get("FeltDate"):
                    entries[rec["FeltDate"].strftime("%Y-%m-%d")] = {"mood": mood, "note": rec.get("Note") or ""}
            if entries:
                # The calendar goes back to 1 Jan last year, or further if there are older entries.
                range_start = min(range_start, min(entries)[:7] + "-01")
        pagedata = {"Moods": MOODS,
                    "EntriesJson": json.dumps(entries),
                    "Today": today.strftime("%Y-%m-%d"),
                    "RangeStart": range_start,
                    "NoteMax": FEELING_NOTE_MAX}
        return render_app.Feelings(pagedata)


class SaveFeeling:
    def POST(self):
        data = web.input(Feeling="", FeltDate="", Note="")
        # A logged-out save or a missing Feeling used to raise a 500; any value was stored.
        if session_data["user"] is None or data.Feeling not in {m["value"] for m in MOODS}:
            return "error"
        try:
            felt_date = datetime.datetime.strptime(data.FeltDate, "%Y-%m-%d") if data.FeltDate \
                else datetime.datetime.combine(date.today(), datetime.time())
        except ValueError:
            return "error"
        note = data.Note.strip()
        if felt_date.date() > date.today() or len(note) > FEELING_NOTE_MAX:
            return "error"
        update = {"$set": {"Feelings": data.Feeling}}
        if note:
            update["$set"]["Note"] = note
        else:
            update["$unset"] = {"Note": ""}
        feeling = FeelingsModel.Feelings()
        result = feeling.updateFeeling({"UserId": session_data["user"]["UserId"], "FeltDate": felt_date}, update)
        if result and result.acknowledged:
            return "success"
        else:
            return "error"


class Expenses:
    def GET(self):
        expense = ExpenseModel.Expense()
        settings = SettingsModel.Settings()

        if session_data["user"] is None:
            userid = None
        else:
            userid = session_data["user"]["UserId"]
        currMonthAmt = expense.getCurrentMonthAmount(userid)

        #Load expense categories  for html drop down
        expense_categories = []
        settings_cursor = settings.get_settings(userid,
                                                "Expenses",
                                                "Category")
        if settings_cursor is None:
            expense_categories = []
        else:
            for document in settings_cursor:
                expense_categories.append(document["Content"])
        settings_cursor.close()

        pageinput = {"CurrentMonthAmount": currMonthAmt,
                     "TodayAmount": expense.getTodaysExpense(userid),
                     "MonthlyAverage": round(expense.getAverageMonthlyExpense(userid)),
                     "MonthLabel": date.today().strftime("%B %Y"),
                     "Categories": expense_categories}

        return render_app.Expenses(pageinput)


class Save_Expense:
    def POST(self):
        data = web.input()
        strDate = str(data["ExpenseDate"])
        if strDate == "" or strDate is None:
            currentDate = datetime.date.today()
            strDate = str(currentDate)
        sendData = {"UserId": session_data["user"]["UserId"],
                    "ExpenseDate": datetime.datetime.strptime(strDate, "%Y-%m-%d"),
                    "Amount": int(data["Amount"]),
                    "Category": data["Category"],
                    "Description": data["Description"]
                    }
        expense = ExpenseModel.Expense()
        result = expense.createExpense(sendData)
        if result:
            return "success"
        else:
            return "error"


class UploadExpenses:
    def POST(self):
        if session_data["user"] is None:
            return json.dumps({"ok": 0, "failed": 0, "errors": ["Login required"]})

        form = web.input(expense_file={})
        uploaded = form.get("expense_file")
        if uploaded is None or not getattr(uploaded, "filename", None):
            return json.dumps({"ok": 0, "failed": 0, "errors": ["No Excel file uploaded"]})

        try:
            file_bytes = uploaded.file.read()
            if not file_bytes:
                file_bytes = uploaded.value
            df = pd.read_excel(BytesIO(file_bytes))
        except Exception as ex:
            return json.dumps({"ok": 0, "failed": 0, "errors": ["Unable to read Excel file: " + str(ex)]})

        required_columns = ["Category", "Amount", "ExpenseDate"]
        if not all(column in df.columns for column in required_columns):
            return json.dumps({
                "ok": 0,
                "failed": 0,
                "errors": ["Excel must contain columns: Category, Amount, ExpenseDate"]
            })

        userid = session_data["user"]["UserId"]
        settings = SettingsModel.Settings()
        expense_settings_cursor = settings.get_settings(userid, "Expenses", "Category")
        expense_categories = []
        if expense_settings_cursor is not None:
            for document in expense_settings_cursor:
                expense_categories.append(document["Content"])
        if not expense_categories:
            return json.dumps({
                "ok": 0,
                "failed": 0,
                "errors": ["No categories configured! Update Settings."]
            })

        expense = ExpenseModel.Expense()
        ok_count = 0
        failed_count = 0
        errors = []

        for index, row in df.iterrows():
            try:
                description = ""
                if "Description" in df.columns and not pd.isna(row["Description"]):
                    description = str(row["Description"])
                if pd.isna(row["Category"]) or pd.isna(row["Amount"]):
                    failed_count += 1
                    errors.append("Row " + str(index) + ": Category and Amount are required")
                    continue
                if pd.isna(row["ExpenseDate"]):
                    failed_count += 1
                    errors.append("Row " + str(index) + ": ExpenseDate is required")
                    continue
                category_name = str(row["Category"]).strip()
                if category_name not in expense_categories:
                    failed_count += 1
                    errors.append("Row " + str(index) + ": Invalid category: " + category_name)
                    continue
                raw_date = row["ExpenseDate"]
                if hasattr(raw_date, "to_pydatetime"):
                    row_expense_date = raw_date.to_pydatetime().replace(
                        hour=0, minute=0, second=0, microsecond=0)
                else:
                    row_expense_date = datetime.datetime.strptime(str(raw_date)[:10], "%Y-%m-%d")
                send_data = {
                    "UserId": userid,
                    "ExpenseDate": row_expense_date,
                    "Amount": int(float(row["Amount"])),
                    "Category": category_name,
                    "Description": description
                }
                result = expense.createExpense(send_data)
                if result:
                    ok_count += 1
                else:
                    failed_count += 1
                    errors.append("Row " + str(index) + ": failed to save")
            except Exception as ex:
                failed_count += 1
                errors.append("Row " + str(index) + ": " + str(ex))

        return json.dumps({"ok": ok_count, "failed": failed_count, "errors": errors})


class GetCurrentMonthExpenseDetails:
    def GET(self):
        expense = ExpenseModel.Expense()
        if session_data["user"] is None:
            userid = None
        else:
            userid = session_data["user"]["UserId"]
        result = expense.getCurrentMonthExpenseDetails(userid)
        if result == "error":
            return "error"
        else:
            jsonString = ""
            for data in result:
                data["_id"] = str(data["_id"])
                data["ExpenseDate"] = str(data["ExpenseDate"])[:10]
                obj = {"_id": data["_id"],
                       "ExpenseDate": data["ExpenseDate"],
                       "Amount": data["Amount"],
                       "Category": data["Category"],
                       "Description": data["Description"]
                       }
                jsonString = jsonString + json.dumps(obj) + "`^`"

            return jsonString


class AllExpenseTrend:
    def GET(self):
        expense = ExpenseModel.Expense()
        if session_data["user"] is None:
            userid = None
        else:
            userid = session_data["user"]["UserId"]
        result = expense.get_all_expense_trend(userid)
        return result


class SaveMovie:
    def POST(self):
        movie = MoviesModel.Movies()
        data = web.input()

        watch_date = str(data["WatchDate"])
        if watch_date == "" or watch_date is None:
            watch_date = str(datetime.date.today())

        already_watched = True
        try:
            data['watched']
            already_watched = True
        except KeyError:
            already_watched = False

        insert_data = {"UserId": session_data["user"]["UserId"],
                       "MovieName": data["MovieName"],
                       "MovieType": data["Type"],
                       "Language": data["Language"],
                       "WatchDate": datetime.datetime.strptime(watch_date, "%Y-%m-%d"),
                       "Comments": data["Comments"],
                       "Watched": already_watched
                       }
        # print(insert_data)
        result = movie.insert_one_movie(insert_data)
        return result


class ViewAllMovies:
    def GET(self):
        movie = MoviesModel.Movies()
        if session_data["user"] is None:
            return
        movies_data = movie.get_movies(userid=session_data["user"]["UserId"])

        movie_record_list = []

        if movies_data:
            for item in movies_data:
                movie_dict = item
                movie_dict.pop('_id')  # TODO - Removing the record object id
                movie_dict['WatchDate'] = movie_dict['WatchDate'].strftime("%Y-%m-%d")
                movie_dict.pop('UserId')
                movie_record_list.append(movie_dict)
            json_string = json.dumps(movie_record_list)
            return json_string
        else:
            return "error"


class ViewMoviesToWatch:
    def GET(self):
        movie = MoviesModel.Movies()
        if session_data["user"] is None:
            return
        movies_data = movie.get_movies_to_watch(userid=session_data["user"]["UserId"])

        movie_record_list = []

        if movies_data:
            for item in movies_data:
                movie_dict = item
                movie_dict.pop('_id')  # TODO - Removing the record object id
                movie_dict['WatchDate'] = movie_dict['WatchDate'].strftime("%Y-%m-%d")
                movie_dict.pop('UserId')
                movie_record_list.append(movie_dict)
            json_string = json.dumps(movie_record_list)
            return json_string
        else:
            return "error"


if __name__ == "__main__":
    app.run()
