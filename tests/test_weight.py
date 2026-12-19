import datetime
import json

from Models.WeightModel import Weight

TODAY = datetime.date.today()


def ago(days):
    return TODAY - datetime.timedelta(days)


def log(readings):
    for days, kg in readings:
        Weight().save_weight("demo", ago(days), kg)


def test_saving_the_same_day_replaces_the_reading(db, logged_in, post):
    assert post("/save_weight", {"Date": str(TODAY), "Weight": "72.44"}) == "success"
    assert post("/save_weight", {"Date": str(TODAY), "Weight": "72.0"}) == "success"

    rows = db.Weight.find({"UserId": "demo"})
    assert [r["Weight"] for r in rows] == [72.0]
    data = json.loads(logged_in.get("/getweight").get_data(as_text=True))
    assert data["week"] == 72.0 and data["goal"] is None

    assert post("/delete_weight", {"Date": str(TODAY)}) == "success"
    assert not db.Weight.find({"UserId": "demo"})


def test_averages_cover_seven_days(db):
    log([(0, 70), (6, 72), (7, 80), (31, 75)])

    overview = Weight().get_overview("demo", today=TODAY)

    assert (overview["week"], overview["last_week"], overview["month_ago"]) == (71.0, 80.0, 75.0)


def test_goal_to_lose_tracks_progress(db):
    log([(28, 80)])
    assert Weight().save_goal("demo", 74, ago(-28))
    log([(0, 78)])

    goal = Weight().get_overview("demo")["goal"]

    assert (goal["direction"], goal["done"], goal["left"], goal["percent"]) == ("loss", 2.0, 4.0, 33)
    assert (goal["needed_per_week"], goal["actual_per_week"]) == (1.0, 0.5)


def test_goal_to_gain_can_be_reached(db):
    log([(28, 55)])
    Weight().save_goal("demo", 57)
    log([(0, 57.5)])

    goal = Weight().get_overview("demo")["goal"]

    assert (goal["direction"], goal["reached"], goal["left"], goal["percent"]) == ("gain", True, 0, 100)


def test_changing_only_the_date_keeps_the_start(db):
    log([(28, 80)])
    Weight().save_goal("demo", 74)
    log([(0, 78)])

    Weight().save_goal("demo", 74, ago(-10))
    assert Weight().get_overview("demo")["goal"]["start"] == 80

    Weight().save_goal("demo", 75)
    assert Weight().get_overview("demo")["goal"]["start"] == 78


def test_rejects_bad_input(db, logged_in, post):
    for day, kg in [("", "70"), (str(ago(-1)), "70"), (str(TODAY), ""), (str(TODAY), "nan"), (str(TODAY), "724")]:
        assert post("/save_weight", {"Date": day, "Weight": kg}) == "error"
    assert post("/save_weight_goal", {"TargetWeight": "70"}) == "error"   # nothing logged yet
    post("/save_weight", {"Date": str(TODAY), "Weight": "70"})
    assert post("/save_weight_goal", {"TargetWeight": "70"}) == "error"
    assert post("/save_weight_goal", {"TargetWeight": "68", "TargetDate": str(TODAY)}) == "error"


def test_readings_are_private_and_need_a_login(db, browser, post):
    log([(0, 70)])

    assert post("/save_weight", {"Date": str(TODAY), "Weight": "71"}) == "error"
    assert post("/delete_weight", {"Date": str(TODAY)}) == "error"
    assert browser.get("/getweight").get_data(as_text=True) == "error"
    assert Weight().get_overview("someone-else")["entries"] == []


def test_summary_figures(db):
    log([(30, 75), (7, 80), (1, 79)])
    Weight().save_goal("demo", 74)
    Weight().delete_goal("demo")
    summary = Weight().get_summary("demo", today=TODAY)

    assert (summary["week_change"], summary["towards_goal"], summary["today"]) == (-1.0, False, None)
    assert summary["previous"]["weight"] == 79
    assert [day for day, _ in summary["trend"]] == [22, 28]   # the last 30 days only


def test_summary_card(db, logged_in):
    def page():
        return logged_in.get("/summary").get_data(as_text=True)

    assert "Log your weight" in page() and "Not logged today" in page()

    log([(8, 80), (1, 79)])
    Weight().save_goal("demo", 74)
    html = page()
    assert "79.0 kg" in html and "-1.0 kg this week" in html and "kg to goal" in html
    assert "text-success fw-semibold" in html and "<polyline" in html

    log([(0, 79)])
    assert "Today: 79.0 kg" in page()
