from types import SimpleNamespace

import requests

from Client.ImportExpenses import import_file


def fake_api(sent):
    def post(url, json, timeout):
        if json["Category"] == "Nope":
            return SimpleNamespace(status_code=400, text="Invalid category code")
        sent.append(json)
        return SimpleNamespace(status_code=201, text="")
    return post


def test_imports_lines_and_keeps_rejected_ones(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text("\n2026-12-17,Food,100.5\n2026-12-18,Nope,20\n2026-12-18,Food,abc\n")
    sent = []

    imported, rejected = import_file(path, "John", post=fake_api(sent))

    assert imported == 1
    assert sent == [{"UserId": "John", "ExpenseDate": "2026-12-17", "Category": "Food",
                     "Amount": 100.5, "Description": ""}]
    assert len(rejected) == 2
    assert path.read_text() == "2026-12-18,Nope,20\n2026-12-18,Food,abc\n"
    assert (tmp_path / "expenses_done.csv").read_text() == "2026-12-17,Food,100.5\n"
    assert not (tmp_path / "expenses.importing.csv").exists()


def test_keeps_everything_when_the_api_is_down(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text("2026-12-17,Food,100\n2026-12-18,Food,20\n")

    def post(url, json, timeout):
        raise requests.ConnectionError()

    imported, rejected = import_file(path, "John", post=post)

    assert imported == 0
    assert len(rejected) == 2
    assert path.read_text() == "2026-12-17,Food,100\n2026-12-18,Food,20\n"


def test_finishes_an_interrupted_run(tmp_path):
    (tmp_path / "expenses.importing.csv").write_text("2026-12-17,Food,100\n")
    path = tmp_path / "expenses.csv"
    path.write_text("2026-12-18,Food,20\n")
    sent = []

    imported, rejected = import_file(path, "John", post=fake_api(sent))

    assert (imported, rejected) == (2, [])
    assert not path.exists()


def test_reads_an_optional_description_with_commas(tmp_path):
    path = tmp_path / "expenses.csv"
    path.write_text("2026-12-18,Food,100,Lunch, with tea\n2026-12-18,Food,20,\n")
    sent = []

    import_file(path, "John", post=fake_api(sent))

    assert [expense["Description"] for expense in sent] == ["Lunch, with tea", ""]
