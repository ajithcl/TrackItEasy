"""Fills the demo account "John" with ten years of made-up data, ending today.

    venv/bin/python scripts/seed_demo_data.py                     # back up John's data, then replace it
    venv/bin/python scripts/seed_demo_data.py --restore <backup>  # put a backup back

Only documents with UserId "John" are touched. Settings values are added, never removed,
and the password isn't changed. Before anything is deleted it's copied to a new database.
"""
import datetime as dt
import random
import sys
from pathlib import Path

from bson import ObjectId
from dateutil.relativedelta import relativedelta
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Models import BookModel, BudgetModel, ExpenseModel, FeelingsModel, HealthModel  # noqa: E402
from Models import IncomeModel, JournalModel, LearningsModel, MedicalModel, MoviesModel, PlaceModel  # noqa: E402
from Models import ReminderModel, SavingModel, SettingsModel, WeightModel  # noqa: E402

USER = "John"
TODAY = dt.datetime.combine(dt.date.today(), dt.time())
START = dt.datetime(TODAY.year - 9, 1, 1)
DAYS = [START + dt.timedelta(n) for n in range((TODAY - START).days + 1)]
rng = random.Random(2026)


def collections():
    return {"Books": BookModel.Book().books,
            "Expense": ExpenseModel.Expense().expensedata,
            "Feelings": FeelingsModel.Feelings().feelings,
            "Health": HealthModel.Health().HealthCollection,
            "Journal": JournalModel.Journal().journal_table,
            "Learnings": LearningsModel.Learning().learning,
            "Movies": MoviesModel.Movies().movies,
            "Reminders": ReminderModel.Reminder().reminders_collection,
            "Income": IncomeModel.Income().income,
            "Budgets": BudgetModel.Budget().budgets,
            "Savings": SavingModel.Saving().savings,
            "Places": PlaceModel.Place().places,
            "Sickness": HealthModel.Sickness().sickness,
            "Weight": WeightModel.Weight().weights,
            "WeightGoals": WeightModel.Weight().goals,
            "MedicalRecords": MedicalModel.Medical().records,
            "MedicalFiles": MedicalModel.Medical().files}


def months():
    day = START
    while day <= TODAY:
        yield day
        day += relativedelta(months=1)


def growth(day):
    """Prices and salary rise about 7% a year."""
    return 1.07 ** (day.year - START.year)


# ---------------------------------------------------------------- expenses
CATEGORIES = ["Others", "Studies", "Food", "Water", "Dress", "Rent", "Tax", "Groceries", "Vegetables",
              "Fuel", "Electricity", "Internet", "Mobile recharge", "Medicine", "Travel", "Entertainment",
              "OutsideFood", "Gym", "Family", "Gadgets"]


def expenses():
    rows = []

    def add(day, category, low, high, text):
        if day <= TODAY:
            amount = int(round(rng.uniform(low, high) * growth(day), -1))
            rows.append({"UserId": USER, "ExpenseDate": day, "Amount": amount,
                         "Category": category, "Description": text})

    for m in months():
        add(m, "Rent", 12000, 12000, "House rent")
        add(m.replace(day=3), "Internet", 700, 700, "Broadband bill")
        add(m.replace(day=5), "Electricity", 900 if m.month not in (4, 5) else 1600, 1900, "Electricity bill")
        add(m.replace(day=6), "Mobile recharge", 300, 300, "Mobile plan")
        add(m.replace(day=2), "Gym", 900, 900, "Gym fee")
        add(m.replace(day=10), "Family", 4000, 6000, "Sent home to parents")
        if m.month == 3:
            add(m.replace(day=20), "Tax", 9000, 14000, "Income tax balance")
        if m.month in (5, 8):
            add(m.replace(day=14), "Travel", 8000, 18000, "Holiday trip")
        if m.month == 6:
            add(m.replace(day=8), "Studies", 3000, 8000, "Online course")
        if m.month in (4, 10):
            add(m.replace(day=12), "Dress", 2500, 6000, "Festival shopping")
        if m.month == 11 and m.year % 2:
            add(m.replace(day=9), "Gadgets", 9000, 24000, rng.choice(["New phone", "Headphones", "Tablet"]))

    for day in DAYS:
        add(day, "Food", 80, 250, rng.choice(["Lunch", "Breakfast", "Snacks and tea", "Office canteen"]))
        if day.weekday() == 5:
            add(day, "Groceries", 900, 1900, "Weekly groceries")
            add(day, "Vegetables", 200, 500, "Vegetables and fruit")
        if day.weekday() in (1, 4):
            add(day, "Water", 40, 90, "Water can")
        if day.weekday() == 0:
            add(day, "Fuel", 500, 900, "Petrol")
        if day.weekday() == 6 and rng.random() < .7:
            add(day, "OutsideFood", 350, 1100, "Dinner out")
        if rng.random() < .035:
            add(day, "Entertainment", 200, 900, rng.choice(["Movie tickets", "Bowling", "Concert", "Museum"]))
        if rng.random() < .025:
            add(day, "Medicine", 150, 1200, "Pharmacy")
        if rng.random() < .02:
            add(day, "Others", 200, 1500, rng.choice(["Gift for a friend", "Home repair", "Stationery"]))
    return rows


# ---------------------------------------------------------------- feelings and health
MOOD_NOTES = {"great": ["Finished a big task at work.", "Lovely evening with friends.", "Ran my best time yet."],
              "good": ["Productive day.", "Cooked something new.", "Long call with home."],
              "okay": ["Ordinary day.", "Bit busy, nothing special.", "Rain all day."],
              "low": ["Slept badly.", "Missed home.", "Deadline pressure."],
              "bad": ["Down with a fever.", "Rough day at work."]}


def feelings():
    rows = []
    for day in DAYS:
        mood = rng.choices(list(MOOD_NOTES), weights=[20, 42, 25, 10, 3])[0]
        row = {"UserId": USER, "FeltDate": day, "Feelings": mood}
        if rng.random() < .3 or day == TODAY:
            row["Note"] = rng.choice(MOOD_NOTES[mood])
        rows.append(row)
    return rows


def health():
    rows = []
    for day in DAYS:
        chance = min(.55 + .03 * (day.year - START.year), .85) if day.weekday() != 6 else .2
        # The last twelve days are all logged, so the current streak looks good.
        if rng.random() < chance or (TODAY - day).days < 12:
            rows.append({"UserId": USER, "RecordDate": day, "ExerciseStatus": True})
    return rows


# ---------------------------------------------------------------- books
BOOKS = """Wings of Fire|A. P. J. Abdul Kalam|Biography
The Alchemist|Paulo Coelho|Motivation
Sapiens|Yuval Noah Harari|History
Homo Deus|Yuval Noah Harari|History
Atomic Habits|James Clear|Self-improvement
Deep Work|Cal Newport|Productivity
Thinking, Fast and Slow|Daniel Kahneman|Psychology
The Psychology of Money|Morgan Housel|Finance
Rich Dad Poor Dad|Robert Kiyosaki|Finance
The Intelligent Investor|Benjamin Graham|Finance
Ikigai|Hector Garcia and Francesc Miralles|Motivation
The 7 Habits of Highly Effective People|Stephen Covey|Self-improvement
Man's Search for Meaning|Viktor Frankl|Psychology
The Power of Habit|Charles Duhigg|Psychology
Zero to One|Peter Thiel|Business
The Lean Startup|Eric Ries|Business
Start with Why|Simon Sinek|Business
Good to Great|Jim Collins|Business
Clean Code|Robert C. Martin|Programming
The Pragmatic Programmer|Andrew Hunt and David Thomas|Programming
Designing Data-Intensive Applications|Martin Kleppmann|Programming
Refactoring|Martin Fowler|Programming
The Mythical Man-Month|Fred Brooks|Programming
A Brief History of Time|Stephen Hawking|Science
Cosmos|Carl Sagan|Science
The Selfish Gene|Richard Dawkins|Science
The Gene|Siddhartha Mukherjee|Science
Why We Sleep|Matthew Walker|Health
To Kill a Mockingbird|Harper Lee|Fiction
1984|George Orwell|Fiction
Animal Farm|George Orwell|Fiction
The Great Gatsby|F. Scott Fitzgerald|Fiction
Pride and Prejudice|Jane Austen|Fiction
The Hobbit|J. R. R. Tolkien|Fantasy
The Fellowship of the Ring|J. R. R. Tolkien|Fantasy
The Two Towers|J. R. R. Tolkien|Fantasy
The Return of the King|J. R. R. Tolkien|Fantasy
Dune|Frank Herbert|Science fiction
The Martian|Andy Weir|Science fiction
Project Hail Mary|Andy Weir|Science fiction
The White Tiger|Aravind Adiga|Fiction
The God of Small Things|Arundhati Roy|Fiction
Malgudi Days|R. K. Narayan|Fiction
The Guide|R. K. Narayan|Fiction
Train to Pakistan|Khushwant Singh|Fiction
The Discovery of India|Jawaharlal Nehru|History
The Story of My Experiments with Truth|M. K. Gandhi|Biography
Steve Jobs|Walter Isaacson|Biography
Einstein|Walter Isaacson|Biography
Shoe Dog|Phil Knight|Biography
Becoming|Michelle Obama|Biography
Educated|Tara Westover|Biography
The Monk Who Sold His Ferrari|Robin Sharma|Motivation
Grit|Angela Duckworth|Psychology
Outliers|Malcolm Gladwell|Psychology
Factfulness|Hans Rosling|Society
Quiet|Susan Cain|Psychology
Range|David Epstein|Self-improvement"""
PUBLISHED_LATE = {"Atomic Habits": 2019, "The Psychology of Money": 2020, "Becoming": 2019, "Educated": 2018,
                  "Project Hail Mary": 2021, "Range": 2019, "Factfulness": 2018, "Why We Sleep": 2018}


def books():
    titles = [line.split("|") for line in BOOKS.splitlines()]
    rng.shuffle(titles)
    reading = [t for t in titles if t[0] not in PUBLISHED_LATE][:2]
    finished = [t for t in titles if t not in reading]
    rows = []
    open_end = dt.datetime(9999, 12, 31)
    day = START + dt.timedelta(3)
    step = (TODAY - day).days // len(finished)
    for n, (name, author, topic) in enumerate(finished):
        start = max(day + dt.timedelta(n * step), dt.datetime(PUBLISHED_LATE.get(name, START.year), 1, 5))
        end = min(start + dt.timedelta(rng.randint(14, step + 10)), TODAY - dt.timedelta(1))
        rows.append({"UserId": USER, "BookName": name, "Author": author, "StartDate": start, "EndDate": end,
                     "RelatedTo": topic, "PrivateInfo": False,
                     "Comments": rng.choice(["Loved it.", "Worth a second read.", "Slow start, strong finish.",
                                             "Took plenty of notes.", "Recommended to the team."])})
    for n, (name, author, topic) in enumerate(reading):
        rows.append({"UserId": USER, "BookName": name, "Author": author, "PrivateInfo": False,
                     "StartDate": TODAY - dt.timedelta(8 + 15 * n), "EndDate": open_end,
                     "RelatedTo": topic, "Comments": "Reading a chapter each night."})
    return rows


# ---------------------------------------------------------------- movies
# title, year released, type, language
MOVIES = """Inception,2010,SciFi,English;Interstellar,2014,SciFi,English;The Matrix,1999,SciFi,English
Arrival,2016,SciFi,English;Blade Runner 2049,2017,SciFi,English;Dune,2021,SciFi,English;The Martian,2015,SciFi,English
The Dark Knight,2008,Action,English;Mad Max: Fury Road,2015,Action,English;Top Gun: Maverick,2022,Action,English
Avengers: Endgame,2019,Action,English;John Wick,2014,Action,English;Gladiator,2000,Action,English
Baahubali 2,2017,Action,Telugu;RRR,2022,Action,Telugu;Pushpa,2021,Action,Telugu;Vikram,2022,Action,Tamil
Kaithi,2019,Thriller,Tamil;Ratsasan,2018,Thriller,Tamil;Jailer,2023,Action,Tamil;Jawan,2023,Action,Hindi
Drishyam,2013,Thriller,Malayalam;Anjaam Pathiraa,2020,Thriller,Malayalam;Andhadhun,2018,Thriller,Hindi
Parasite,2019,Thriller,Others;Gone Girl,2014,Thriller,English;Se7en,1995,Thriller,English
The Shawshank Redemption,1994,Drama,English;Forrest Gump,1994,Drama,English;Oppenheimer,2023,Drama,English
12th Fail,2023,Drama,Hindi;Dangal,2016,Drama,Hindi;Taare Zameen Par,2007,Drama,Hindi;Super Deluxe,2019,Drama,Tamil
Jai Bhim,2021,Drama,Tamil;Soorarai Pottru,2020,Drama,Tamil;Kumbalangi Nights,2019,Drama,Malayalam
3 Idiots,2009,Comedy,Hindi;Stree,2018,Horror,Hindi;Hera Pheri,2000,Comedy,Hindi;Premalu,2024,Comedy,Malayalam
Aavesham,2024,Comedy,Malayalam;Paddington 2,2017,Comedy,English;The Grand Budapest Hotel,2014,Comedy,English
La La Land,2016,Romance,English;96,2018,Romance,Tamil;Premam,2015,Romance,Malayalam;Sita Ramam,2022,Romance,Telugu
Jab We Met,2007,Romance,Hindi;About Time,2013,Romance,English;Bramayugam,2024,Horror,Malayalam
Get Out,2017,Horror,English;A Quiet Place,2018,Horror,English;The Conjuring,2013,Horror,English
Tumbbad,2018,Horror,Hindi;Coco,2017,Adventure,English;Up,2009,Adventure,English;Life of Pi,2012,Adventure,English
Jurassic Park,1993,Adventure,English;Manjummel Boys,2024,Adventure,Malayalam;Hachi,2009,Sad,English
Grave of the Fireflies,1988,Sad,Others;Kal Ho Naa Ho,2003,Sad,Hindi;Spirited Away,2001,Fantasy,Others
Pan's Labyrinth,2006,Fantasy,Others;Harry Potter and the Prisoner of Azkaban,2004,Fantasy,English"""
WATCHLIST = [("The Odyssey", "Adventure", "English"), ("Perfect Days", "Drama", "Others"),
             ("Past Lives", "Romance", "English"), ("The Holdovers", "Comedy", "English"),
             ("Aattam", "Thriller", "Malayalam"), ("Laapataa Ladies", "Comedy", "Hindi"),
             ("Meiyazhagan", "Drama", "Tamil"), ("Anatomy of a Fall", "Thriller", "Others")]


def watched_in(name, released, day):
    """Theater mostly for last year's releases, home for older ones; None (not recorded) for a few."""
    pick = random.Random(f"{name} {day:%Y-%m-%d}").random()  # its own generator, so other data stays the same
    if pick > 0.9:
        return None
    return "theater" if pick < (0.7 if day.year - released <= 1 else 0.08) else "home"


def movies():
    catalogue = [(t, int(y), kind, lang) for t, y, kind, lang in
                 (item.split(",") for item in MOVIES.replace("\n", ";").split(";"))]
    rows, seen = [], set()

    def add(day, name, kind, lang, watched, comment, place=None):
        row = {"UserId": USER, "MovieName": name, "MovieType": kind, "Language": lang,
               "WatchDate": day, "Comments": comment, "Watched": watched}
        if place:
            row["WatchedIn"] = place
        rows.append(row)

    for m in months():
        last_day = (min(m + relativedelta(months=1, days=-1), TODAY) - m).days
        picked = []
        for offset in sorted(rng.sample(range(last_day + 1), min(rng.randint(2, 4), last_day + 1))):
            day = m + dt.timedelta(offset)
            released = [c for c in catalogue if c[1] < day.year and c[0] not in picked]
            fresh = [c for c in released if c[0] not in seen]
            name, year, kind, lang = rng.choice(fresh or released)
            comment = "Watched again, still good." if name in seen else rng.choice(
                ["Brilliant.", "Great music.", "Good weekend watch.", "Strong performances.", ""])
            seen.add(name)
            picked.append(name)
            add(day, name, kind, lang, True, comment, watched_in(name, year, day))
    for n, (name, kind, lang) in enumerate(WATCHLIST):
        add(TODAY - dt.timedelta(n * 9), name, kind, lang, False, "Recommended by a friend")
    return rows


# ---------------------------------------------------------------- journal and learnings
JOURNAL = [("Weekly review", "Closed the items I planned, moved two to next week. Exercise went well."),
           ("Money check", "Looked through the month's spending. Eating out is the easiest thing to cut."),
           ("Ideas for the weekend", "Visit the lake, finish the current book, call an old friend."),
           ("Work notes", "The demo went smoothly. Write down the questions that came up."),
           ("Health", "Sleeping earlier has made mornings much easier. Keep it going."),
           ("Gratitude", "Thankful for a supportive team and good food from home."),
           ("Travel plan", "Compare train and flight fares, book early, pack light.")]
LEARNINGS = ["Python list comprehensions", "How compound interest works", "Git rebase versus merge",
             "MongoDB indexes", "Basics of index funds", "A new sambar recipe", "Correct squat form",
             "The Pomodoro technique", "How vaccines train immunity", "Docker image layers",
             "Writing clearer emails", "Spanish greetings", "How tax slabs work", "Box breathing",
             "Keyboard shortcuts for the editor", "Why leaves change colour", "REST API status codes",
             "Basic bike maintenance", "How to read a balance sheet", "The history of the Silk Road",
             "Chart design principles", "Composting at home", "How GPS finds a location", "SQL window functions"]


def journal():
    rows = []

    def add(day, subject, notes, priority="Normal", sensitive=False):
        rows.append({"UserId": USER, "CreatedDate": day, "UpdatedDate": day, "Subject": subject,
                     "Notes": notes, "EncodedInformation": sensitive, "PriorityLevel": priority})

    for day in DAYS:
        if day.weekday() == 6:
            subject, notes = rng.choice(JOURNAL)
            add(day, subject, notes)
        if (day.month, day.day) == (1, 1):
            add(day, f"Goals for {day.year}", "Save more, read two books a month, exercise four days a week.",
                "Important")
    add(TODAY - dt.timedelta(2), "Client demo checklist",
        "Show the summary page first, then expenses trend, books and mood calendar.", "Important")
    add(TODAY - dt.timedelta(20), "Insurance details", "Sample private note for the demo.", "Important", True)
    return rows


def learnings():
    rows, recent = [], []
    for day in DAYS:
        if rng.random() < .4 or (TODAY - day).days < 3:
            subject = rng.choice([s for s in LEARNINGS if s not in recent])
            recent = (recent + [subject])[-15:]   # no repeats close together
            rows.append({"UserId": USER, "LearnedDate": day, "Subject": subject})
    return rows


# ---------------------------------------------------------------- income, savings and budgets
def income():
    rows = []

    def add(day, source, amount, note):
        if day <= TODAY:
            rows.append({"UserId": USER, "IncomeDate": day, "Source": source,
                         "Amount": int(round(amount, -2)), "Note": note})

    for m in months():
        add(m, "Salary", 58000 * growth(m), "Monthly salary")
        if m.month in (3, 6, 9, 12):
            add(m.replace(day=15), "Interest", rng.uniform(1500, 2500) * growth(m), "Quarterly deposit interest")
        if m.year >= TODAY.year - 3:
            add(m.replace(day=7), "Rent", 9000 * 1.05 ** (m.year - TODAY.year + 3), "Flat rented out")
    return rows


def savings():
    rows = []

    def add(day, kind, amount, note):
        if day <= TODAY:
            rows.append({"UserId": USER, "SavingDate": day, "Type": kind,
                         "Amount": int(round(amount, -2)), "Note": note})

    for m in months():
        add(m.replace(day=4), "SIP", 8000 * growth(m), "Index fund SIP")
        if m.month == 4:
            add(m.replace(day=18), "Fixed Deposit", rng.uniform(30000, 50000) * growth(m), "Yearly deposit")
        if m.month == 10:
            add(m.replace(day=16), "Gold", rng.uniform(8000, 16000) * growth(m), "Festival gold")
        if m.month == 7 and m.year % 3 == 0:
            add(m.replace(day=11), "Fixed Deposit", -25000 * growth(m), "Withdrawn for home repairs")
    return rows


def budgets(spending):
    """A budget per category from January of each of the last two years, set a little above the
    year before. This month one category is made to show as over and one as close."""
    rows = []

    def add(start, category, amount):
        rows.append({"UserId": USER, "Category": category, "EffectiveFrom": start, "Amount": amount})

    monthly = ["Food", "Water", "Rent", "Groceries", "Vegetables", "Fuel", "Electricity", "Internet",
               "Mobile recharge", "Medicine", "Entertainment", "OutsideFood", "Gym", "Family", "Others"]
    this_month = TODAY.replace(day=1)
    in_force = {}
    for year in (TODAY.year - 1, TODAY.year):
        for category in monthly:
            total = sum(r["Amount"] for r in spending
                        if r["Category"] == category and r["ExpenseDate"].year == year - 1)
            in_force[category] = max(int(-(-total * 1.15 / 12 // 500) * 500), 500)
            add(dt.datetime(year, 1, 1), category, in_force[category])

    spent = {}
    for r in spending:
        if r["ExpenseDate"] >= this_month:
            spent[r["Category"]] = spent.get(r["Category"], 0) + r["Amount"]
    for category, share in (("Food", .9), ("Family", 1.1)):   # near the limit, over it
        if spent.get(category):
            amount = max(int(round(spent[category] / share, -2)), 100)
            if this_month.month == 1:
                rows[:] = [r for r in rows if (r["Category"], r["EffectiveFrom"]) != (category, this_month)]
            add(this_month, category, amount)
    return rows


# ---------------------------------------------------------------- places and sickness
# name, country, latitude, longitude, visit type ("" = wish list), years ago, days stayed, note
PLACES = """Madurai|India|9.9252|78.1198|lived|9|0|Home town
Coimbatore|India|11.0168|76.9558|studied|9|1400|College years
Chennai|India|13.0827|80.2707|worked|5|700|First job
Bengaluru|India|12.9716|77.5946|worked|3|0|Current city
Ooty|India|11.4102|76.6950|visited|8|3|Tea gardens and the toy train
Kodaikanal|India|10.2381|77.4892|visited|7|2|Lake walk
Kanyakumari|India|8.0883|77.5385|visited|6|2|Sunrise at the shore
Munnar|India|10.0889|77.0595|visited|5|4|Long drive through the hills
Hampi|India|15.3350|76.4600|visited|4|3|Ruins and boulders
Goa|India|15.2993|74.1240|visited|3|5|Trip with college friends
Jaipur|India|26.9124|75.7873|visited|2|4|Forts and palaces
Varanasi|India|25.3176|82.9739|visited|2|3|Evening aarti
Singapore|Singapore|1.3521|103.8198|visited|1|6|First trip abroad
Mysuru|India|12.2958|76.6394|visited|0|2|Palace lit up at night
Leh|India|34.1526|77.5771||||Ride the mountain roads
Kyoto|Japan|35.0116|135.7681||||Cherry blossom season
Reykjavik|Iceland|64.1466|-21.9426||||Northern lights
Interlaken|Switzerland|46.6863|7.8632||||Train to Jungfraujoch"""


def places():
    rows = []
    for n, line in enumerate(PLACES.splitlines()):
        name, country, lat, lon, kind, ago, stay, note = line.split("|")
        visits = []
        if kind:
            start = dt.datetime(TODAY.year - int(ago), 6 if int(ago) == 9 else 2 + n % 9, 1 + n)
            start = min(start, TODAY - dt.timedelta(30))
            end = start + dt.timedelta(int(stay)) if int(stay) else None
            if kind == "visited" and end is None:
                end = start
            visits.append({"VisitId": f"demo-{n}", "Type": kind, "FromDate": start,
                           "ToDate": min(end, TODAY) if end else None})
        rows.append({"UserId": USER, "Name": name, "Country": country, "Latitude": float(lat),
                     "Longitude": float(lon), "Notes": note, "Visits": visits})
    return rows


ILLNESSES = [("Common cold", "mild", 2, 4), ("Fever", "moderate", 2, 5), ("Migraine", "mild", 1, 2),
             ("Stomach infection", "moderate", 2, 4), ("Flu", "moderate", 4, 7),
             ("Back pain", "mild", 2, 6)]


def sickness():
    rows = []

    def add(start, days, illness, severity, walk=True, hospital=False, notes=""):
        rows.append({"UserId": USER, "Illness": illness, "StartDate": start,
                     "EndDate": start + dt.timedelta(days - 1), "Severity": severity,
                     "AbleToWalk": walk, "Hospitalised": hospital, "Notes": notes})

    for year in range(START.year, TODAY.year + 1):
        for month in sorted(rng.sample(range(1, 13), rng.randint(1, 3))):
            start = dt.datetime(year, month, rng.randint(1, 20))
            illness, severity, low, high = rng.choice(ILLNESSES)
            days = rng.randint(low, high)
            if start + dt.timedelta(days) < TODAY - dt.timedelta(15):   # keeps the exercise streak
                add(start, days, illness, severity, notes=rng.choice(["Rested at home.", "Saw a doctor.", ""]))
    add(dt.datetime(TODAY.year - 4, 8, 22), 8, "Dengue", "severe", False, True, "Four nights in hospital.")
    return rows


# ---------------------------------------------------------------- weight
def weight():
    """Three years of readings: slowly up for two, then coming down over the last year.
    About one day in eight is missed."""
    rows = []
    turn = TODAY - dt.timedelta(365)
    first = TODAY - dt.timedelta(3 * 365)
    for day in DAYS:
        if day < first or (rng.random() < .12 and (TODAY - day).days > 7):
            continue
        if day < turn:
            trend = 74 + 8 * (day - first).days / (turn - first).days
        else:
            trend = 82 - 6.5 * (day - turn).days / 365
        rows.append({"UserId": USER, "RecordDate": day, "Weight": round(trend + rng.gauss(0, .45), 1)})
    return rows


def weight_goal(readings):
    """Lose down to 72 kg, set 90 days ago."""
    set_on = TODAY - dt.timedelta(90)
    before = [r["Weight"] for r in readings if 0 <= (set_on - r["RecordDate"]).days < WeightModel.AVERAGE_DAYS]
    return [{"UserId": USER, "TargetWeight": 72.0, "StartWeight": round(sum(before) / len(before), 1),
             "StartDate": set_on, "TargetDate": TODAY + dt.timedelta(180)}]


# ---------------------------------------------------------------- medical records
def small_pdf(text):
    """A one-page PDF showing one line of plain text."""
    content = f"BT /F1 16 Tf 40 780 Td ({text}) Tj ET".encode("latin-1", "replace")
    objects = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
               b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
               b"<</Length %d>>stream\n%s\nendstream" % (len(content), content),
               b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    pdf, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    return pdf + b"xref\n0 6\n0000000000 65535 f \n%strailer\n<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (table, len(pdf))


def medical():
    """(records, attachments): a few visits a year, each with a made-up paper or two."""
    records, files = [], []
    visits = [("Dental", "Dental cleaning", "Dr. Meena", "Smile Dental Clinic", 1200),
              ("Lab test", "Annual blood test", "Dr. Ravi", "City Diagnostics", 1800),
              ("Consultation", "General check-up", "Dr. Kumar", "Lakeside Hospital", 600),
              ("Eye", "Eye test", "Dr. Farah", "Vision Centre", 500),
              ("Vaccination", "Flu vaccine", "Dr. Kumar", "Lakeside Hospital", 900)]
    for year in range(START.year, TODAY.year + 1):
        for month, (kind, title, doctor, hospital, cost) in zip((2, 4, 6, 9, 11), visits):
            day = dt.datetime(year, month, rng.randint(1, 25))
            if day > TODAY or rng.random() < .3:
                continue
            record_id = ObjectId()
            amount = int(round(cost * growth(day), -1))
            records.append({"_id": record_id, "UserId": USER, "RecordDate": day, "Type": kind, "Title": title,
                            "Doctor": doctor, "Hospital": hospital, "SicknessId": "",
                            "Notes": "Made-up demo record.", "BillAmount": amount, "NextVisitDate": None,
                            "InExpenses": False, "ReminderSet": False})
            for label in ["Bill"] + (["Report"] if kind == "Lab test" else []):
                data = small_pdf(f"Demo {label.lower()}: {title}, {day:%d %b %Y}")
                files.append({"UserId": USER, "RecordId": str(record_id), "Label": label,
                              "Name": f"{label.lower()}-{day:%Y-%m-%d}.pdf", "ContentType": "application/pdf",
                              "Size": len(data), "Data": data})
    if records:
        newest = max(records, key=lambda r: r["RecordDate"])
        newest["NextVisitDate"] = TODAY + dt.timedelta(45)
    return records, files


# ---------------------------------------------------------------- reminders
def reminders():
    model = ReminderModel.Reminder()
    # name, days until due (negative = overdue), interval, type, comment
    plan = [("Renew bike insurance", -3, 1, "Year", "Compare quotes first"),
            ("Dentist check-up", 5, 6, "Months", ""),
            ("Electricity bill", 12, 1, "Months", "Due around the 30th"),
            ("Mum's birthday", 24, 1, "Year", "Order the gift a week ahead"),
            ("Passport renewal", 75, 10, "Year", ""),
            ("Car service", 120, 6, "Months", ""),
            ("Health insurance premium", 190, 1, "Year", "")]
    rows = []
    for n, (name, offset, period, kind, comment) in enumerate(plan, 1):
        due = TODAY + dt.timedelta(offset)
        unit = {"Months": "months", "Year": "years"}[kind]
        start = due - relativedelta(**{unit: period})
        due = dt.datetime.combine(model.getReminderDate(start.date(), kind, period), dt.time())
        rows.append({"UserId": USER, "EventName": name, "StartDate": start, "IntervalPeriod": str(period),
                     "IntervalType": kind, "ReminderDate": due, "Comments": comment, "ReminderId": n})
    return rows


# ---------------------------------------------------------------- loading
def replace(data):
    client = MongoClient()
    backup = "DemoBackup_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    targets = collections()
    for name, coll in targets.items():
        old = list(coll.find({"UserId": USER}))
        if old:
            client[backup][name].insert_many(old)
    print(f"Previous data for {USER} copied to database {backup}")
    for name, coll in targets.items():
        coll.delete_many({"UserId": USER})
        if data.get(name):
            coll.insert_many(data[name])
        print(f"  {name:11} {coll.count_documents({'UserId': USER})}")


def main():
    if "--restore" in sys.argv:
        source = MongoClient()[sys.argv[sys.argv.index("--restore") + 1]]
        names = source.list_collection_names()
        if not names:
            sys.exit("No such backup.")
        replace({name: list(source[name].find({"UserId": USER})) for name in names})
        return
    data = {"Books": books(), "Expense": expenses(), "Feelings": feelings(), "Health": health(),
            "Journal": journal(), "Learnings": learnings(), "Movies": movies(), "Reminders": reminders()}
    # Generated after the rest, so the records above come out the same as before.
    data.update({"Income": income(), "Savings": savings(), "Budgets": budgets(data["Expense"]),
                 "Places": places(), "Sickness": sickness(), "Weight": weight()})
    data["WeightGoals"] = weight_goal(data["Weight"])
    data["MedicalRecords"], data["MedicalFiles"] = medical()
    sick_days = {s["StartDate"] + dt.timedelta(n) for s in data["Sickness"]
                 for n in range((s["EndDate"] - s["StartDate"]).days + 1)}
    data["Health"] = [r for r in data["Health"] if r["RecordDate"] not in sick_days]
    replace(data)
    IncomeModel.add_default_sources(USER)
    SavingModel.add_default_types(USER)
    MedicalModel.add_default_types(USER)
    settings = SettingsModel.Settings()
    lists = [("Expenses", "Category", CATEGORIES),
             ("Movies", "Type", ["Action", "Adventure", "Comedy", "Drama", "Fantasy", "Horror", "Romance",
                                 "Sad", "SciFi", "Thriller"]),
             ("Movies", "Language", ["English", "Hindi", "Malayalam", "Tamil", "Telugu", "Others"])]
    for module, attribute, values in lists:
        for value in values:
            settings.add_setting(USER, module, attribute, value)


if __name__ == "__main__":
    main()
