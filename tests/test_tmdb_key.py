from types import SimpleNamespace

import pytest
import requests

from Models import BackupModel, Tmdb

V3 = "0123456789abcdef0123456789abcdef"
TOKEN = "eyJhbGciOiJIUzI1NiJ9.sample-token_value"


def stored(db):
    return [row["Value"] for row in db.ServerConfig.find({"Name": "TmdbApiKey"})]


@pytest.fixture
def tmdb(monkeypatch):
    """Stands in for TMDB: set .status, or .error to fail; .calls records what was sent."""
    fake = SimpleNamespace(status=200, error=None, calls=[])

    def get(url, **options):
        fake.calls.append((url, options))
        if fake.error:
            raise fake.error
        return SimpleNamespace(status_code=fake.status)

    monkeypatch.setattr(Tmdb.requests, "get", get)
    monkeypatch.setattr(Tmdb.time, "sleep", lambda seconds: None)
    return fake


def test_saves_replaces_and_removes_one_key(db, logged_in, post):
    assert post("/save_tmdb_key", {"Key": " %s " % V3}) == "success"
    assert post("/save_tmdb_key", {"Key": TOKEN}) == "success"
    assert stored(db) == [TOKEN]
    assert post("/delete_tmdb_key") == "success"
    assert stored(db) == []
    assert post("/delete_tmdb_key") == "error"


def test_rejects_things_that_are_not_keys(db, logged_in, post):
    for bad in ("", "short", "has spaces in the middle of it", "x" * 501, "<script>alert(1)</script>"):
        assert post("/save_tmdb_key", {"Key": bad}) == "error", bad
    assert stored(db) == []


def test_every_user_shares_the_key_and_sees_only_its_end(db, new_browser, log_in):
    first, second = new_browser(), new_browser()
    log_in(first, "first")
    log_in(second, "second")
    first.post("/save_tmdb_key", data={"Key": V3})

    page = second.get("/settings").get_data(as_text=True)
    assert "A key ending in cdef is saved." in page
    assert V3 not in page
    assert second.post("/delete_tmdb_key").get_data(as_text=True) == "success"


def test_logged_out_can_not_change_or_test_the_key(db, browser, tmdb):
    db.ServerConfig.insert_one({"Name": "TmdbApiKey", "Value": V3})
    for path in ("/save_tmdb_key", "/test_tmdb_key", "/delete_tmdb_key"):
        assert browser.post(path, data={"Key": TOKEN}).get_data(as_text=True) == "error", path
    assert stored(db) == [V3]
    assert tmdb.calls == []
    assert "cdef" not in browser.get("/settings").get_data(as_text=True)


def test_test_button_reports_what_tmdb_says(db, logged_in, post, tmdb):
    assert post("/test_tmdb_key") == "error"
    post("/save_tmdb_key", {"Key": V3})
    assert post("/test_tmdb_key") == "ok"
    tmdb.status = 401
    assert post("/test_tmdb_key") == "invalid"
    tmdb.status = 500
    assert post("/test_tmdb_key") == "unreachable"
    tmdb.error = requests.ConnectionError()
    assert post("/test_tmdb_key") == "unreachable"


def test_a_dropped_connection_is_retried(monkeypatch, tmdb):
    def get(url, **options):
        tmdb.calls.append(url)
        if len(tmdb.calls) < 3:
            raise requests.ConnectionError()
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr(Tmdb.requests, "get", get)
    assert Tmdb.check_key(V3) == "ok"
    assert len(tmdb.calls) == 3


def test_key_and_token_are_sent_differently(tmdb):
    Tmdb.check_key(V3)
    Tmdb.check_key(TOKEN)
    assert tmdb.calls[0][1]["params"] == {"api_key": V3}
    assert tmdb.calls[1][1]["headers"] == {"Authorization": "Bearer " + TOKEN}


def test_key_is_not_part_of_a_backup():
    assert "ServerConfig" not in BackupModel.COLLECTIONS
