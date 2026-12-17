# Modernization Plan

This is the plan and running status for making TrackItEasy look and work like a professional web app. It's written so a new agent (or person) can pick up the work cold: read **"How to resume"** first, then take the next item marked **Next**.

- **Last updated:** 2026-12-18 (all pages moved; legacy layout retirement next)
- **Companion docs:** [`ARCHITECTURE.md`](ARCHITECTURE.md) describes how the code works today. [`../CLAUDE.md`](../CLAUDE.md) gives run commands and project rules. This file says where we're going and what's done.
- **Keep this file current.** When you finish or start an item, update its status and the "Completed work log" in the same PR.

Status key: ✅ Done · 🟡 In progress / partly done · ⏭️ Next · ⬜ Not started · 🔒 Needs the owner's approval before starting (architecture change; see the project rules in `CLAUDE.md`)

---

## How to resume

1. Read `CLAUDE.md`, then `docs/ARCHITECTURE.md` (especially **Frontend** and **Known issues**), then this file.
2. Start from an up-to-date `master` and create a feature branch, for example `feature/<page>-new-layout` or `docs/<topic>`.
3. Pick the item marked ⏭️ **Next** below, unless the owner asks for something else.
4. Follow the **per-page migration recipe** below for page moves.
5. Verify without writing to the real MongoDB (see **Verification approach**).
6. Update `docs/ARCHITECTURE.md`, `CLAUDE.md` (the "moved so far" list) and this file.
7. Stop and report. The owner's usual workflow, one step per request:
   1. "start the application": run `python Controller.py 8081` and open the page. The owner checks it while logged in.
   2. "stop the server"
   3. "commit, push and create a PR" into `master`
   4. "merge PR #N": a squash merge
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
| 1 | Visual redesign: Bootstrap 5, design system, sidebar layout, page-by-page moves | 🟡 All 10 pages moved; retiring the legacy layout (1c) is next |
| 2 | Interaction polish, JSON responses, Settings page, interactive charts | 🟡 Polish done on moved pages; the rest not started |
| 3 | Engineering foundations: security, config, structure, tests and CI | ⬜ Not started |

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

## Phase 1: Visual redesign 🟡

### 1a. Shared foundation ✅
Built in PR #6 (the Expenses pilot). Documented in `ARCHITECTURE.md` → Frontend.

- `Views/Templates/AppLayout.html`: a Bootstrap 5.3 layout with a dark sidebar (offcanvas on phones), a top bar with the user menu, Bootstrap Icons 1.11, the system font stack, and one copy of jQuery 3.7.
- `render_app` renderer in `Controller.py`, next to the legacy `render`.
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
| 10 | Home, Login, Register | `/`, `/login`, `/register` | ✅ | — | Home on `AppLayout` (hero plus links to each section). Login and Register on a new centred `AuthLayout.html` (`render_auth`) with `static/js/auth.js`: inline errors instead of `alert()`, show/hide password, confirm password, "already logged in" view, prefilled user ID after registering. `/checklogin` and `/postregistration` validate (no 500 on missing fields); new accounts need a 3–30 character user ID and an 8+ character password (≤ 72 bytes); a taken user ID is reported as such. How login and sessions work is unchanged (Phase 3). |

### 1c. Retire the legacy layout ⏭️ **Next** (all pages have moved)
- Remove `MainLayout.html`, the `render` renderer, `static/css/common.css`, and the Bootstrap 4, Font Awesome 4.7 and duplicate jQuery CDN tags (they're only in `MainLayout.html`). `static/js/common.js` now holds only the logout handler, which `AppLayout` and `AuthLayout` use: keep it, or move it into `app.js`.
- Check whether `Views/Templates/Photos.html` and `Places.html` are used. No route renders them today, so ask the owner before deleting.
- Remove the stock banner JPGs in `static/Common/` that are no longer referenced.
- Update `ARCHITECTURE.md` (Frontend, System overview) and `CLAUDE.md` so they describe one layout.

### Per-page migration recipe
This is what PRs #6–#10 did; follow it for the remaining pages.
1. **Read first:** the handler(s) in `Controller.py`, the template, the Model, and the page's JS in `common.js`. Note the bugs you find. Fix the ones that block a working page, and list the rest for the owner.
2. **Handler:** switch `render.X(...)` to `render_app.X(...)`. Pass simple, pre-shaped data (lists of dicts, counts). Use `.get()` for fields older records may lack.
3. **Template:** rewrite it with the `app-*` components:
   - A logged-out empty state (`app-empty-page`) when `session["user"] == None`.
   - A `page-header` with a primary action button.
   - Stat cards, if useful.
   - An `app-card` holding the table or cards, with filters or search where useful.
   - Bootstrap 5 modals for add, edit and delete confirmation.
   - Output is auto-escaped by web.py. Quote attribute values.
4. **JS:** put page logic in a new `static/js/<page>.js` wrapped in an IIFE, loaded with `<script defer src="/static/js/<page>.js?v=1">`. Use `appToast` / `appToastAfterReload`, `setBusy`, `escapeHtml` for anything inserted as HTML, `formatINR` and `formatDate`. Replace `alert()` / `confirm()` with toasts and modals. Validate on the client, and on the server where a bad value would raise an error.
5. **CSS:** put page-specific styles in `app.css`, scoped (for example `.reminder-table`). Check at phone width.
6. **Clean up:** delete the page's handlers and functions from `common.js`, after grepping `Views/` and `static/` to confirm nothing else uses them. Then run `node --check`.
7. **Restart the server** after template edits; web.py caches templates.
8. **Docs:** update `ARCHITECTURE.md`: the layout lists (in three places: the Main web app renderers, Frontend "Currently used by", and the legacy list), a page section, the Models table if fields or meanings changed, Known issues, and Dependencies. Update `CLAUDE.md` "moved so far" and this file.

### Verification approach
There's no test suite yet (that's Phase 3), and the real MongoDB must not be written to without approval. What worked for PRs #6–#10:
- **A preview server with Models mocked.** A small script imports `Controller` as `C`, replaces the Model classes (for example `C.JournalModel.Journal`) with in-memory fakes, or subclasses the real Model and swaps its collection for an in-memory object, sets `C.session_data["user"] = {"UserId": "demo"}`, and runs `C.app` on port 8082. Keep it in a scratch directory, not in the repo. Include awkward sample data: HTML in text fields, records missing newer fields, and the edge dates.
- **Headless Chrome** (`--headless=new`) driven over the DevTools protocol (a small Python `websockets` script) to click through the flows and read the DOM and toasts. Take screenshots with `--screenshot` and look at them. For phone width, use `Emulation.setDeviceMetricsOverride` with `mobile=True` at 400px: a plain `--window-size` under about 500px doesn't lay out correctly.
- **Server endpoints:** `curl` them directly with bad input, to check they return `"error"` rather than a 500.
- **Regression:** re-run the flows of earlier pages after editing shared files (`common.js`, `app.css`, `app.js`).
- **Real-app smoke test:** run `python Controller.py 8081` and check that all pages return 200 with no tracebacks in the log, then stop it. The owner then checks it logged in.
- Port 5000 is taken by macOS AirPlay, so if you need the Flask API, run it on another port.

---

## Phase 2: Interaction polish and data flow 🟡

| Item | Status | Notes |
|---|---|---|
| Toasts instead of `alert()`, inline validation, loading spinners, confirm dialogs before deletes | 🟡 | Done on every moved page. It comes with each remaining page move. |
| Currency shown as ₹1,23,456 (`Intl.NumberFormat` via `formatINR`) | 🟡 | Done on moved pages. Known issue: some code paths store `Amount` with `int()`, which drops decimals. Not fixed. |
| Works well on phones | 🟡 | Checked for each moved page. |
| Sortable, paginated tables | ⬜ | No table sorts or pages yet. Consider a small shared helper in `app.js`, not a library. |
| Consistent date pickers | 🟡 | Native `<input type="date">` everywhere on moved pages; this is probably enough. |
| **Settings page** for expense categories and movie types (today they're edited directly in MongoDB) | ⬜ | New route plus template on `AppLayout`. Use `SettingsModel` for all access, and add Model methods for writes if needed. |
| 🔒 **One JSON response format** for AJAX (`{status, message, data}`) instead of bare `"success"`/`"error"` strings and `` `^` ``-separated records (`/getallreminders`) | ⬜ | Touches every endpoint and page script. Propose it to the owner first; it could be done endpoint by endpoint alongside the page moves. |
| 🔒 **Interactive charts:** Chart.js in the browser, fed by JSON endpoints, replacing the matplotlib/seaborn PNGs in `static/temp/` | ⬜ | Also fixes the known issue where requests made at the same time overwrite each other's chart files. Affects the Expenses, Books, Movies, Health and Summary charts. Needs approval. |

---

## Phase 3: Engineering foundations ⬜

| Item | Status | Notes |
|---|---|---|
| 🔒 Fix shared login state: handlers use the module-level `session._initializer` / `session_data`, so all users share one login | ⬜ | The highest-impact security item. Must be fixed before anyone else uses the app. |
| 🔒 CSRF protection on forms | ⬜ | Easier once login state is per-request. |
| 🔒 Authentication for the Flask API (any caller can act as any `UserId` today) | ⬜ | Listed in Known issues. |
| 🔒 Configuration via environment variables (Mongo URI, ports, secret key) | ⬜ | |
| 🔒 One shared `MongoClient` (each Model opens its own today) | ⬜ | |
| `requirements.txt` (pin what `venv/` has) | ⬜ | Low risk. Note `python-dateutil` (used by `ReminderModel`) arrives through pandas. |
| Proper logging instead of `print` | ⬜ | |
| 🔒 Split `Controller.py` (about 900 lines) into a module per feature | ⬜ | |
| Tests (pytest; Models with a mocked collection, handlers via `app.request`), the ruff linter, and GitHub Actions CI | ⬜ | The ad-hoc preview and headless-Chrome checks above could become the first tests. |

---

## Open functional follow-ups
Found during the page moves and recorded in `ARCHITECTURE.md` → Known issues. They aren't scheduled yet; ask the owner before fixing.
- **Reminders:** reminders don't roll forward to the next occurrence after their date passes. They can't be edited (there's no update route). `ReminderId` is a random 1–100 number, not unique.
- **Journal:** "sensitive" notes are stored as plain text. Real encryption needs a decision about where the key lives and what happens to existing notes.
- **Expenses:** `int()` drops decimals on some paths.
- **Health:** `HealthModel` default date is fixed at import time.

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
| 2026-12-18 | — | Home, Login and Register moved; new `AuthLayout`; login and registration validation |
