# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

TrackItEasy (formerly "LookAtYou") is a personal tracking web app: expenses, books, journal, reminders, learnings, health/exercise, feelings, and movies. Python backend, Bootstrap/jQuery frontend, MongoDB storage.

**Read `docs/ARCHITECTURE.md` before making changes.** It covers routes, Models and collection schemas, Settings, charts, sessions and auth, the Flask API, and known issues. For the ongoing UI and engineering modernization (what's done, what's next, and how to resume), read `docs/MODERNIZATION_PLAN.md`.

## Running

```bash
source venv/bin/activate           # local venv (Python 3.11), has all dependencies
python Controller.py 8081          # main web.py app; port is a positional arg (default 8080)
python API/ExpenseApi.py           # Flask expense REST API on :5000
python Client/LoadExpense.py       # CLI: asks for a user ID and an Excel file, posts rows to the API
```

- Requires a local MongoDB on the default port (database `PersonalWebDb`).
- Always run from the repo root: templates, `sessions/`, `static/temp/` chart output, and `Models` imports use relative paths.
- There are no tests, linter, or `requirements.txt`. For verification, use the Flask test client or call handlers with Models mocked. Don't write to the real MongoDB unless the user approves.

## Architecture in brief

- **Two processes share `Models/`:** the web.py app (`Controller.py`, the `urls` tuple maps to handler classes, templates in `Views/Templates/`) and the Flask expense API (`API/ExpenseApi.py`).
- **Page layouts:** every page uses `render_app` with `AppLayout.html` (Bootstrap 5 sidebar layout, `static/css/app.css`, `static/js/app.js`), except Login and Register, which use `render_auth` with `AuthLayout.html` (a centred card, no sidebar). Page JS lives in `static/js/<page>.js`. The legacy `render` / `MainLayout.html` (Bootstrap 4) is no longer used and is due to be removed (Phase 1c). Templates are cached, so restart the server after editing one.
- **Models** each open a `MongoClient()` and own one collection; every document has a `UserId`. Dates are stored as midnight `datetime`, never strings.
- **Settings collection** (`Module`/`Attribute`/`Content`) holds configurable lists such as expense categories and movie types. Read them via `SettingsModel.Settings().get_settings(...)`; don't hard-code them.
- **Charts** are drawn server-side in the Models with matplotlib/seaborn and saved to fixed PNGs in `static/temp/`.
- **Current user** in web.py handlers is `session_data["user"]["UserId"]` (a module-level dict, not per-request). In the API, the caller passes `UserId`.

## Project rules (ported from `.cursor/rules/`)

- Main app stays on **web.py**; the expense REST API stays on **Flask**. Do not introduce another web framework.
- Do not refactor architecture unless explicitly asked; explain proposed architectural changes and wait for approval first.
- Keep changes scoped to the requested task; no drive-by refactors or unrelated file edits. Items under "Known issues" in `docs/ARCHITECTURE.md` are not to be fixed incidentally.
- Keep MongoDB access in the Models / existing shared helpers.
- `API/` conventions live in `.claude/rules/api-development.md` (loaded only when working on `API/**/*.py`).

## Keeping documentation current (required)

After **any** change to the repository, compare it with `docs/ARCHITECTURE.md` (and this file's Running / Architecture sections) and update whatever is now out of date **in the same commit or PR**. Routes, Model methods, collections and fields, Settings entries, charts, API request/response shapes, processes, dependencies, run commands, and known issues are all tracked there. The checklist is at the end of `docs/ARCHITECTURE.md`. When reporting the change, say which doc sections you updated, or state that none were affected.

A project Stop hook (`.claude/hooks/check-docs-sync.sh`, registered in `.claude/settings.json`) enforces this. When code files have uncommitted changes but neither `docs/ARCHITECTURE.md` nor `CLAUDE.md` does, it asks once for each new set of code changes. `.cursor/rules/docs-sync.mdc` gives Cursor agents the same rule.
