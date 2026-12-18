"""Shared fixtures. MongoClient is replaced before any app module is imported,
so the tests can't reach a real database."""
import os

import pymongo
import pytest
import web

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


@pytest.fixture
def controller(monkeypatch):
    import Controller
    monkeypatch.setitem(Controller.session_data, "user", None)
    return Controller


@pytest.fixture
def logged_in(controller):
    controller.session_data["user"] = {"UserId": "demo"}
    return controller


@pytest.fixture
def post(controller):
    """post(path, fields) returns the response body as text; fails unless the status is 200."""
    def send(path, data=None):
        response = controller.app.request(path, method="POST", data=data or {})
        assert response.status.startswith("200"), response.status
        return response.data.decode()
    return send
