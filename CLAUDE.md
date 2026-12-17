# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

TrackItEasy (formerly "LookAtYou") is a personal tracking web app: expenses, books, journal, reminders, learnings, health/exercise, feelings, and movies. Python backend, Bootstrap/JS frontend, MongoDB storage. No dependency manifest, test suite, or linter config exists in the repo.

## Running

```bash
source venv/bin/activate           # local venv (Python 3.11)
python Controller.py 8081          # main web.py app; port is a positional arg (default 8080)
python API/ExpenseApi.py           # Flask expense REST API on :5000 (run from repo root so `Models` imports resolve)
python Client/LoadExpense.py       # CLI: reads an Excel file and POSTs rows to the Flask API
```

- Requires a local MongoDB on the default port; all data lives in the `PersonalWebDb` database.
- Always launch from the repo root: templates (`Views/Templates`), sessions (`sessions/`), and generated chart images (`static/temp/`) use relative paths.

## Architecture

**Two separate web apps share the same Models layer:**

1. **web.py app — `Controller.py`** (the main UI). A single file with a `urls` tuple mapping routes to handler classes defined in the same file, each with `GET`/`POST` methods. Adding a page or endpoint means adding a `urls` entry plus a class. Pages render web.py templates from `Views/Templates/` with `MainLayout.html` as the base layout; AJAX endpoints return plain `"success"`/`"error"` strings or `json.dumps(...)`.
   - Auth state is a disk-backed web.py session (`sessions/`), but handlers actually read the logged-in user from the module-level `session_data["user"]` (the session initializer dict), e.g. `session_data["user"]["UserId"]`. Follow the existing pattern.
2. **Flask REST API — `API/ExpenseApi.py`** (expenses only, used by `Client/LoadExpense.py`). Uses CSRFProtect with `@csrf.exempt` on JSON endpoints. There is no auth: callers pass the user as `UserId` (JSON body on create, query param on GET).

**Models (`Models/*Model.py`)**: one class per domain, each creating its own `MongoClient()` and binding to a collection in `PersonalWebDb` (e.g. `Expense`, `Books`, `Movies`, `Settings`). Every document is scoped by a `UserId` field. `Models/Common.py` holds shared date helpers and a generic min/max-date aggregation.

**Settings collection** drives configurable lists (expense categories, movie types) instead of hard-coding them: `SettingsModel.Settings().get_settings(userid, module, attribute)` returns documents whose `Content` field is the value (e.g. module `"Expenses"`, attribute `"Category"`). Validate expense categories against this in both the web.py and Flask paths.

**Charts** are rendered server-side with matplotlib/seaborn (Agg backend) inside the Models, saved as PNGs under `static/temp/`, and the model returns a status string that the `Summary`/page handler passes to the template, which then loads the image. `*.png` is gitignored.

Dates (`ExpenseDate`, `WatchDate`, etc.) are stored as `datetime.datetime` (midnight), not strings; convert incoming strings with `strptime("%Y-%m-%d")` before inserting, and query ranges with datetimes.

## Project rules (ported from `.cursor/rules/`)

- Main app stays on **web.py**; the expense REST API stays on **Flask**. Do not introduce another web framework.
- Do not refactor architecture unless explicitly asked; explain proposed architectural changes and wait for approval first.
- Keep changes scoped to the requested task; no drive-by refactors or unrelated file edits.
- Keep MongoDB access in the Models / existing shared helpers.
- Do not write to the real MongoDB during verification unless the user approves.
- `API/` conventions live in `.claude/rules/api-development.md` (loaded only when working on `API/**/*.py`).
