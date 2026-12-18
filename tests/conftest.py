"""Shared fixtures. MongoClient is replaced before any app module is imported,
so the tests can't reach a real database."""
import os
import re
from types import SimpleNamespace

import pymongo
import pytest
import web
from werkzeug.test import Client as BrowserClient

from fake_mongo import Client, Database

os.environ["MPLBACKEND"] = "Agg"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_current = {"db": Database()}
pymongo.MongoClient = lambda *args, **kwargs: Client(_current["db"])
# Keep test sessions out of the repo's sessions/ folder.
web.session.DiskStore = lambda *args, **kwargs: web.session.ShelfStore({})


@pytest.fixture(autouse=True)
def db(monkeypatch):
    """A fresh, empty database for every test."""
    _current["db"] = Database()
    # Templates and chart files use paths relative to the repo root.
    monkeypatch.chdir(ROOT)
    # Don't write chart PNGs into static/temp/.
    import matplotlib.pyplot
    monkeypatch.setattr(matplotlib.pyplot, "savefig", lambda *args, **kwargs: None)
    yield _current["db"]
    matplotlib.pyplot.close("all")


PASSWORD = "longenough"


class Browser(BrowserClient):
    """A visitor with its own cookies, sending the CSRF token on POSTs as app.js does."""

    def csrf_token(self):
        page = self.get("/").get_data(as_text=True)
        return re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)

    def post(self, *args, **kwargs):
        kwargs["headers"] = {"X-CSRF-Token": self.csrf_token(), **kwargs.get("headers", {})}
        return super().post(*args, **kwargs)


@pytest.fixture
def controller():
    import Controller
    return Controller


@pytest.fixture
def new_browser(controller):
    """new_browser() is a separate visitor with its own cookies."""
    return lambda: Browser(controller.app.wsgifunc())


@pytest.fixture
def browser(new_browser):
    return new_browser()


@pytest.fixture
def log_in():
    """log_in(browser, userid) registers the user and logs that browser in."""
    def run(browser, userid="demo"):
        from Models import UserAccountModel
        UserAccountModel.Login().createUser(SimpleNamespace(UserId=userid, Password=PASSWORD))
        response = browser.post("/checklogin", data={"UserId": userid, "password": PASSWORD})
        assert response.get_data(as_text=True) == "success"
    return run


@pytest.fixture
def logged_in(browser, log_in):
    log_in(browser)
    return browser


@pytest.fixture
def post(browser):
    """post(path, fields) returns the response body as text; fails unless the status is 200."""
    def send(path, data=None):
        response = browser.post(path, data=data or {})
        assert response.status_code == 200, response.status
        return response.get_data(as_text=True)
    return send
