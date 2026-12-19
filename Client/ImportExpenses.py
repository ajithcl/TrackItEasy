# Imports the expenses logged by the "Add Expense" iPhone Shortcut.
# The Shortcut appends lines of date,category,amount,description (e.g. 2026-12-18,Food,100,Lunch)
# to a file in iCloud Drive. The description is optional and may contain commas. Each line is posted to the expense API, which must be running.
# Imported lines move to expenses_done.csv; rejected lines stay in the file.

import argparse
from pathlib import Path

import requests

API_URL = "http://127.0.0.1:5000/api/expense/create"
DEFAULT_FILE = Path.home() / "Library/Mobile Documents/iCloud~is~workflow~my~workflows/Documents/expenses.csv"


def parse_line(line, user_id):
    """Turn one line into the API's request body. Raises ValueError if it can't be read."""
    parts = [part.strip() for part in line.split(",", 3)]
    if len(parts) < 3:
        raise ValueError("expected date,category,amount,description")
    expense_date, category, amount = parts[:3]
    description = parts[3] if len(parts) == 4 else ""
    try:
        amount = round(float(amount), 2)
        if amount.is_integer():
            amount = int(amount)
    except (ValueError, OverflowError):
        raise ValueError("amount is not a number")
    if amount <= 0:
        raise ValueError("amount must be greater than zero")
    return {"UserId": user_id, "ExpenseDate": expense_date, "Category": category,
            "Amount": amount, "Description": description}


def _read_lines(path):
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def _write_lines(path, lines, mode="w"):
    with path.open(mode, encoding="utf-8") as handle:
        handle.writelines(line + "\n" for line in lines)


def import_file(path, user_id, post=requests.post):
    """Import every line in the file. Returns (number imported, [(line, reason), ...])."""
    working = path.with_name(path.stem + ".importing.csv")
    done = path.with_name(path.stem + "_done.csv")

    # Take the file out of the Shortcut's way, so lines added during the import aren't lost.
    # A leftover working file means an earlier run was interrupted, so it's finished first.
    if path.exists():
        if working.exists():
            _write_lines(working, _read_lines(path), mode="a")
            path.unlink()
        else:
            path.rename(working)

    pending = _read_lines(working)
    imported, rejected = 0, []
    while pending:
        line = pending[0]
        try:
            response = post(API_URL, json=parse_line(line, user_id), timeout=10)
        except ValueError as error:
            rejected.append((line, str(error)))
        except requests.RequestException as error:
            # The API isn't reachable, so keep this line and the rest for the next run.
            rejected.extend((left, "not sent: " + type(error).__name__) for left in pending)
            break
        else:
            if response.status_code == 201:
                imported += 1
                _write_lines(done, [line], mode="a")
            else:
                rejected.append((line, response.text.strip()))
        pending.pop(0)
        # Saved after every line, so an interrupted run doesn't import a line twice.
        _write_lines(working, [left for left, _ in rejected] + pending)

    if rejected:
        _write_lines(path, [left for left, _ in rejected] + _read_lines(path))
    working.unlink(missing_ok=True)
    return imported, rejected


def main():
    parser = argparse.ArgumentParser(description="Import expenses logged by the iPhone Shortcut.")
    parser.add_argument("user_id")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    args = parser.parse_args()

    imported, rejected = import_file(args.file, args.user_id)
    print(f"Imported {imported} expense(s).")
    for line, reason in rejected:
        print(f"Kept: {line}  ({reason})")
    return 1 if rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())
