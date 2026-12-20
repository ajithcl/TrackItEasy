# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

TrackItEasy (formerly "LookAtYou") is a personal tracking web app: income, expenses (with budgets), savings, cash flow, places, books, journal, reminders, learnings, health (exercise, weight and sickness), medical records, backup and restore, feelings, and movies. Python backend, Bootstrap/jQuery frontend, MongoDB storage.

**Read `docs/ARCHITECTURE.md` before making changes.** It covers routes, Models and collection schemas, Settings, charts, sessions and auth, the Flask API, and known issues. For the ongoing UI and engineering modernization (what's done, what's next, and how to resume), read `docs/MODERNIZATION_PLAN.md`.

## Running

```bash
# venv/ is a local Python 3.11 env. Its activate script has a stale path, so call venv/bin/python directly.
# New environment: python3.11 -m venv <dir> && <dir>/bin/pip install -r requirements-dev.txt
venv/bin/python Controller.py 8081          # main web.py app; port is a positional arg (default 8080); add --network to allow other devices
venv/bin/python -m API.ExpenseApi  # Flask expense REST API on :5000
venv/bin/python Client/LoadExpense.py  # CLI: asks for a user ID and an Excel file, posts rows to the API
venv/bin/python Client/ImportExpenses.py <UserId>  # imports expenses logged by the iPhone Shortcut, via the API
scripts/import_expenses.command [UserId]  # macOS: same import, starting and stopping the API itself (double-clickable)
venv/bin/python scripts/seed_demo_data.py  # replace the demo user John's data with 10 years of made-up records (writes to MongoDB)
venv/bin/python scripts/rate_movies.py <UserId>  # preview thumbs ratings from movie notes; --apply writes to MongoDB
venv/bin/python scripts/tmdb_trial.py <UserId>  # try TMDB on watched movies (sends titles to TMDB; read-only)
venv/bin/python -m pytest          # tests; they use an in-memory fake, not MongoDB
venv/bin/python -m ruff check .    # lint (rules in ruff.toml)
COVERAGE_FILE=$(mktemp) venv/bin/python -m pytest --cov=. --cov-branch --cov-report=term-missing  # test coverage
```

- Requires a local MongoDB on the default port (database `PersonalWebDb`).
- Always run from the repo root: templates, `sessions/`, and `Models` imports use relative paths.
- Tests are in `tests/` (pytest); add to them when you change a handler, Model or API endpoint. Dependencies are pinned in `requirements.txt` (`requirements-dev.txt` adds pytest and ruff). GitHub Actions (`.github/workflows/ci.yml`) runs `ruff check` and the tests on every PR. Don't write to the real MongoDB unless the user approves.

## Architecture in brief

- **Two processes share `Models/`:** the web.py app (`Controller.py`, the `urls` tuple maps to handler classes, templates in `Views/Templates/`) and the Flask expense API (`API/ExpenseApi.py`).
- **Page layouts:** every page uses `render_app` with `AppLayout.html` (Bootstrap 5 sidebar layout, `static/css/app.css`, `static/js/app.js`), except Login and Register, which use `render_auth` with `AuthLayout.html` (a centred card, no sidebar). Page JS lives in `static/js/<page>.js`; `common.js` only has the logout handler. Templates are cached, so restart the server after editing one.
- **Models** each open a `MongoClient()` and own one collection; every document has a `UserId`, except in `ServerConfig` (per installation, such as the TMDB key). Dates are stored as midnight `datetime`, never strings.
- **Settings collection** (`Module`/`Attribute`/`Content`) holds configurable lists such as expense categories and movie types. Read them via `SettingsModel.Settings().get_settings(...)`; don't hard-code them.
- **Charts:** the Models return data (`{labels, values}` or `series`) and Chart.js draws it (`static/js/charts.js` on Summary, `static/js/expenses.js` for the expense trend, `static/js/savings.js` for savings, `static/js/income.js` for income, `static/js/cashflow.js` for cash flow, `static/js/sickness.js` for sick and exercise days, `static/js/weight.js` for the weight trend).
- **Current user** in web.py handlers is `current_user()["UserId"]`, from that browser's session (`current_user()` is `None` when logged out). Anything that changes data must be a POST: it needs the CSRF token, which `app.js` adds to jQuery requests. In the API, the caller passes `UserId`.

## Project rules (ported from `.cursor/rules/`)

- Main app stays on **web.py**; the expense REST API stays on **Flask**. Do not introduce another web framework.
- Do not refactor architecture unless explicitly asked; explain proposed architectural changes and wait for approval first.
- Keep changes scoped to the requested task; no drive-by refactors or unrelated file edits. Items under "Known issues" in `docs/ARCHITECTURE.md` are not to be fixed incidentally.
- Keep MongoDB access in the Models / existing shared helpers.
- For reviews, use the read-only `code-reviewer` agent (`.claude/agents/code-reviewer.md`); update its checklist when a rule here changes.
- `API/` conventions live in `.claude/rules/api-development.md` (loaded only when working on `API/**/*.py`).

## Keeping documentation current (required)

After **any** change to the repository, compare it with `docs/ARCHITECTURE.md` (and this file's Running / Architecture sections) and update whatever is now out of date **in the same commit or PR**. Routes, Model methods, collections and fields, Settings entries, charts, API request/response shapes, processes, dependencies, run commands, and known issues are all tracked there. The checklist is at the end of `docs/ARCHITECTURE.md`. When reporting the change, say which doc sections you updated, or state that none were affected.

A project Stop hook (`.claude/hooks/check-docs-sync.sh`, registered in `.claude/settings.json`) enforces this. When code files have uncommitted changes but neither `docs/ARCHITECTURE.md` nor `CLAUDE.md` does, it asks once for each new set of code changes. `.cursor/rules/docs-sync.mdc` gives Cursor agents the same rule.
