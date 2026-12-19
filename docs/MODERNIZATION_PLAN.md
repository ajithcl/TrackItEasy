# Modernization Plan

This is the plan and running status for making TrackItEasy look and work like a professional web app. It's written so a new agent (or person) can pick up the work cold: read **"How to resume"** first, then take what the owner asks for from **Pending items**.

- **Last updated:** 2026-12-19 (Income, Cash flow and budgets added)
- **Companion docs:** [`ARCHITECTURE.md`](ARCHITECTURE.md) describes how the code works today. [`../CLAUDE.md`](../CLAUDE.md) gives run commands and project rules. This file says where we're going and what's done.
- **Keep this file current.** When you finish or start an item, update its status and the "Completed work log" in the same PR.

Status key: ✅ Done · 🟡 In progress / partly done · ⏭️ Next · ⬜ Not started · 🔒 Needs the owner's approval before starting (architecture change; see the project rules in `CLAUDE.md`)

---

## Current status (2026-12-19)

**Where things stand**
- `master` includes everything up to PR #34 (sickness tracking on the Health page).
- Added since the redesign: iPhone Shortcut expense import (#31), Savings (#32), Places (#33), Income with a Cash flow page (#36), and budgets per expense category (`feature/budgets`).
- Phases 0 and 1 are done. Phase 2 is done except the JSON response format.
- Phase 3 is partly done: pinned dependencies, tests, ruff, CI, per-browser login and CSRF protection.

### Pending items
Nothing is marked next; the owner picks. 🔒 items need their approval before any code.

**Upgrades**

| Item | Phase | Approval |
|---|---|---|
| One JSON response format for AJAX | 2 | 🔒 |
| Authentication for the Flask API (lower urgency: it accepts local connections only by default) | 3 | 🔒 |
| Configuration via environment variables | 3 | 🔒 |
| One shared `MongoClient` | 3 | 🔒 |
| Split `Controller.py` into a module per feature | 3 | 🔒 |
| Proper logging instead of `print` | 3 | Not needed |

**Features and fixes** (details under **Open functional follow-ups**)

| Item | Kind |
|---|---|
| Repeating and editable reminders (the owner's backlog) | Feature |
| Reminder IDs can repeat | Fix |
| `int()` drops decimals from some expense amounts | Fix |
| Movie charts: "types" counts the watchlist; "per month" leaves out 31 December | Fix |
| Summary expense warning misfires when a month's spend is 0 (only without budgets now) | Fix |
| Health model's default date is fixed at server start | Fix |
| Journal "sensitive" notes are stored as plain text | Feature |
| Case-sensitive user IDs; no password change or account deletion | Feature |
| Bare `except:` in five Models | Cleanup |
| Served over plain HTTP on all network interfaces | Security |
| Local `venv/` `activate` script points at the old folder | Local setup |

---

## How to resume

1. Read `CLAUDE.md`, then `docs/ARCHITECTURE.md` (especially **Frontend** and **Known issues**), then this file.
2. Start from an up-to-date `master` and create a feature branch, for example `feature/settings-page` or `docs/<topic>`.
3. Read **Current status** above and ask the owner which pending item to take.
4. For new pages, follow the conventions in the **per-page migration recipe** below (all existing pages have moved).
5. Verify without writing to the real MongoDB (see **Verification approach**).
6. Update `docs/ARCHITECTURE.md`, `CLAUDE.md` (Running and Architecture, if affected) and this file, including **Current status** and the work log.
7. Stop and report. The owner's usual workflow, one step per request:
   1. "start the application": run `venv/bin/python Controller.py 8081` in the background and open the page. The owner checks it while logged in. Logins survive a restart (sessions are saved in `sessions/`).
   2. "stop the server"
   3. "commit, push and create a PR" into `master`
   4. "merge PR #N": a squash merge (`gh pr merge N --squash --match-head-commit <sha>` once GitHub reports it `CLEAN`). The owner often combines steps, for example "commit, push, create PR and merge".
   5. Delete the feature branch, locally and on GitHub, after confirming its changes are in `master`.

   Don't commit, push or merge until asked.

### Rules that apply to every step
- web.py stays the main app and Flask stays the expense API. Don't introduce another framework.
- Keep changes scoped to the task. Items under "Known issues" in `ARCHITECTURE.md` aren't fixed incidentally: list them and ask.
- Items marked 🔒 change the architecture. Explain the proposal and get approval before writing code.
- MongoDB access stays in `Models/`. Read configurable lists (categories, movie types) from the Settings collection; don't hard-code them.
- Commits end with the `Co-Authored-By` line; PR bodies end with the Claude Code line (see the system and attribution instructions).

---

## Phases at a glance

| Phase | Theme | Status |
|---|---|---|
| 0 | Agent setup and documentation | ✅ Done |
| 1 | Visual redesign: Bootstrap 5, design system, sidebar layout, page-by-page moves | ✅ Done |
| 2 | Interaction polish, JSON responses, Settings page, interactive charts | 🟡 Done except the JSON response format |
| 3 | Engineering foundations: security, config, structure, tests and CI | 🟡 Dependencies, tests, lint, CI, per-browser login and CSRF done |

---

## Phase 0: Agent setup and documentation ✅

| Item | Status | Where |
|---|---|---|
| `CLAUDE.md` with run commands, architecture summary and project rules (ported from `.cursor/rules/`) | ✅ | PR #5 |
| `.claude/rules/api-development.md` (loaded only for `API/**/*.py`) | ✅ | PR #5 |
| `docs/ARCHITECTURE.md`: full architecture reference | ✅ | PR #5 |
| Docs-sync enforcement: Stop hook `.claude/hooks/check-docs-sync.sh` (registered in `.claude/settings.json`) and `.cursor/rules/docs-sync.mdc` | ✅ | PR #5 |
| Remove hard-coded user IDs from the Flask API (caller passes `UserId`) | ✅ | PR #3 |
| `.cursor/debug-*.log` added to `.gitignore` | ✅ | — |
| This plan (`docs/MODERNIZATION_PLAN.md`) | ✅ | #11 |

---

## Phase 1: Visual redesign ✅

### 1a. Shared foundation ✅
Built in PR #6 (the Expenses pilot). Documented in `ARCHITECTURE.md` → Frontend.

- `Views/Templates/AppLayout.html`: a Bootstrap 5.3 layout with a dark sidebar (offcanvas on phones), a top bar with the user menu, Bootstrap Icons 1.11, the system font stack, and one copy of jQuery 3.7.
- `render_app` renderer in `Controller.py`. (`render_auth` and `AuthLayout.html` for Login and Register came in PR #16; the legacy `render` was removed in PR #17.)
- `static/css/app.css`: the design system. Components include `page-header`, `app-card`, `stat-card`, `app-table`, `status-pill`, `btn-icon`, `app-filter`, `app-search`, `notes-cell`, `dropzone`, `app-empty-page`, the note cards, and the reminder styles.
- `static/js/app.js`: `formatINR`, `formatDate`, `escapeHtml`, `appToast`, `appToastAfterReload`, `setBusy`, automatic `[data-inr]` / `[data-date]` formatting, and active sidebar highlighting.

### 1b. Page moves

| # | Page | Route | Status | PR | Notes |
|---|---|---|---|---|---|
| 1 | Expenses | `/expenses` | ✅ | #6 | Pilot. KPI cards, entry form, table with sticky total, Excel import dropzone. |
| 2 | Books | `/books` | ✅ | #7 | Stat cards, reading/finished filters, add/edit modal. |
| 3 | Movies | `/movies` | ✅ | #8 | Watched/watchlist, stats, add/edit modal. Fixed "Sci Fi" option truncation. |
| 4 | Journal | `/journal` | ✅ | #9 | Note card grid, editor modal. Fixed priority reset on edit and `UpdatedDate` never saved. "Encode" relabelled as "Sensitive" (not encrypted). |
| 5 | Reminders | `/reminders` | ✅ | #10 | Counts, filters, due-date preview. Fixed 30/365-day month and year drift and crashes on bad input. |
| 6 | Learnings | `/learnings` | ✅ | #12 | Stat cards (this month, this year, active months), inline quick-add form, This month / This year filter and search. `/savelearning` now validates (no 500 when logged out or `Subject` missing; no blank subjects). |
| 7 | Health | `/health` | ✅ | #13 | Stat cards (days this month, this year, current streak), "Log exercise" form, month calendar back to 1 Jan last year. New `HealthModel.get_exercise_dates`. `/updateExerciseStatus` now validates (no empty-`UserId` record when logged out, no 500 on a bad date, no future dates). The monthly exercise chart was never on this page; it stays on Summary. |
| 8 | Feelings | `/feelings` | ✅ | #14 | Mood log on a five-level scale (Great/Good/Okay/Low/Bad, chosen by the owner; old `happy`/`sad` records shown as Good/Low, not rewritten), for any day up to today, with an optional note (up to 280 characters, new `Note` field), also requested by the owner. Stat cards, month calendar coloured by mood (click a day to edit it), and that month's notes. New `FeelingsModel.get_feelings`. `/savefeeling` now validates. Health's calendar classes renamed to the shared `app-cal`. |
| 9 | Summary (dashboard) | `/summary` | ✅ | #15 | Dashboard: greeting with last visit and today's mood, expense warning, eight linked headline cards, spending by category, reminders (bucketed like the Reminders page), books and movies with chart tabs, learnings by month, exercise chart. Charts are still the matplotlib PNGs, now cache-busted with `?v=` and shown with a "not enough data" placeholder. Fixed `Common.get_remaining_weeknumbers_in_month` (−49 in December), which broke the weekly budget. |
| 10 | Home, Login, Register | `/`, `/login`, `/register` | ✅ | #16 | Home on `AppLayout` (hero plus links to each section). Login and Register on a new centred `AuthLayout.html` (`render_auth`) with `static/js/auth.js`: inline errors instead of `alert()`, show/hide password, confirm password, "already logged in" view, prefilled user ID after registering. `/checklogin` and `/postregistration` validate (no 500 on missing fields); new accounts need a 3–30 character user ID and an 8+ character password (≤ 72 bytes); a taken user ID is reported as such. How login and sessions work is unchanged (Phase 3). |

### 1c. Retire the legacy layout ✅
- Removed `MainLayout.html`, the `render` renderer and `static/css/common.css` (with them the Bootstrap 4, Font Awesome 4.7 and duplicate jQuery CDN tags).
- Removed `Photos.html` and `Places.html` (no route since 2024; the owner approved deleting them) and all 16 stock images in `static/Common/`, which nothing referenced any more.
- Kept `static/js/common.js`: it holds only the logout handler, used by `AppLayout` and `AuthLayout`.

### Per-page migration recipe
This is what PRs #6–#16 did. Every page has moved; it's kept as the reference for building new pages.
1. **Read first:** the handler(s) in `Controller.py`, the template, the Model, and the page's JS. Note the bugs you find. Fix the ones that block a working page, and list the rest for the owner.
2. **Handler:** return `render_app.X(...)`. Pass simple, pre-shaped data (lists of dicts, counts). Use `.get()` for fields older records may lack.
3. **Template:** rewrite it with the `app-*` components:
   - A logged-out empty state (`app-empty-page`) when `current_user() == None`.
   - A `page-header` with a primary action button.
   - Stat cards, if useful.
   - An `app-card` holding the table or cards, with filters or search where useful.
   - Bootstrap 5 modals for add, edit and delete confirmation.
   - Output is auto-escaped by web.py. Quote attribute values.
4. **JS:** put page logic in a new `static/js/<page>.js` wrapped in an IIFE, loaded with `<script defer src="/static/js/<page>.js?v=1">`. Use `appToast` / `appToastAfterReload`, `setBusy`, `escapeHtml` for anything inserted as HTML, `formatINR` and `formatDate`. Replace `alert()` / `confirm()` with toasts and modals. Validate on the client, and on the server where a bad value would raise an error.
5. **CSS:** put page-specific styles in `app.css`, scoped (for example `.reminder-table`). Check at phone width.
6. **Check:** run `node --check` on the page script. Bump the `?v=` on `app.css`, `app.js` or `common.js` in both layouts if you rename or remove a class or function they hold.
7. **Restart the server** after template edits; web.py caches templates.
8. **Docs:** update `ARCHITECTURE.md`: the Routes table, the renderer list under Main web app if a page uses a different layout, a page section, the Models table if fields or meanings changed, Settings if entries change, Known issues, and Dependencies. Update `CLAUDE.md` if run commands or the architecture summary change, and this file.

### Verification approach
Run `venv/bin/python -m pytest` first (see `ARCHITECTURE.md` → Tests). It doesn't cover page JavaScript, layout, chart drawing or MongoDB aggregation, and the real MongoDB must not be written to without approval. For those, what worked for PRs #6–#17:
- **A preview server with Models mocked.** A small script imports `Controller` as `C`, replaces the Model classes (for example `C.JournalModel.Journal`) with in-memory fakes, or subclasses the real Model and swaps its collection for an in-memory object, sets `C.current_user = lambda: {"UserId": "demo"}` and passes the same function to the renderers' `current_user` global (or logs in through `/checklogin`, as `tests/conftest.py` does), and runs `C.app` on port 8082. Keep it in a scratch directory, not in the repo. Include awkward sample data: HTML in text fields, records missing newer fields, and the edge dates. To stub a handler, patch its method (`C.Summary.GET = ...`); don't rebuild `C.app`, because the session is bound to the original app object and `/logout` then fails with a 500.
- **Headless Chrome** (`--headless=new`) driven over the DevTools protocol (a small Python `websockets` script) to click through the flows and read the DOM and toasts. Take screenshots with `--screenshot` and look at them. For phone width, use `Emulation.setDeviceMetricsOverride` with `mobile=True` at 400px: a plain `--window-size` under about 500px doesn't lay out correctly.
- **Server endpoints:** `curl` them directly with bad input, to check they return `"error"` rather than a 500. A `POST` needs the session cookie and the `X-CSRF-Token` header (from the `csrf-token` meta tag of any page), or it gets a 403.
- **Regression:** re-run the flows of earlier pages after editing shared files (`common.js`, `app.css`, `app.js`).
- **Real-app smoke test:** run `python Controller.py 8085` (a spare port, so it doesn't clash with the owner's 8081) and check that every page returns 200 with no tracebacks in the log, then stop it. Also check that every `/static/...` path in `Views/` and `static/` exists. The owner then checks it logged in.
- Port 5000 is taken by macOS AirPlay, so if you need the Flask API, run it on another port.

---

## Phase 2: Interaction polish and data flow 🟡

| Item | Status | Notes |
|---|---|---|
| Toasts instead of `alert()`, inline validation, loading spinners, confirm dialogs before deletes | ✅ | Done on every page. The only `alert()` left is `appToast`'s fallback in `app.js` for when Bootstrap fails to load. Savings, Income, Places and the sickness list on Health, added later, confirm deletes with `window.confirm` rather than a modal. |
| Currency shown as ₹1,23,456 (`Intl.NumberFormat` via `formatINR`) | ✅ | Done on every page. Known issue: some code paths store `Amount` with `int()`, which drops decimals. Not fixed. |
| Works well on phones | ✅ | Checked for each moved page at 375–400px width. |
| Sortable, paginated tables | ✅ | `createTableView` in `app.js`; used by Movies, Books, Expenses, Savings and Income. Learnings and Reminders don't have it. |
| Consistent date pickers | 🟡 | Native `<input type="date">` everywhere on moved pages; this is probably enough. |
| **Settings page** for expense categories and movie types (today they're edited directly in MongoDB) | ✅ | `/settings` on `AppLayout` with add and remove for expense categories, movie types and movie languages (see `ARCHITECTURE.md` → Frontend). New lists go in `SETTING_LISTS` in `Controller.py`. Values can't be renamed, only added or removed. |
| 🔒 **One JSON response format** for AJAX (`{status, message, data}`) instead of bare `"success"`/`"error"` strings and `` `^` ``-separated records (`/getallreminders`) | ⬜ | Touches every endpoint and page script. Propose it to the owner first; it could be done endpoint by endpoint alongside the page moves. |
| 🔒 **Interactive charts** (approved by the owner) | ✅ | Chart.js on the Summary and Expenses pages; matplotlib, seaborn and the word cloud are gone. |

---

## Phase 3: Engineering foundations 🟡

| Item | Status | Notes |
|---|---|---|
| 🔒 Fix shared login state | ✅ | Login is kept in each browser's session (`current_user()` in `Controller.py`); approved by the owner. |
| 🔒 CSRF protection on forms | ✅ | `X-CSRF-Token` header checked on every POST; `/logout` is now POST. Approved by the owner. |
| 🔒 Authentication for the Flask API (any caller can act as any `UserId` today) | ⬜ | Listed in Known issues. |
| 🔒 Configuration via environment variables (Mongo URI, ports, secret key) | ⬜ | |
| 🔒 One shared `MongoClient` (each Model opens its own today) | ⬜ | |
| `requirements.txt` (pin what `venv/` has) | ✅ | Direct dependencies only; `requirements-dev.txt` adds pytest. Verified with a fresh Python 3.11 environment. |
| Proper logging instead of `print` | ⬜ | |
| 🔒 Split `Controller.py` (about 1,300 lines) into a module per feature | ⬜ | |
| Tests (pytest) | ✅ | `tests/`: real Models and handlers over an in-memory fake MongoDB. Page JavaScript and aggregation results aren't covered. |
| Ruff linter and GitHub Actions CI | ✅ | `ruff.toml` (standard rules) and `.github/workflows/ci.yml`. Bare `except:` in five Models is exempted (Known issues). |

---

## Open functional follow-ups
Found during the page moves and recorded in `ARCHITECTURE.md` → Known issues. They aren't scheduled yet; ask the owner before fixing.
- **Movie charts:** "Movies by type" counts watchlist entries, unlike the other movie charts; "Movies per month" leaves out 31 December.
- **Code and hosting:** five Models use bare `except:`; the app is served over plain HTTP on all network interfaces.
- **Local setup:** `venv/bin/activate` points at the pre-rename folder; use `venv/bin/python`.
- **Reminders (backlog, parked by the owner on 2026-12-18):** wanted next time: "mark as done" to move to the next date, and editing. Open question: count the next date from the old due date or from the day it's marked done. Today reminders don't roll forward to the next occurrence after their date passes. They can't be edited (there's no update route). `ReminderId` is a random 1–100 number, not unique.
- **Journal:** "sensitive" notes are stored as plain text. Real encryption needs a decision about where the key lives and what happens to existing notes.
- **Expenses:** `int()` drops decimals on some paths.
- **Health:** `HealthModel` default date is fixed at import time.
- **Summary:** without budgets, the expense warning misfires when this month's or last month's spend is 0 (see Known issues). With budgets set, the budget alert replaces it.
- **Accounts:** user IDs are case-sensitive ("Ajith" and "ajith" are different accounts). There's no way to change a password or delete an account in the app.

---

## Completed work log

| Date | PR | Summary |
|---|---|---|
| 2026-12 | #3 | Removed hard-coded user IDs from the Flask API |
| 2026-12 | #5 | Claude Code setup: `CLAUDE.md`, `ARCHITECTURE.md`, API rules, docs-sync hook |
| 2026-12 | #6 | New Bootstrap 5 app layout and design system; Expenses page pilot |
| 2026-12 | #7 | Books page moved |
| 2026-12 | #8 | Movies page moved |
| 2026-12 | #9 | Journal page moved; priority/UpdatedDate fixes; "Sensitive" relabel |
| 2026-12-17 | #10 | Reminders page moved; calendar-correct intervals; input validation |
| 2026-12-17 | #11 | This modernization plan |
| 2026-12-17 | #12 | Learnings page moved; `/savelearning` validation |
| 2026-12-17 | #13 | Health page moved; exercise calendar and streak; `/updateExerciseStatus` validation |
| 2026-12-17 | #14 | Feelings page moved; five-level mood scale, any past day, optional notes; `/savefeeling` validation; shared `app-cal` calendar |
| 2026-12-18 | #15 | Summary page moved to a dashboard; weekly-budget week count fixed |
| 2026-12-18 | #16 | Home, Login and Register moved; new `AuthLayout`; login and registration validation |
| 2026-12-18 | #17 | Legacy layout retired: `MainLayout`, `render`, `common.css`, Photos/Places templates and unused images removed. Phase 1 done |
| 2026-12-18 | #19 | Settings page: `/settings`, `/addsetting`, `/deletesetting`, `SettingsModel.add_setting` / `delete_setting`; empty-state hints on Expenses and Movies link to it |
| 2026-12-18 | — | Status handoff: **Current status** section, Phase 2 polish rows marked done, recipe and verification notes updated |
| 2026-12-18 | #20 | `requirements.txt`, `requirements-dev.txt` and a pytest suite in `tests/` |
| 2026-12-18 | #21 | Ruff (`ruff.toml`) and GitHub Actions CI; unused imports and variables removed |
| 2026-12-18 | #22 | Movies table: column sorting and paging (`createTableView`) |
| 2026-12-18 | #23 | Books table: column sorting and paging |
| 2026-12-18 | #24 | Expenses table: column sorting and paging |
| 2026-12-18 | #25 | Login is per browser instead of shared by everyone |
| 2026-12-18 | #26 | CSRF protection; `/logout` changed to POST |
| 2026-12-18 | #27 | Summary charts drawn with Chart.js; word cloud removed |
| 2026-12-18 | #28 | Expense trend on Chart.js; implausible expense dates rejected |
| 2026-12-18 | #29 | Status and pending items refreshed in this plan |
| 2026-12-18 | #30 | Demo data script (`scripts/seed_demo_data.py`) and ReadMe refresh |
| 2026-12-18 | #31 | Import of expenses logged by an iPhone Shortcut (`Client/ImportExpenses.py`, `scripts/import_expenses.command`) |
| 2026-12-18 | #32 | Savings module: page, `Savings` collection, savings types in Settings, Summary card |
| 2026-12-18 | #33 | Places module: `Places` collection, Leaflet/OpenStreetMap map, visits and wish list |
| 2026-12-18 | #34 | Sickness tracking on the Health page: `Sickness` collection and yearly sick and exercise days chart |
| 2026-12-19 | #36 | Income page (`Income` collection, income sources in Settings) and a read-only Cash flow page comparing income with expenses and savings by month and year. Deferred: Summary card, "where income goes" breakdown, income by source, repeating last month's entries |
| 2026-12-19 | — | Budgets per expense category: `Budgets` collection with "applies from" history, budget card and Edit budgets modal on Expenses, 80% / over toasts after saving an expense, Summary budget alert and weekly budget from the budget (old warning kept for users without budgets) |
