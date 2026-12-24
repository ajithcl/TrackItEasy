############################
# Author : Ajith kumar CL  #
# Date   : 07 Nov 2019     #
############################

import datetime
import hmac
import humanize
import json
import re
import secrets
import sys
from urllib.parse import quote
import web
from bson import ObjectId
from io import BytesIO

import pandas as pd

from Models import UserAccountModel, BookModel, FeelingsModel, LearningsModel, ExpenseModel, ReminderModel, JournalModel
from Models import HealthModel, Common, MoviesModel, SettingsModel, SavingModel, PlaceModel
from Models import RecommendationModel, ServerConfigModel, Tmdb
from Models import IncomeModel, CashFlowModel, BudgetModel, WeightModel, MedicalModel, BackupModel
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
    '/getsickness', 'GetSickness',
    '/save_sickness', 'SaveSickness',
    '/delete_sickness', 'DeleteSickness',
    '/getweight', 'GetWeight',
    '/save_weight', 'SaveWeight',
    '/delete_weight', 'DeleteWeight',
    '/save_weight_goal', 'SaveWeightGoal',
    '/delete_weight_goal', 'DeleteWeightGoal',
    '/medical', 'MedicalPage',
    '/getmedical', 'GetMedical',
    '/save_medical', 'SaveMedical',
    '/delete_medical', 'DeleteMedical',
    '/upload_medical_file', 'UploadMedicalFile',
    '/medical_file', 'MedicalFile',
    '/delete_medical_file', 'DeleteMedicalFile',
    '/backup', 'DownloadBackup',
    '/restore_preview', 'RestorePreview',
    '/restore_backup', 'RestoreBackup',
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
    '/getbudgets', 'GetBudgets',
    '/save_budgets', 'SaveBudgets',
    '/savings', 'Savings',
    '/save_saving', 'SaveSaving',
    '/delete_saving', 'DeleteSaving',
    '/getsavings', 'GetSavings',
    '/income', 'IncomePage',
    '/save_income', 'SaveIncome',
    '/delete_income', 'DeleteIncome',
    '/getincome', 'GetIncome',
    '/cashflow', 'CashFlow',
    '/getcashflow', 'GetCashFlow',
    '/places', 'Places',
    '/getplaces', 'GetPlaces',
    '/save_place', 'SavePlace',
    '/save_visit', 'SaveVisit',
    '/delete_visit', 'DeleteVisit',
    '/delete_place', 'DeletePlace',
    '/movies', 'Movies',
    '/save_movie', 'SaveMovie',
    '/rate_movie', 'RateMovie',
    '/update_movie', 'UpdateMovie',
    '/delete_movie', 'DeleteMovie',
    '/viewallmovies', 'ViewAllMovies',
    '/viewmoviestowatch', 'ViewMoviesToWatch',
    '/settings', 'SettingsPage',
    '/addsetting', 'AddSetting',
    '/deletesetting', 'DeleteSetting',
    '/save_tmdb_key', 'SaveTmdbKey',
    '/test_tmdb_key', 'TestTmdbKey',
    '/delete_tmdb_key', 'DeleteTmdbKey',
    '/save_recommendation_setting', 'SaveRecommendationSetting',
    '/get_recommendations', 'GetRecommendations',
    '/recommendation_action', 'RecommendationAction'
)

app = web.application(urls, globals())
session = web.session.Session(app, web.session.DiskStore("sessions"), initializer={'account': None})


def current_user():
    """The user logged in on this browser ({"UserId", "LastLoggedInTime"}), or None.

    The key is "account", not "user": session files written before logins were per browser can
    hold another person's details under "user", so that key must never be trusted.
    """
    return session.get("account")


def csrf_token():
    """This browser's CSRF token, created on first use. The layouts put it in a <meta> tag."""
    if not session.get("csrf"):
        session.csrf = secrets.token_urlsafe(32)
    return session.csrf


def csrf_protect(handler):
    """Rejects any request that can change something unless it carries the session's token.

    Another site can make the browser send requests with our cookie, but it can't read the
    token or set the X-CSRF-Token header. app.js adds the header to every jQuery request.
    """
    if web.ctx.method not in ("GET", "HEAD", "OPTIONS"):
        expected = session.get("csrf")
        sent = web.ctx.env.get("HTTP_X_CSRF_TOKEN", "")
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            raise web.forbidden()
    return handler()


# Added after the session's own processor, so the session is already loaded.
app.add_processor(csrf_protect)


# Bootstrap 5 app-shell layout with the sidebar; every page except Login and Register.
render_app = web.template.render("Views/Templates", base="AppLayout",
                                 globals={'current_user': current_user, 'csrf_token': csrf_token})
# Centred layout without the sidebar, for Login and Register.
render_auth = web.template.render("Views/Templates", base="AuthLayout",
                                  globals={'current_user': current_user, 'csrf_token': csrf_token})


# Rules for new accounts (existing accounts are not re-checked when logging in).
USER_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,30}$")
PASSWORD_MIN = 8
PASSWORD_MAX_BYTES = 72   # bcrypt ignores anything after 72 bytes


class Home:
    def GET(self):
        return render_app.Home()


class Login:
    def GET(self):
        return render_auth.Login()


class CheckLogin:
    def POST(self):
        formData = web.input(UserId="", password="")
        # A missing field used to raise a 500.
        if not formData.UserId or not formData.password:
            return "error"
        login = UserAccountModel.Login()
        user = login.checkUser(formData)
        if user:
            # A new session ID on login, so an ID planted in the browser beforehand can't be reused.
            if session.session_id in session.store:
                del session.store[session.session_id]
            session.session_id = session._generate_session_id()
            session.csrf = None   # and a new CSRF token, made on the next page
            # Only what pages need; the rest of the record includes the password hash.
            session.account = {"UserId": user["UserId"], "LastLoggedInTime": user.get("LastLoggedInTime")}
            data = {"UserId": user["UserId"],
                    "LastLoggedInTime": datetime.datetime.now()}
            login.updateUser(data)
            return "success"
        return "error"


class Register:
    def GET(self):
        return render_auth.Register({"PasswordMin": PASSWORD_MIN})


class PostRegistration:
    def POST(self):
        formData = web.input(UserId="", Password="")
        formData.UserId = formData.UserId.strip()
        # A missing field used to raise a 500, and blank user IDs and passwords were accepted.
        if (not USER_ID_PATTERN.match(formData.UserId) or len(formData.Password) < PASSWORD_MIN
                or len(formData.Password.encode("utf8")) > PASSWORD_MAX_BYTES):
            return "invalid"
        login = UserAccountModel.Login()
        # "success", "exists" (user ID taken) or "error"
        return login.createUser(formData)


class Logout:
    # POST, so another site can't log you out with a link or an image tag.
    def POST(self):
        session.kill()
        return "success"


def _sparkline(trend, width=120, height=36, pad=3):
    """The points of an SVG polyline for [(day number, value)], or None with fewer than two."""
    if len(trend) < 2:
        return None
    values = [value for _, value in trend]
    low, span = min(values), max(values) - min(values)

    def point(day, value):
        x = pad + day * (width - 2 * pad) / (WeightModel.TREND_DAYS - 1)
        # A flat line sits in the middle.
        y = height - pad - (value - low) * (height - 2 * pad) / span if span else height / 2
        return "%.1f,%.1f" % (x, y)

    return " ".join(point(day, value) for day, value in trend)


class Summary:
    def GET(self):
        if current_user() is None:
            return render_app.Summary({})

        user = current_user()
        userid = user["UserId"]
        today = date.today()
        today_dt = datetime.datetime.combine(today, datetime.time())
        month_start = today_dt.replace(day=1)

        # ---- Expenses ----
        expense = ExpenseModel.Expense()
        month_spent = expense.getCurrentMonthAmount(userid)
        prev_year, prev_month = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
        last_month_spent = expense.get_nth_month_amount(userid=userid, month_n=prev_month, year_n=prev_year)
        monthly_avg = expense.getAverageMonthlyExpense(userid)
        today_spent = expense.getTodaysExpense(userid)
        # With budgets set, they replace the old rule and the average-based weekly budget.
        budgets = BudgetModel.get_overview(userid, today.year, today.month, _expense_categories(userid), today)
        if budgets["has_budgets"]:
            expense_warning = False
            budget_over = [r for r in budgets["rows"] if r["status"] == "over"]
            budget_near = [r for r in budgets["rows"] if r["status"] == "near"]
            monthly_limit = budgets["total_budget"]
            limited_spent = budgets["total_spent"]   # only categories with a budget
        else:
            # Warn when this month is within 5,000 of the monthly average or of last month. A figure
            # of 0 means there's nothing to compare with (January, a new account), so it's ignored.
            expense_warning = month_spent > 0 and any(reference > 0 and month_spent >= reference - 5000
                                                      for reference in (monthly_avg, last_month_spent))
            budget_over, budget_near = [], []
            monthly_limit = monthly_avg
            limited_spent = month_spent
        # What's left of the monthly budget (spending in budgeted categories against their total)
        # or, without budgets, of the average monthly spend, spread over the weeks left in the
        # month. No average yet means nothing to show.
        weeks_left = Common.get_remaining_weeknumbers_in_month()
        budget_left = monthly_limit - limited_spent
        weekly_budget = budget_left / weeks_left if monthly_limit > 0 and budget_left > 0 else None
        split = expense.getMonthlyExpenseCategorySplit(userid)
        split_total = sum(split.values()) or 1
        categories = [{"name": name, "amount": amount, "pct": round(amount * 100 / split_total)}
                      for name, amount in sorted(split.items(), key=lambda kv: kv[1], reverse=True)]

        # ---- Savings: net of withdrawals, so either figure can be negative ----
        saved = SavingModel.Saving().get_overview(userid)["totals"]

        # ---- Reminders: same buckets as the Reminders page (overdue before today, due soon within 30 days) ----
        overdue, upcoming, due_soon = [], [], 0
        for rec in ReminderModel.Reminder().get_all_reminders(userid):
            due = rec.get("ReminderDate")
            if not due:
                continue
            days = (due.date() - today).days
            item = {"EventName": rec.get("EventName") or "", "Date": due.strftime("%Y-%m-%d"), "Days": days}
            if days < 0:
                overdue.append(item)
            else:
                upcoming.append(item)
                if days <= 30:
                    due_soon += 1

        # ---- Books ----
        books = BookModel.Book()
        reading = [b["Name"] for b in (books.getReadInProgressBookList(userid) or [])]
        books_finished = books.getCompletedBooksCount(userid)
        books_since = Common.get_start_end_dates(userid=userid, collection_name="Books", field_name="StartDate")["minDate"]

        # ---- Movies ----
        movies = MoviesModel.Movies()
        movie_dates = Common.get_start_end_dates(userid=userid, collection_name="Movies", field_name="WatchDate")

        # ---- Learnings this year, grouped by month, newest month first ----
        by_month = {}
        for rec in LearningsModel.Learning().getLearningsForCurrentYear(userid=userid):
            learned = rec.get("LearnedDate")
            if learned and rec.get("Subject"):
                by_month.setdefault(learned.month, []).append(rec["Subject"])
        learnings = [{"Month": datetime.date(today.year, m, 1).strftime("%B"), "Subjects": by_month[m]}
                     for m in sorted(by_month, reverse=True)]

        # ---- Health, Feelings, Journal ----
        health = HealthModel.Health()
        exercise_days = len(health.get_exercise_dates(userid, month_start, today_dt))
        today_mood = None
        for rec in FeelingsModel.Feelings().get_feelings(userid, today_dt, today_dt):
            mood = LEGACY_MOODS.get(rec.get("Feelings"), rec.get("Feelings"))
            today_mood = next((m for m in MOODS if m["value"] == mood), None)
        journal_count = JournalModel.Journal().getCountjournalsForUser(userid=userid)
        weight = WeightModel.Weight().get_summary(userid, today)

        # ---- Charts (drawn in the browser by static/js/charts.js) ----
        charts = {"ExpenseYear": expense.get_current_year_totals(userid),
                  "BooksPerYear": books.get_books_per_year(userid),
                  "BooksPerMonth": books.get_books_per_month(userid),
                  "Exercise": health.get_current_year_counts(userid),
                  "MoviesTypes": movies.get_count_by_type(userid),
                  "MoviesMonths": movies.get_count_per_month(userid),
                  "MoviesYears": movies.get_count_per_year(userid),
                  "MoviesLanguages": movies.get_count_by_language(userid)}

        last_login = user.get("LastLoggedInTime")
        hour = datetime.datetime.now().hour
        data = {"Greeting": "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening",
                "UserId": userid,
                "LastVisit": humanize.naturaltime(datetime.datetime.now() - last_login) if last_login else None,
                "TodayMood": today_mood,
                "MonthName": today.strftime("%B"),
                "MonthSpent": month_spent,
                "MonthSaved": saved["month"],
                "YearSaved": saved["year"],
                "LastMonthSpent": last_month_spent,
                "TodaySpent": today_spent,
                "MonthlyAverage": monthly_avg,
                "ExpenseWarning": expense_warning,
                "WeeklyBudget": weekly_budget,
                "WeeksLeft": weeks_left,
                "OverBudget": monthly_limit > 0 and budget_left < 0,
                "HasBudgets": budgets["has_budgets"],
                "MonthlyBudget": budgets["total_budget"],
                "BudgetOver": budget_over,
                "BudgetNear": budget_near,
                "Categories": categories,
                "OverdueCount": len(overdue),
                "DueSoonCount": due_soon,
                "Overdue": overdue[:5],
                "Upcoming": upcoming[:5],
                "Reading": reading,
                "BooksFinished": books_finished,
                "BooksSince": books_since.strftime("%Y-%m-%d") if books_since else None,
                "MoviesThisYear": movies.get_movies_count_current_year(userid=userid),
                "MoviesThisMonth": movies.get_movies_current_month(userid=userid),
                "MoviesAll": movies.get_movies_count_for_user(userid=userid),
                "FavouriteType": movies.get_favourite_type(userid),
                "MoviesSince": movie_dates["minDate"].strftime("%Y-%m-%d") if movie_dates["minDate"] else None,
                "Learnings": learnings,
                "LearningsCount": sum(len(m["Subjects"]) for m in learnings),
                "ExerciseDays": exercise_days,
                "DayOfMonth": today.day,
                "JournalCount": journal_count,
                "Weight": dict(weight, sparkline=_sparkline(weight["trend"])),
                "BackupDue": BackupModel.Backup().reminder_due(userid, today),
                "Today": today.strftime("%Y-%m-%d"),
                "Charts": charts,
                # Goes into a <script> tag, so "<" is escaped to stop user text closing it.
                "ChartsJson": json.dumps(charts).replace("<", "\\u003c")}
        return render_app.Summary(data)


class Learnings:
    def GET(self):
        today = date.today()
        learnings = []
        if current_user() is not None:
            learning = LearningsModel.Learning()
            for rec in learning.getLearningsForCurrentYear(current_user()["UserId"]):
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
        if current_user() is None or not subject:
            return "error"
        learningData = {"UserId": current_user()["UserId"],
                        "LearnedDate": datetime.datetime.combine(date.today(), datetime.time()),
                        "Subject": subject}
        learning = LearningsModel.Learning()
        return learning.createLearning(learningData)


class Movies:
    def GET(self):
        settings = SettingsModel.Settings()
        if current_user() is not None:
            userid = current_user()["UserId"]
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
                      'movie_languages': movie_languages,
                      # Shows the recommendations card while its list loads.
                      'recommendations_on': bool(ServerConfigModel.ServerConfig().get(ServerConfigModel.TMDB_KEY))
                      and RecommendationModel.Recommendations().is_on(userid)}

        return render_app.Movies(movie_data)

class Reminders:
    def GET(self):
        return render_app.Reminders()


class SaveReminder:
    def POST(self):
        data = web.input(EventName="", StartDate="", Interval="", IntervalType="", Comments="")
        if current_user() is None:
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
        result = reminder_obj.saveReminder(current_user()["UserId"], data=data)
        return result


class GetAllReminders:
    def GET(self):
        if current_user() is None:
            return ""
        reminder_obj = ReminderModel.Reminder()
        result_set = reminder_obj.get_all_reminders(userid=current_user()["UserId"])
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
        if current_user() is not None:
            result = book.getBooks(current_user()["UserId"])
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
        bookData = {"UserId": current_user()["UserId"], "BookName": data.BookName, "StartDate": dtStartDate,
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
        if current_user() is not None:
            # From 1 Jan last year, so the calendar can go back and a streak can cross New Year.
            start = datetime.datetime(today.year - 1, 1, 1)
            end = datetime.datetime.combine(today, datetime.time())
            health_class = HealthModel.Health()
            dates = health_class.get_exercise_dates(current_user()["UserId"], start, end)
            exercise_dates = sorted({d.strftime("%Y-%m-%d") for d in dates})
        pagedata = {"ExerciseDates": exercise_dates,
                    "Today": today.strftime("%Y-%m-%d"),
                    "RangeStart": "%d-01-01" % (today.year - 1)}
        return render_app.Health(pagedata)


class UpdateExerciseStatus:
    def POST(self):
        data = web.input(ExerciseDate="")
        # A logged-out save used to write a record with an empty UserId; a missing or bad date raised a 500.
        if current_user() is None:
            return "error"
        try:
            record_date = datetime.datetime.strptime(data.ExerciseDate, "%Y-%m-%d")
        except ValueError:
            return "error"
        if record_date.date() > date.today():
            return "error"

        health_class = HealthModel.Health()
        try:
            exercise_update_result = health_class.update_exercise_status(current_user()["UserId"], True, record_date)
            if exercise_update_result.acknowledged:
                return "success"
            else:
                return "error"
        except Exception:
            return "error"


def _read_kg(text):
    """A body weight to one decimal place, or None if it isn't a sensible one."""
    try:
        weight = round(float(text), 1)
    except ValueError:
        return None
    # A comparison with "nan" is False, so it's rejected here too.
    return weight if WeightModel.MIN_KG <= weight <= WeightModel.MAX_KG else None


def _read_day(text):
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


class GetWeight:
    def GET(self):
        if current_user() is None:
            return "error"
        web.header("Content-Type", "application/json")
        return json.dumps(WeightModel.Weight().get_overview(current_user()["UserId"]))


class SaveWeight:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Date="", Weight="")
        day, weight = _read_day(data.Date), _read_kg(data.Weight)
        if day is None or weight is None or day.year < 1900 or day > date.today():
            return "error"
        return "success" if WeightModel.Weight().save_weight(current_user()["UserId"], day, weight) else "error"


class DeleteWeight:
    def POST(self):
        if current_user() is None:
            return "error"
        day = _read_day(web.input(Date="").Date)
        if day is None:
            return "error"
        return "success" if WeightModel.Weight().delete_weight(current_user()["UserId"], day) else "error"


class SaveWeightGoal:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(TargetWeight="", TargetDate="")
        target = _read_kg(data.TargetWeight)
        target_date = _read_day(data.TargetDate) if data.TargetDate else None
        if target is None or (data.TargetDate and (target_date is None or target_date <= date.today())):
            return "error"
        saved = WeightModel.Weight().save_goal(current_user()["UserId"], target, target_date)
        return "success" if saved else "error"


class DeleteWeightGoal:
    def POST(self):
        if current_user() is None:
            return "error"
        return "success" if WeightModel.Weight().delete_goal(current_user()["UserId"]) else "error"


ILLNESS_MAX = 100


def _read_sickness(data):
    """The illness in a submitted form, or None if it isn't valid."""
    illness = " ".join(data.Illness.split())
    try:
        start = datetime.datetime.strptime(data.StartDate, "%Y-%m-%d")
        end = datetime.datetime.strptime(data.EndDate, "%Y-%m-%d") if data.EndDate else None
    except ValueError:
        return None
    last = end or start
    if start.year < 1900 or last < start or last.date() > date.today():
        return None
    if not illness or len(illness) > ILLNESS_MAX or data.Severity not in HealthModel.SEVERITIES:
        return None
    if data.AbleToWalk not in ("yes", "no") or data.Hospitalised not in ("yes", "no"):
        return None
    return {"Illness": illness, "StartDate": start, "EndDate": end, "Severity": data.Severity,
            "AbleToWalk": data.AbleToWalk == "yes", "Hospitalised": data.Hospitalised == "yes",
            "Notes": data.Notes.strip()}


class GetSickness:
    def GET(self):
        if current_user() is None:
            return "error"
        userid = current_user()["UserId"]
        overview = HealthModel.Sickness().get_overview(userid)
        exercise = {}
        for day in HealthModel.Health().get_exercise_dates(userid, datetime.datetime(1900, 1, 1),
                                                           datetime.datetime.combine(date.today(), datetime.time())):
            exercise[day.year] = exercise.get(day.year, 0) + 1
        web.header("Content-Type", "application/json")
        return json.dumps(dict(overview, exercise_per_year=exercise))


class SaveSickness:
    """Adds an illness, or changes an existing one when an Id is sent."""
    def POST(self):
        if current_user() is None:
            return "error"
        userid = current_user()["UserId"]
        data = web.input(Id="", Illness="", StartDate="", EndDate="", Severity="", AbleToWalk="",
                         Hospitalised="", Notes="")
        record = _read_sickness(data)
        if record is None:
            return "error"
        if data.Id:
            saved = HealthModel.Sickness().update_sickness(userid, data.Id, record)
        else:
            saved = HealthModel.Sickness().create_sickness(dict(record, UserId=userid))
        return "success" if saved else "error"


class DeleteSickness:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Id="")
        removed = HealthModel.Sickness().delete_sickness(current_user()["UserId"], data.Id)
        return "success" if removed else "error"


class Journal:
    def GET(self):
        journal_class = JournalModel.Journal()
        if current_user() is not None:
            userid = current_user()["UserId"]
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
        except Exception:
            encode_text = False
        journal_class = JournalModel.Journal()
        str_current_date = str(date.today())
        current_date = datetime.datetime.strptime(str_current_date, "%Y-%m-%d")
        journal_data = {"UserId": current_user()["UserId"],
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
        data = web.input()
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
        if current_user() is not None:
            valid = {m["value"] for m in MOODS}
            feelings = FeelingsModel.Feelings()
            # Every day up to today, so moods added for earlier days always show.
            end = datetime.datetime.combine(today, datetime.time())
            for rec in feelings.get_feelings(current_user()["UserId"], end_date=end):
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
        if current_user() is None or data.Feeling not in {m["value"] for m in MOODS}:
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
        result = feeling.updateFeeling({"UserId": current_user()["UserId"], "FeltDate": felt_date}, update)
        if result and result.acknowledged:
            return "success"
        else:
            return "error"


class Expenses:
    def GET(self):
        expense = ExpenseModel.Expense()
        settings = SettingsModel.Settings()

        if current_user() is None:
            userid = None
        else:
            userid = current_user()["UserId"]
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
        try:
            expense_date = datetime.datetime.strptime(strDate, "%Y-%m-%d")
        except ValueError:
            return "error"
        if not Common.is_plausible_expense_date(expense_date):
            return "error"
        amount = Common.parse_amount(data.get("Amount"))
        if amount is None:
            return "error"
        sendData = {"UserId": current_user()["UserId"],
                    "ExpenseDate": expense_date,
                    "Amount": amount,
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
        if current_user() is None:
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

        userid = current_user()["UserId"]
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
                if not Common.is_plausible_expense_date(row_expense_date):
                    failed_count += 1
                    errors.append("Row " + str(index) + ": ExpenseDate is out of range: " + str(row_expense_date.date()))
                    continue
                amount = Common.parse_amount(row["Amount"])
                if amount is None:
                    failed_count += 1
                    errors.append("Row " + str(index) + ": Amount is not a number")
                    continue
                send_data = {
                    "UserId": userid,
                    "ExpenseDate": row_expense_date,
                    "Amount": amount,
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
        if current_user() is None:
            userid = None
        else:
            userid = current_user()["UserId"]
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
        if current_user() is None:
            userid = None
        else:
            userid = current_user()["UserId"]
        return json.dumps(expense.get_all_expense_trend(userid))



def _expense_categories(userid):
    cursor = SettingsModel.Settings().get_settings(userid, "Expenses", "Category")
    return [document["Content"] for document in cursor] if cursor is not None else []


# Budgets can be looked at for any month since 2000, and set for this month or up to a year ahead.
BUDGET_MONTHS_AHEAD = 12


def _read_month(value):
    """(year, month) from "YYYY-MM", or None."""
    try:
        parsed = datetime.datetime.strptime(value, "%Y-%m")
    except ValueError:
        return None
    return parsed.year, parsed.month


class GetBudgets:
    def GET(self):
        if current_user() is None:
            return "error"
        today = date.today()
        data = web.input(Month=today.strftime("%Y-%m"))
        month = _read_month(data.Month)
        latest = BudgetModel.add_months(today.year, today.month, BUDGET_MONTHS_AHEAD)
        if month is None or not (2000, 1) <= month <= latest:
            return "error"
        userid = current_user()["UserId"]
        web.header("Content-Type", "application/json")
        return json.dumps(BudgetModel.get_overview(userid, month[0], month[1], _expense_categories(userid)))


class SaveBudgets:
    """POST Month ("YYYY-MM", this month or later) and Budgets, a JSON object
    {category: "whole number" or "" for no budget}. Sets them from that month on."""
    def POST(self):
        if current_user() is None:
            return "error"
        userid = current_user()["UserId"]
        today = date.today()
        data = web.input(Month="", Budgets="")
        month = _read_month(data.Month)
        latest = BudgetModel.add_months(today.year, today.month, BUDGET_MONTHS_AHEAD)
        if month is None or not (today.year, today.month) <= month <= latest:
            return "error"
        try:
            submitted = json.loads(data.Budgets)
        except ValueError:
            return "error"
        if not isinstance(submitted, dict) or not submitted:
            return "error"
        budget = BudgetModel.Budget()
        # A category removed from Settings can still have its budget cleared.
        allowed = set(_expense_categories(userid)) | {e["Category"] for e in budget.get_entries(userid)}
        amounts = {}
        for category, value in submitted.items():
            if not isinstance(value, str):
                return "error"
            value = value.strip()
            if category not in allowed:
                if value:
                    return "error"
                continue   # nothing to clear
            if value == "":
                amounts[category] = None
                continue
            if not value.isdigit() or int(value) > BudgetModel.BUDGET_MAX:
                return "error"
            amounts[category] = int(value)
        budget.set_budgets(userid, month[0], month[1], amounts)
        return "success"

def _savings_types(userid):
    SavingModel.add_default_types(userid)
    return [document["Content"] for document in
            SettingsModel.Settings().get_settings(userid, "Savings", "Type")]


class Savings:
    def GET(self):
        types = [] if current_user() is None else _savings_types(current_user()["UserId"])
        return render_app.Savings({"Types": types})


class SaveSaving:
    def POST(self):
        if current_user() is None:
            return "error"
        userid = current_user()["UserId"]
        data = web.input(SavingDate="", Amount="", Type="", Direction="deposit", Note="")
        try:
            saving_date = datetime.datetime.strptime(data.SavingDate, "%Y-%m-%d")
            amount = int(data.Amount)
        except ValueError:
            return "error"
        # Money can't have been saved or withdrawn on a day that hasn't come yet.
        if not Common.is_plausible_expense_date(saving_date) or saving_date.date() > date.today():
            return "error"
        if amount <= 0 or data.Direction not in ("deposit", "withdrawal"):
            return "error"
        if data.Type not in _savings_types(userid):
            return "error"
        result = SavingModel.Saving().create_saving({
            "UserId": userid,
            "SavingDate": saving_date,
            "Type": data.Type,
            "Amount": amount if data.Direction == "deposit" else -amount,
            "Note": data.Note.strip()})
        return "success" if result.acknowledged else "error"


class DeleteSaving:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Id="")
        removed = SavingModel.Saving().delete_saving(current_user()["UserId"], data.Id)
        return "success" if removed else "error"


class GetSavings:
    def GET(self):
        if current_user() is None:
            return "error"
        web.header("Content-Type", "application/json")
        return json.dumps(SavingModel.Saving().get_overview(current_user()["UserId"]))



def _income_sources(userid):
    IncomeModel.add_default_sources(userid)
    return [document["Content"] for document in
            SettingsModel.Settings().get_settings(userid, "Income", "Source")]


class IncomePage:
    def GET(self):
        sources = [] if current_user() is None else _income_sources(current_user()["UserId"])
        return render_app.Income({"Sources": sources})


class SaveIncome:
    def POST(self):
        if current_user() is None:
            return "error"
        userid = current_user()["UserId"]
        data = web.input(IncomeDate="", Amount="", Source="", Note="")
        try:
            income_date = datetime.datetime.strptime(data.IncomeDate, "%Y-%m-%d")
            amount = int(data.Amount)
        except ValueError:
            return "error"
        # Like savings: only money that has already come in.
        if not Common.is_plausible_expense_date(income_date) or income_date.date() > date.today():
            return "error"
        if amount <= 0 or data.Source not in _income_sources(userid):
            return "error"
        result = IncomeModel.Income().create_income({
            "UserId": userid,
            "IncomeDate": income_date,
            "Source": data.Source,
            "Amount": amount,
            "Note": data.Note.strip()})
        return "success" if result.acknowledged else "error"


class DeleteIncome:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Id="")
        removed = IncomeModel.Income().delete_income(current_user()["UserId"], data.Id)
        return "success" if removed else "error"


class GetIncome:
    def GET(self):
        if current_user() is None:
            return "error"
        web.header("Content-Type", "application/json")
        return json.dumps(IncomeModel.Income().get_overview(current_user()["UserId"]))


class CashFlow:
    def GET(self):
        return render_app.CashFlow({})


class GetCashFlow:
    def GET(self):
        if current_user() is None:
            return "error"
        web.header("Content-Type", "application/json")
        return json.dumps(CashFlowModel.get_cash_flow(current_user()["UserId"]))

PLACE_NAME_MAX = 100
# Places are a lifetime record, so visits can go back much further than expenses.
EARLIEST_VISIT_DATE = datetime.datetime(1900, 1, 1)


def _read_visit(data, date_optional=False):
    """The visit in a submitted form, or None if it isn't valid.

    With date_optional, a visit with neither date is one whose date isn't known.
    """
    if date_optional and not data.FromDate and not data.ToDate:
        if data.Type not in PlaceModel.VISIT_TYPES:
            return None
        return {"Type": data.Type, "FromDate": None, "ToDate": None}
    try:
        from_date = datetime.datetime.strptime(data.FromDate, "%Y-%m-%d")
        to_date = datetime.datetime.strptime(data.ToDate, "%Y-%m-%d") if data.ToDate else None
    except ValueError:
        return None
    if data.Type not in PlaceModel.VISIT_TYPES:
        return None
    if to_date is None and data.Type not in PlaceModel.ONGOING_TYPES:
        to_date = from_date
    last = to_date or from_date
    if from_date < EARLIEST_VISIT_DATE or last < from_date or last.date() > date.today():
        return None
    return {"Type": data.Type, "FromDate": from_date, "ToDate": to_date}


def _read_place(data):
    """The place details in a submitted form, or None if they aren't valid."""
    name = " ".join(data.Name.split())
    country = " ".join(data.Country.split())
    try:
        latitude, longitude = float(data.Latitude), float(data.Longitude)
    except ValueError:
        return None
    # A comparison with "nan" is False, so it's rejected here too.
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return None
    if not name or len(name) > PLACE_NAME_MAX or len(country) > PLACE_NAME_MAX:
        return None
    return {"Name": name, "Country": country, "Latitude": latitude, "Longitude": longitude,
            "Notes": data.Notes.strip()}


class Places:
    def GET(self):
        return render_app.Places({})


class GetPlaces:
    def GET(self):
        if current_user() is None:
            return "error"
        web.header("Content-Type", "application/json")
        return json.dumps(PlaceModel.Place().get_places(current_user()["UserId"]))


class SavePlace:
    """Adds a place, or changes the details of an existing one when an Id is sent."""
    def POST(self):
        if current_user() is None:
            return "error"
        userid = current_user()["UserId"]
        data = web.input(Id="", Name="", Country="", Latitude="", Longitude="", Notes="",
                         Status="wishlist", Type="", FromDate="", ToDate="")
        details = _read_place(data)
        if details is None:
            return "error"
        if data.Id:
            return "success" if PlaceModel.Place().update_place(userid, data.Id, details) else "error"
        visit = None
        if data.Status == "visited":
            visit = _read_visit(data, date_optional=True)
            if visit is None:
                return "error"
        elif data.Status != "wishlist":
            return "error"
        return "success" if PlaceModel.Place().create_place(dict(details, UserId=userid), visit) else "error"


class SaveVisit:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(PlaceId="", Type="", FromDate="", ToDate="")
        visit = _read_visit(data)
        if visit is None:
            return "error"
        added = PlaceModel.Place().add_visit(current_user()["UserId"], data.PlaceId, visit)
        return "success" if added else "error"


class DeleteVisit:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(PlaceId="", VisitId="")
        removed = PlaceModel.Place().delete_visit(current_user()["UserId"], data.PlaceId, data.VisitId)
        return "success" if removed else "error"


class DeletePlace:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Id="")
        removed = PlaceModel.Place().delete_place(current_user()["UserId"], data.Id)
        return "success" if removed else "error"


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

        insert_data = {"UserId": current_user()["UserId"],
                       "MovieName": data["MovieName"],
                       "MovieType": data["Type"],
                       "Language": data["Language"],
                       "WatchDate": datetime.datetime.strptime(watch_date, "%Y-%m-%d"),
                       "Comments": data["Comments"],
                       "Watched": already_watched
                       }
        # Optional, and only a watched movie can be rated.
        rating = data.get("Rating", "")
        if already_watched and rating:
            if rating not in MoviesModel.RATINGS:
                return "error"
            insert_data["Rating"] = rating
        # Also optional, and only for a watched movie.
        watched_in = data.get("WatchedIn", "")
        if already_watched and watched_in:
            if watched_in not in MoviesModel.WATCHED_IN:
                return "error"
            insert_data["WatchedIn"] = watched_in
        # print(insert_data)
        result = movie.insert_one_movie(insert_data)
        return result


class UpdateMovie:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Id="", MovieName="", Type="", Language="", WatchDate="", Comments="", Rating="",
                         WatchedIn="")
        watched = "watched" in data
        rating = data.Rating if watched else ""
        watched_in = data.WatchedIn if watched else ""
        try:
            watch_date = datetime.datetime.strptime(data.WatchDate, "%Y-%m-%d")
        except ValueError:
            return "error"
        if not data.MovieName.strip() or (rating and rating not in MoviesModel.RATINGS):
            return "error"
        if watched_in and watched_in not in MoviesModel.WATCHED_IN:
            return "error"
        fields = {"MovieName": data.MovieName, "MovieType": data.Type, "Language": data.Language,
                  "WatchDate": watch_date, "Comments": data.Comments, "Watched": watched}
        if rating:
            fields["Rating"] = rating
        if watched_in:
            fields["WatchedIn"] = watched_in
        saved = MoviesModel.Movies().update_movie(current_user()["UserId"], data.Id, fields)
        return "success" if saved else "error"


class DeleteMovie:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Id="")
        deleted = MoviesModel.Movies().delete_movie(current_user()["UserId"], data.Id)
        return "success" if deleted else "error"


class RateMovie:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Id="", Rating="")
        saved = MoviesModel.Movies().set_rating(current_user()["UserId"], data.Id, data.Rating)
        return "success" if saved else "error"


class ViewAllMovies:
    def GET(self):
        movie = MoviesModel.Movies()
        if current_user() is None:
            return
        movies_data = movie.get_movies(userid=current_user()["UserId"])

        movie_record_list = []

        if movies_data:
            for item in movies_data:
                movie_dict = item
                movie_dict['Id'] = str(movie_dict.pop('_id'))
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
        if current_user() is None:
            return
        movies_data = movie.get_movies_to_watch(userid=current_user()["UserId"])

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


# The lists the Settings page can edit: (Module, Attribute) -> labels shown on the page.
# Anything else is rejected by /addsetting and /deletesetting.
def _medical_types(userid):
    MedicalModel.add_default_types(userid)
    return [document["Content"] for document in
            SettingsModel.Settings().get_settings(userid, "Medical", "Type")]


MEDICAL_TEXT_MAX = 100
MEDICAL_EXPENSE_CATEGORY = "Medicine"


def _read_medical(data, userid, old):
    """(record fields, None) for a submitted form, or (None, what's wrong with it)."""
    text = {name: " ".join(data[name].split()) for name in ("Title", "Doctor", "Hospital")}
    if not text["Title"] or any(len(value) > MEDICAL_TEXT_MAX for value in text.values()):
        return None, "Enter a title of up to 100 characters."
    day = _read_day(data.RecordDate)
    if day is None or day.year < 1900 or day > date.today():
        return None, "Choose a date up to today."
    # A type removed in Settings stays valid on records that already have it.
    if data.Type not in _medical_types(userid) and not (old and old["Type"] == data.Type):
        return None, "Choose a type from the list."
    if data.SicknessId and data.SicknessId not in {r["_id"] for r in
                                                   HealthModel.Sickness().get_overview(userid)["records"]}:
        return None, "That illness isn't in your sickness log."
    amount = None
    if data.BillAmount.strip():
        amount = Common.parse_amount(data.BillAmount)
        if amount is None or not 0 < amount <= 100_000_000:
            return None, "Enter a bill amount above zero."
    next_visit = None
    if data.NextVisitDate:
        next_visit = _read_day(data.NextVisitDate)
        unchanged = old and old["NextVisitDate"] and old["NextVisitDate"].date() == next_visit
        if next_visit is None or next_visit <= day or (not unchanged and next_visit <= date.today()):
            return None, "The next visit date must be in the future."
    if data.AddExpense and (amount is None or not Common.is_plausible_expense_date(
            datetime.datetime.combine(day, datetime.time()))):
        return None, "To add it to Expenses, enter a bill amount and a date from 2000."
    if data.Remind and (next_visit is None or next_visit <= date.today()):
        return None, "To get a reminder, choose a next visit date in the future."
    at_midnight = WeightModel.as_date_time
    return dict(text, RecordDate=at_midnight(day), Type=data.Type, SicknessId=data.SicknessId,
                Notes=data.Notes.strip(), BillAmount=amount,
                NextVisitDate=at_midnight(next_visit) if next_visit else None), None


class MedicalPage:
    def GET(self):
        types, illnesses = [], []
        if current_user() is not None:
            userid = current_user()["UserId"]
            types = _medical_types(userid)
            illnesses = HealthModel.Sickness().get_overview(userid)["records"]
        return render_app.Medical({"Types": types, "Illnesses": illnesses,
                                   "Today": date.today().isoformat(), "Labels": MedicalModel.LABELS})


class GetMedical:
    def GET(self):
        if current_user() is None:
            return "error"
        web.header("Content-Type", "application/json")
        return json.dumps(MedicalModel.Medical().get_overview(current_user()["UserId"]))


class SaveMedical:
    """Adds a record, or changes one when an Id is sent. Answers with JSON: "status", and
    either the record's "id" or a "message"."""
    def POST(self):
        web.header("Content-Type", "application/json")
        if current_user() is None:
            return json.dumps({"status": "error", "message": "Log in first."})
        userid = current_user()["UserId"]
        data = web.input(Id="", RecordDate="", Type="", Title="", Doctor="", Hospital="", SicknessId="",
                         Notes="", BillAmount="", NextVisitDate="", AddExpense="", Remind="")
        medical = MedicalModel.Medical()
        old = medical.get_record(userid, data.Id) if data.Id else None
        if data.Id and old is None:
            return json.dumps({"status": "error", "message": "That record wasn't found."})
        record, problem = _read_medical(data, userid, old)
        if record is None:
            return json.dumps({"status": "error", "message": problem})

        # A bill goes to Expenses, and a visit to Reminders, only once per record.
        in_expenses = bool(old and old["InExpenses"])
        reminder_set = bool(old and old["ReminderSet"])
        if data.AddExpense and not in_expenses:
            SettingsModel.Settings().add_setting(userid, "Expenses", "Category", MEDICAL_EXPENSE_CATEGORY)
            ExpenseModel.Expense().createExpense({
                "UserId": userid, "ExpenseDate": record["RecordDate"], "Amount": record["BillAmount"],
                "Category": MEDICAL_EXPENSE_CATEGORY, "Description": record["Title"]})
            in_expenses = True
        if data.Remind and not reminder_set:
            days = (record["NextVisitDate"] - record["RecordDate"]).days
            ReminderModel.Reminder().saveReminder(userid, {
                "EventName": "Visit: " + record["Title"], "StartDate": record["RecordDate"].strftime("%Y-%m-%d"),
                "Interval": str(days), "IntervalType": "Days", "Comments": record["Doctor"]})
            reminder_set = True
        record.update(InExpenses=in_expenses, ReminderSet=reminder_set)

        if old:
            medical.update_record(userid, data.Id, record)
            record_id = data.Id
        else:
            record_id = medical.create_record(dict(record, UserId=userid))
        return json.dumps({"status": "success", "id": record_id})


class DeleteMedical:
    def POST(self):
        if current_user() is None:
            return "error"
        removed = MedicalModel.Medical().delete_record(current_user()["UserId"], web.input(Id="").Id)
        return "success" if removed else "error"


class UploadMedicalFile:
    """One attachment per request. Answers with JSON like SaveMedical."""
    def POST(self):
        web.header("Content-Type", "application/json")

        def failed(message):
            return json.dumps({"status": "error", "message": message})

        if current_user() is None:
            return failed("Log in first.")
        # Turned away before reading, so a huge upload isn't pulled into memory.
        if int(web.ctx.env.get("CONTENT_LENGTH") or 0) > MedicalModel.MAX_FILE_BYTES + 100_000:
            return failed("Each file can be up to 10 MB.")
        form = web.input(RecordId="", Label="Other", upload={})
        upload = form.upload
        if not getattr(upload, "filename", None) or form.Label not in MedicalModel.LABELS:
            return failed("Choose a file.")
        try:
            saved = MedicalModel.Medical().add_file(current_user()["UserId"], form.RecordId, upload.filename,
                                                    form.Label, upload.file.read())
        except MedicalModel.FileRejected as error:
            return failed(str(error))
        return json.dumps({"status": "success"}) if saved else failed("That record wasn't found.")


class MedicalFile:
    """Shows one of the user's attachments, or downloads it with ?download=1."""
    def GET(self):
        data = web.input(id="", download="")
        row = None
        if current_user() is not None:
            row = MedicalModel.Medical().get_file(current_user()["UserId"], data.id)
        if row is None:
            raise web.notfound()
        kind = "attachment" if data.download else "inline"
        web.header("Content-Type", row["ContentType"])
        web.header("Content-Disposition", "%s; filename*=UTF-8''%s" % (kind, quote(row["Name"], safe="")))
        web.header("X-Content-Type-Options", "nosniff")
        web.header("Cache-Control", "private, no-store")
        return bytes(row["Data"])


class DeleteMedicalFile:
    def POST(self):
        if current_user() is None:
            return "error"
        removed = MedicalModel.Medical().delete_file(current_user()["UserId"], web.input(Id="").Id)
        return "success" if removed else "error"


RESTORE_MAX_BYTES = 500 * 1024 * 1024
# What the restore preview calls each collection. Lists (Settings) aren't counted there.
BACKUP_NAMES = {"Books": "Books", "Budgets": "Budget changes", "Expense": "Expenses", "Feelings": "Moods",
                "Health": "Exercise days", "Income": "Income entries", "Journal": "Journal notes",
                "Learnings": "Learnings", "MedicalFiles": "Medical attachments",
                "MedicalRecords": "Medical records", "Movies": "Movies", "Places": "Places",
                "Reminders": "Reminders", "Savings": "Savings entries", "Sickness": "Illnesses",
                "Weight": "Weight readings", "WeightGoals": "Weight goal"}


class DownloadBackup:
    """A POST, since it records when the last backup was made."""
    def POST(self):
        if current_user() is None:
            return "error"
        userid = current_user()["UserId"]
        backup = BackupModel.Backup()
        content = backup.create(userid)
        backup.record_backup(userid)
        name = "trackiteasy-%s-%s.zip" % (re.sub(r"[^A-Za-z0-9_-]", "_", userid), date.today().isoformat())
        web.header("Content-Type", "application/zip")
        web.header("Content-Disposition", 'attachment; filename="%s"' % name)
        web.header("Cache-Control", "private, no-store")
        return content


def _read_backup():
    """(manifest, data) from the uploaded file. Raises BackupModel.BadBackup."""
    if current_user() is None:
        raise BackupModel.BadBackup("Log in first.")
    if int(web.ctx.env.get("CONTENT_LENGTH") or 0) > RESTORE_MAX_BYTES:
        raise BackupModel.BadBackup("That backup is too large to restore.")
    upload = web.input(backup={}).backup
    if not getattr(upload, "filename", None):
        raise BackupModel.BadBackup("Choose a backup file.")
    return BackupModel.Backup.read(upload.file)


class RestorePreview:
    def POST(self):
        web.header("Content-Type", "application/json")
        try:
            manifest, _ = _read_backup()
        except BackupModel.BadBackup as error:
            return json.dumps({"status": "error", "message": str(error)})
        contents = [[label, manifest["counts"][name]] for name, label in BACKUP_NAMES.items()
                    if manifest["counts"].get(name)]
        return json.dumps({"status": "success", "user": manifest["user"], "created": manifest["created"],
                           "contents": contents})


class RestoreBackup:
    def POST(self):
        web.header("Content-Type", "application/json")
        try:
            _, data = _read_backup()
        except BackupModel.BadBackup as error:
            return json.dumps({"status": "error", "message": str(error)})
        BackupModel.Backup().restore(current_user()["UserId"], data)
        return json.dumps({"status": "success"})


SETTING_LISTS = [
    {"module": "Medical", "attribute": "Type", "title": "Medical record types",
     "hint": "Shown in the type drop-down on the Medical records page.", "icon": "bi-clipboard2-pulse",
     "placeholder": "e.g. Physiotherapy"},
    {"module": "Income", "attribute": "Source", "title": "Income sources",
     "hint": "Shown in the source drop-down on the Income page.", "icon": "bi-cash-coin",
     "placeholder": "e.g. Dividend"},
    {"module": "Savings", "attribute": "Type", "title": "Savings types",
     "hint": "Shown in the type drop-down on the Savings page.", "icon": "bi-piggy-bank",
     "placeholder": "e.g. Recurring Deposit"},
    {"module": "Expenses", "attribute": "Category", "title": "Expense categories",
     "hint": "Shown in the category drop-down on the Expenses page.", "icon": "bi-wallet2",
     "placeholder": "e.g. Groceries"},
    {"module": "Movies", "attribute": "Type", "title": "Movie types",
     "hint": "Shown in the type drop-down when you add a movie.", "icon": "bi-film",
     "placeholder": "e.g. Thriller"},
    {"module": "Movies", "attribute": "Language", "title": "Movie languages",
     "hint": "Shown in the language drop-down when you add a movie.", "icon": "bi-translate",
     "placeholder": "e.g. Tamil"},
]
SETTING_VALUE_MAX = 40


def _is_setting_list(module, attribute):
    return any(item["module"] == module and item["attribute"] == attribute for item in SETTING_LISTS)


class SettingsPage:
    def GET(self):
        if current_user() is None:
            return render_app.Settings([], None, "", False)
        userid = current_user()["UserId"]
        SavingModel.add_default_types(userid)
        IncomeModel.add_default_sources(userid)
        MedicalModel.add_default_types(userid)
        settings = SettingsModel.Settings()
        lists = []
        for item in SETTING_LISTS:
            cursor = settings.get_settings(userid, item["module"], item["attribute"])
            values = [document["Content"] for document in cursor] if cursor is not None else []
            if cursor is not None:
                cursor.close()
            lists.append(dict(item, values=values))
        key = ServerConfigModel.ServerConfig().get(ServerConfigModel.TMDB_KEY)
        # Only the last four characters ever reach the page.
        return render_app.Settings(lists, BackupModel.Backup().last_backup(userid), key[-4:] if key else "",
                                   RecommendationModel.Recommendations().is_on(userid))


class AddSetting:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Module="", Attribute="", Content="")
        content = " ".join(data.Content.split())
        if not _is_setting_list(data.Module, data.Attribute):
            return "error"
        if not content or len(content) > SETTING_VALUE_MAX:
            return "error"
        return SettingsModel.Settings().add_setting(current_user()["UserId"],
                                                    data.Module, data.Attribute, content)


class DeleteSetting:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(Module="", Attribute="", Content="")
        if not _is_setting_list(data.Module, data.Attribute):
            return "error"
        removed = SettingsModel.Settings().delete_setting(current_user()["UserId"],
                                                          data.Module, data.Attribute, data.Content)
        return "success" if removed else "error"


# The TMDB key is one per server, and any logged-in user may change it.
class SaveTmdbKey:
    def POST(self):
        if current_user() is None:
            return "error"
        key = web.input(Key="").Key.strip()
        if not Tmdb.KEY_PATTERN.match(key):
            return "error"
        saved = ServerConfigModel.ServerConfig().set(ServerConfigModel.TMDB_KEY, key)
        return "success" if saved else "error"


class TestTmdbKey:
    def POST(self):
        if current_user() is None:
            return "error"
        key = ServerConfigModel.ServerConfig().get(ServerConfigModel.TMDB_KEY)
        return Tmdb.check_key(key) if key else "error"


class DeleteTmdbKey:
    def POST(self):
        if current_user() is None:
            return "error"
        removed = ServerConfigModel.ServerConfig().delete(ServerConfigModel.TMDB_KEY)
        return "success" if removed else "error"


class SaveRecommendationSetting:
    def POST(self):
        if current_user() is None:
            return "error"
        enabled = web.input(Enabled="").Enabled
        if enabled not in ("on", "off"):
            return "error"
        RecommendationModel.Recommendations().set_on(current_user()["UserId"], enabled == "on")
        return "success"


# A POST, because it can call TMDB and saves what comes back.
class GetRecommendations:
    def POST(self):
        if current_user() is None:
            return "error"
        result = RecommendationModel.Recommendations().get(current_user()["UserId"])
        result["hasKey"] = bool(ServerConfigModel.ServerConfig().get(ServerConfigModel.TMDB_KEY))
        web.header("Content-Type", "application/json")
        return json.dumps(result)


class RecommendationAction:
    def POST(self):
        if current_user() is None:
            return "error"
        data = web.input(TmdbId="", Action="")
        done = RecommendationModel.Recommendations().act(current_user()["UserId"], data.TmdbId, data.Action)
        return "success" if done else "error"


def server_address(argv):
    """"host:port" from "[port] [--network]". Only this computer can connect unless --network
    is given: the app uses plain HTTP, and it holds private records."""
    ports = [arg for arg in argv if arg != "--network"]
    host = "0.0.0.0" if "--network" in argv else "127.0.0.1"
    return "%s:%d" % (host, int(ports[0]) if ports else 8080)


if __name__ == "__main__":
    sys.argv[1:] = [server_address(sys.argv[1:])]   # web.py reads the address from here
    app.run()
