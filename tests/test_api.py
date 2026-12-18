import datetime

import pytest

from Models import SettingsModel


@pytest.fixture
def client(db):
    from API.ExpenseApi import app
    SettingsModel.Settings()  # point the shared Settings instance at this test's database
    db.Settings.insert_one({"UserId": "demo", "Module": "Expenses", "Attribute": "Category", "Content": "Food"})
    return app.test_client()


VALID = {"UserId": "demo", "Category": "Food", "Amount": 10, "ExpenseDate": "2026-12-01"}


def test_create_expense(client, db):
    response = client.post("/api/expense/create", json=VALID)
    assert response.status_code == 201, response.get_data(as_text=True)
    [saved] = db.Expense.documents
    assert saved["ExpenseDate"] == datetime.datetime(2026, 12, 1)


@pytest.mark.parametrize("body", [
    None,
    {k: v for k, v in VALID.items() if k != "UserId"},
    dict(VALID, Amount=None),
    dict(VALID, ExpenseDate="01/12/2026"),
    dict(VALID, ExpenseDate="0005-10-30"),
    dict(VALID, Category="Nope"),
])
def test_create_expense_rejects_bad_input(client, db, body):
    response = client.post("/api/expense/create", json=body)
    assert response.status_code == 400
    assert response.get_json()["status"] == "error"
    assert db.Expense.documents == []


def test_month_total_needs_a_user_id(client):
    assert client.get("/api/expense/current_month/total").status_code == 400
    assert client.get("/api/expense/current_month/total?UserId=demo").get_json() == {}
