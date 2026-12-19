# TrackItEasy Architecture

This is the source of truth for how the repository is put together. **Keep it in sync with the code.** Any change that adds, removes, or changes a route, Model method, collection or field, Settings entry, chart, process, or dependency must update this file in the same change (see "Keeping this document current" at the end).

## System overview

```
Browser (Bootstrap 5 + jQuery, static/js/app.js + <page>.js)
   │  page loads + $.ajax calls          (Places page also calls OpenStreetMap)
   ▼
web.py app ── Controller.py ─────────────┐
   routes → handler classes              │
   → Views/Templates (AppLayout or       ├──► Models/*Model.py ──► MongoDB: PersonalWebDb
     AuthLayout base)                    │
                                         │
Client/LoadExpense.py ───┬──► Flask API ─┘
Client/ImportExpenses.py ┘    API/ExpenseApi.py (:5000)
        ▲
        └── expenses.csv (iCloud Drive) ◄── "Add Expense" iPhone Shortcut
```

There are two independent processes that share the `Models` package:

| Process | Entry point | Framework | Purpose |
|---|---|---|---|
| Main web app | `Controller.py` | web.py 0.62 | All UI pages and AJAX endpoints |
| Expense REST API | `API/ExpenseApi.py` | Flask + flask_wtf CSRFProtect | Programmatic expense create/read, used by `Client/LoadExpense.py` and `Client/ImportExpenses.py` |

Both must be started from the repo root: templates, the session store (`sessions/`), and the `Models` import all resolve relative to the current working directory.

## Main web app (`Controller.py`)

### Structure
- One `urls` tuple maps each path to a class name; all handler classes are defined in the same file. web.py dispatches to the class's `GET`/`POST` method.
- There are two renderers over `Views/Templates`, one per base layout (see Frontend):
  - `render_app` uses `AppLayout.html` (Bootstrap 5 sidebar layout): Home, Summary, Income, Expenses, Savings, Cash flow, Places, Books, Movies, Journal, Reminders, Learnings, Health, Feelings.
  - `render_auth` uses `AuthLayout.html` (the same styles, a centred card without the sidebar): Login and Register.
- Each page template begins with `$def with (pageinput)` and receives a single dict built by the handler.
- **Page handlers** (`GET`) build `pageinput` and `return render_app.<Template>(pageinput)` (or `render_auth.<Template>` for Login and Register).
- With `web.config.debug = False`, templates are compiled once and cached, so **restart the server after editing a template**.
- **AJAX handlers** read `web.input()` and return the plain strings `"success"` / `"error"`, or a `json.dumps(...)` payload. There's no JSON content-type convention.
- New feature = add a `urls` entry, add the handler class, add or extend a template, and put the page's JS in `static/js/<page>.js`.

### Routes

| Area | Page (GET) | AJAX endpoints |
|---|---|---|
| Home / auth | `/` Home, `/login`, `/register` | `POST /checklogin`, `POST /postregistration`, `POST /logout` |
| Summary dashboard | `/summary` | — |
| Books | `/books` | `GET /getbookone`, `POST /savebook`, `POST /deletebook` |
| Learnings | `/learnings` | `POST /savelearning` |
| Reminders | `/reminders` | `GET /getallreminders`, `POST /savereminder`, `POST /delete_reminder_one` |
| Health | `/health` | `POST /updateExerciseStatus`, `GET /getsickness`, `POST /save_sickness` (adds, or edits when `Id` is sent), `POST /delete_sickness`, `GET /getweight`, `POST /save_weight`, `POST /delete_weight`, `POST /save_weight_goal`, `POST /delete_weight_goal` |
| Journal | `/journal` | `POST /createjournal`, `POST /updatejournal`, `POST /getjournalone`, `POST /delete_journal_one` |
| Feelings | `/feelings` | `POST /savefeeling` |
| Expenses | `/expenses` | `POST /save_expense`, `POST /upload_expenses` (Excel, multipart), `GET /getcurrentmonthexpensedetails`, `GET /getAllExpenseTrend`, `GET /getbudgets`, `POST /save_budgets` |
| Savings | `/savings` | `GET /getsavings`, `POST /save_saving`, `POST /delete_saving` |
| Income | `/income` | `GET /getincome`, `POST /save_income`, `POST /delete_income` |
| Cash flow | `/cashflow` | `GET /getcashflow` |
| Places | `/places` | `GET /getplaces`, `POST /save_place` (adds, or edits details when `Id` is sent), `POST /save_visit`, `POST /delete_visit`, `POST /delete_place` |
| Movies | `/movies` | `POST /save_movie`, `GET /viewallmovies`, `GET /viewmoviestowatch` |
| Settings | `/settings` | `POST /addsetting`, `POST /deletesetting` |

The Photos and Places pages were removed in 2024 (see the ReadMe change history); their leftover templates were deleted with the legacy layout. The current Places page is new and unrelated to the old one.

### Summary page
`Summary.GET` is the hub (`Summary.html`, on `AppLayout`; no page script). Logged out, it renders the empty state without touching any Model. Logged in, it calls nearly every Model and passes pre-shaped values:
- **Header:** a greeting by server time, `LastVisit` (humanized `LastLoggedInTime` from the session user, or `None` for accounts that have never logged in before), and `TodayMood` (today's `Feelings` record via `FeelingsModel.get_feelings`, mapped through `MOODS`/`LEGACY_MOODS`). Without a mood, a "Log today's mood" button links to `/feelings`.
- **Budget alert / expense warning:** when budgets are set for this month (`BudgetModel.get_overview`), a red alert lists the categories over budget (and by how much) and an amber line the ones at 80% or more, linking to the budget card on Expenses. Without budgets, the old rule applies: a warning when this month's spend is above 0 and within 5,000 of the monthly average or of last month.
- **Headline cards** (each links to its page): spent this month vs last month; saved this month with this year's total (net of withdrawals, from `Saving.get_overview`, red when the month is negative); weekly budget left (`(limit − spent) / Common.get_remaining_weeknumbers_in_month()`, where, with budgets, the limit is this month's total budget and spent is spending in budgeted categories, and otherwise the limit is `MonthlyAverage` and spent is `MonthSpent`; shown as "Over" when spending has passed the limit, and as "–" when there's no limit yet); reminders (overdue count, or due in the next 30 days); books reading now and finished; movies this year; learnings this year; exercise days this month (`HealthModel.get_exercise_dates`); journal notes; and a wide weight card (`Weight.get_summary`): the 7-day average (“–” without a reading in the last seven days), the change against last week (green when it moves towards the goal) with the kg left to the goal or, without one, the change against a month ago, a sparkline of the 7-day average over the last 30 days (inline SVG from `_sparkline`), and quick entry of today's weight (`static/js/weight_card.js` posts `/save_weight` and reloads).
- **Cards:** this month's spending by category (sorted, with percentage bars) and today / last month / monthly average figures; the year's spending chart; reminders (up to 5 overdue and the next 5 upcoming, bucketed like the Reminders page: overdue before today, "due soon" within 30 days, from `ReminderModel.get_all_reminders`); books (reading now, with Per year / This year by month chart tabs); movies (counts, with Per year / Per month / Types / Languages chart tabs); this year's learnings grouped by month, newest first; and the exercise chart.
- **Charts:** drawn in the browser (see Charts below). The handler passes `Charts` (name → `{labels, values}`) and `ChartsJson`, the same data for a `<script type="application/json">` tag with `<` escaped. A template function `chart(name, title, kind, money)` outputs a `<canvas>` (`kind="bar"` for horizontal bars) with a visually hidden table of the values, or a "Not enough data" placeholder when the lists are empty.
- `Common.get_remaining_weeknumbers_in_month(curr_date=None)` counts the Monday-to-Sunday weeks left in the month, including the current one. It used to subtract ISO week numbers, which gave −49 in December (and was wrong whenever the month end fell in ISO week 1).
- No longer called by Summary (kept): `ReminderModel.get_n_reminders` / `get_n_pending_reminders` and `FeelingsModel.getLastUpdatedDate`. The old page's "Last backup / Backup now" placeholder (it did nothing) and the greeting script in `common.js` were removed.

### Authentication and sessions
- Users live in the `UserData` collection; passwords are hashed with bcrypt (`UserAccountModel.Login`).
- Login is per browser: a disk-backed `web.session.Session` (`sessions/`), matched by the `webpy_session_id` cookie. `current_user()` in `Controller.py` returns `session["account"]` (`{"UserId", "LastLoggedInTime"}`) or `None`; handlers get the id with `current_user()["UserId"]`, and templates call the same function (a template global). The password hash is never stored in the session.
- The key is deliberately `account`: session files written when the login was shared can hold a user under `user`, which is ignored.
- `/checklogin` issues a new session ID, and `/logout` kills that browser's session only.
- Sessions survive a server restart and expire after web.py's default 24-hour idle timeout.
- CSRF protection: `csrf_protect`, an application processor in `Controller.py`, returns 403 for any request other than `GET`/`HEAD`/`OPTIONS` whose `X-CSRF-Token` header doesn't match the session's token. Both layouts put the token in `<meta name="csrf-token">` (`csrf_token()`), and `app.js` adds the header to every same-site jQuery request, with a "page is out of date" toast on a 403. A new token is made at login. A new endpoint that changes data must use POST (and jQuery, or set the header itself).
- The cookie isn't marked `Secure` (the app is served over plain HTTP).
- **Login** (`Login.html` on `AuthLayout` + `static/js/auth.js`): posts `UserId` and `password` to `/checklogin`, which returns `"error"` when either is missing or blank (it used to raise a 500 on a missing field) or when they don't match, and `"success"` after storing the user in the session and updating `LastLoggedInTime`; the page then goes to `/summary`. A failed login shows an inline error and clears the password. When someone is already logged in, `/login` shows "You're logged in as …" with links to the summary and to log out. `/login?UserId=...` prefills the user ID (used after registering).
- **Register** (`Register.html` + `auth.js`): user ID, password and a confirmation, checked in the browser and again by `/postregistration`. Rules for new accounts (constants in `Controller.py`): the user ID is trimmed and must match `USER_ID_PATTERN` (3 to 30 letters, numbers, dots, dashes or underscores); the password needs at least `PASSWORD_MIN` (8) characters and at most `PASSWORD_MAX_BYTES` (72) bytes, because bcrypt ignores anything after 72 bytes. Existing accounts aren't re-checked at login. The endpoint returns `"invalid"` (rules not met), `"exists"` (`UserAccountModel.createUser` catches the `DuplicateKeyError` from the unique index on `UserData.UserId`), `"error"`, or `"success"`, after which the page goes to `/login?UserId=...` with a toast. It used to raise a 500 on a missing field, accept blank user IDs and passwords, and report every failure as "Try with different username".
- **Logout**: the `#logout-link` handler in `common.js` (the user menu in `AppLayout`, and the link on the logged-in login page) calls `POST /logout`, then goes to `/login`.

## Expense REST API (`API/ExpenseApi.py`)

| Endpoint | Input | Behaviour |
|---|---|---|
| `GET /api/expense/current_month/total` | `?UserId=` (required) | Returns the current month's totals **by category** (`Expense.getMonthlyExpenseCategorySplit`), despite the name. 400 if `UserId` is missing or blank. |
| `POST /api/expense/create` (CSRF-exempt) | JSON `UserId`, `Category`, `Amount`, `ExpenseDate` (`YYYY-MM-DD`), optional `Description` | Checks required fields, parses the date, checks that `Category` is in that user's Settings categories, inserts. 201 `{status, message, id}`; 400 `{status, message}` on bad input. Returns 400 for a date before 2000 or more than 366 days ahead. |

- There is no authentication: the caller says which user it means. A module-level `Settings()` instance is shared across requests.
- `Client/LoadExpense.py` is an interactive CLI. It asks for a user ID and an Excel file (columns `Category`, `Amount`, optional `Description`), posts each row with today's date to `http://127.0.0.1:5000/api/expense/create`, and writes `Status`/`Response` columns back into the Excel file.
- `Client/ImportExpenses.py <UserId> [--file PATH]` imports the lines (`YYYY-MM-DD,Category,Amount,Description`; the description is optional and may contain commas) that the "Add Expense" iPhone Shortcut appends to `expenses.csv` in iCloud Drive's Shortcuts folder. It posts each line to the create endpoint, truncating the amount to a whole number. Imported lines move to `expenses_done.csv`; rejected or unsent lines stay in `expenses.csv`. While running it holds the lines in `expenses.importing.csv`, which the next run finishes if it was interrupted. The Shortcut is not tracked in the repo and has its own copy of the category list.
- `scripts/import_expenses.command [UserId]` (macOS, double-clickable, defaults to `Ajith`) runs that import. If the API isn't already answering on port 5000, it starts it without debug mode and stops it afterwards. It needs MongoDB running.
- Conventions for API code are in `.claude/rules/api-development.md`.

## Models layer (`Models/`)

Each Model class opens its own `MongoClient()` (localhost, default port) and binds to one collection in `PersonalWebDb`. All documents are scoped by `UserId`. Data access stays in Models: handlers and the API never use pymongo directly.

| Model (class) | Collection | Fields (as written by the code) |
|---|---|---|
| `UserAccountModel.Login` | `UserData` | `UserId`, `Password` (bcrypt hash), `LastLoggedInTime` |
| `BookModel.Book` | `Books` | `UserId`, `BookName`, `Author`, `StartDate`, `EndDate`, `RelatedTo`, `Comments`, `PrivateInfo` |
| `BudgetModel.Budget` | `Budgets` | `UserId`, `Category`, `EffectiveFrom` (first of a month), `Amount` (int, 0 allowed; `None` = no budget from that month on). One entry per category per month it changes; the budget for a month is the latest entry starting on or before it. Methods: `get_entries`, `get_budgets`, `has_budgets`, `set_budgets` (writes only categories whose budget changes, updating that month's entry in place); module function `get_overview` |
| `ExpenseModel.Expense` | `Expense` | `UserId`, `ExpenseDate`, `Amount` (int), `Category`, `Description`. Also `get_month_totals` and `get_category_totals(userid, start, end)` |
| `FeelingsModel.Feelings` | `Feelings` | `UserId`, `FeltDate`, `Feelings` (`great`/`good`/`okay`/`low`/`bad`; older records hold `happy`/`sad`), `Note` (optional, up to 280 characters) |
| `HealthModel.Health` | `Health` | `UserId`, `RecordDate`, `ExerciseStatus` (bool) |
| `WeightModel.Weight` | `Weight`, `WeightGoals` | `Weight`: `UserId`, `RecordDate`, `Weight` (kg, one decimal), one per day. `WeightGoals`: `UserId`, `TargetWeight`, `StartWeight`, `StartDate`, `TargetDate` (or `None`), one per user. Methods: `get_weights`, `save_weight`, `delete_weight`, `save_goal`, `delete_goal`, `get_overview`, `get_summary` |
| `HealthModel.Sickness` | `Sickness` | `UserId`, `Illness`, `StartDate`, `EndDate` (`None` while ongoing), `Severity` (`mild`/`moderate`/`severe`, the `SEVERITIES` list), `AbleToWalk` (bool), `Hospitalised` (bool), `Notes`. One record per illness. Methods: `create_sickness`, `update_sickness`, `delete_sickness`, `get_overview` |
| `IncomeModel.Income` | `Income` | `UserId`, `IncomeDate`, `Source`, `Amount` (int, take-home), `Note`. Methods: `create_income`, `delete_income`, `get_income`, `get_month_totals`, `get_overview` |
| `JournalModel.Journal` | `Journal` | `UserId`, `CreatedDate`, `UpdatedDate`, `Subject`, `Notes`, `EncodedInformation`, `PriorityLevel` |
| `LearningsModel.Learning` | `Learnings` | `UserId`, `LearnedDate`, `Subject` |
| `MoviesModel.Movies` | `Movies` | `UserId`, `MovieName`, `MovieType`, `Language`, `WatchDate`, `Comments`, `Watched` (bool; `False` = plan to watch) |
| `PlaceModel.Place` | `Places` | `UserId`, `Name`, `Country`, `Latitude`, `Longitude`, `Notes`, `Visits` (list of `VisitId`, `Type`: `visited`/`lived`/`studied`/`worked`, `FromDate`, `ToDate`; `ToDate` is `None` while ongoing). A place with no visits is on the wish list. Methods: `create_place`, `update_place`, `add_visit`, `delete_visit`, `delete_place`, `get_places` |
| `ReminderModel.Reminder` | `Reminders` | `UserId`, `ReminderId` (int), `EventName`, `StartDate`, `IntervalPeriod` (stored as a string), `IntervalType` (`Days`/`Months`/`Year`), `ReminderDate`, `Comments` |
| `SavingModel.Saving` | `Savings` | `UserId`, `SavingDate`, `Type`, `Amount` (int; negative for a withdrawal), `Note`. Methods: `create_saving`, `delete_saving`, `get_savings`, `get_month_totals`, `get_overview` |
| `SettingsModel.Settings` (singleton) | `Settings` | `UserId`, `Module`, `Attribute`, `Content`. Methods: `get_settings`, `add_setting` (rejects a case-insensitive duplicate), `delete_setting` |

`Models/Common.py` contains module-level helpers: month start/end dates, remaining week numbers, `get_start_end_dates(userid, collection_name, field_name)` (a min/max-date aggregation used for Books and Movies), `month_totals_by_year(rows, date_field)`, which sums `Amount` into `{year: [12 monthly totals]}` in Python (skipping rows without a real date), and `totals_by_field(rows, field)` (`{value: total}`). Both read amounts with `amount_of`, which skips values that aren't numbers and reads amounts stored as text as numbers. `ExpenseModel.get_month_totals` / `get_category_totals`, `SavingModel.get_month_totals` and `IncomeModel.get_month_totals` use them.

`Models/CashFlowModel.py` has no collection: `get_cash_flow(userid, today=None)` reads those three monthly totals and `combine` builds the Cash flow page's data (see Frontend). `summarise(income, expenses, savings)` gives one period's figures: `leftover` (income − expenses − savings, savings net of withdrawals), `savings_rate` and `expense_rate` (percent of income, one decimal), all three `None` when income is 0.

`LookAtYou_MongoDb_Structure.docx` is the original 2023 schema doc and lists indexes. It doesn't cover `Movies`, `Settings`, or `UserData`; the table above is the current reference.

### Dates
Dates are stored as `datetime.datetime` at midnight, never as strings. Convert input with `datetime.strptime(value, "%Y-%m-%d")` before writing, and query ranges with datetime bounds. Convert back with `strftime` before `json.dumps`, and drop `_id`/`UserId` from documents returned to the browser.

### Settings (configurable lists)
Lists that used to be hard-coded now come from `Settings.get_settings(userid, module, attribute)`; each returned document's `Content` is one value:

| Module | Attribute | Used by |
|---|---|---|
| `Expenses` | `Category` | Expense entry form, `/upload_expenses`, API `create` validation |
| `Savings` | `Type` | Savings entry form and `/save_saving` validation |
| `Savings` | `DefaultsAdded` | Marker: the starting types have been added (not editable) |
| `Income` | `Source` | Income entry form and `/save_income` validation |
| `Income` | `DefaultsAdded` | Marker: the starting sources have been added (not editable) |
| `Movies` | `Type` | Movies form |
| `Movies` | `Language` | Movies form |

`SavingModel.add_default_types` adds Fixed Deposit, SIP and Gold the first time a user opens Savings or Settings, once, so removed types stay removed. `IncomeModel.add_default_sources` does the same with Salary, Interest and Rent when a user opens Income or Settings.

If a list is empty, the page tells you to add values on the Settings page. The lists are edited on `/settings`; the page's lists are the `SETTING_LISTS` constant in `Controller.py`, so a new configurable list needs an entry there as well as a row in the table above. `Settings.__init__` re-runs on every `Settings()` call (the singleton only shares the instance), so a test that swaps `.settings` for a fake has to patch `__init__` too.

### Charts
- **Summary page:** Chart.js 4.6.3 (CDN, pinned with an SRI hash) and `static/js/charts.js` draw column and horizontal-bar charts in the app's colour, with values on hover and rupee formatting for spending. The Models only return data: `ExpenseModel.get_current_year_totals`, `BookModel.get_books_per_year` / `get_books_per_month`, `HealthModel.get_current_year_counts`, and `MoviesModel.get_count_per_year` / `get_count_per_month` / `get_count_by_type` / `get_count_by_language`. `Common.month_series` (January to the current month, gaps as zero), `year_series` (gaps as zero) and `ranked_series` (largest first) shape it.
- **Expense trend** (Expenses page, loaded by the "Show trend" button): `/getAllExpenseTrend` returns `ExpenseModel.get_all_expense_trend` as JSON (`{labels, series: [{year, values}]}`, `null` for months with nothing recorded), and `expenses.js` draws one line per year with Chart.js. The last three years show at first; the legend toggles the rest. A year's colour is fixed by the year; years more than seven before the newest are grey.
- **Savings** (Savings page): `/getsavings` returns `Saving.get_overview` as JSON (`totals`, `months` per year and type, `years` with the accumulated total, `entries`), and `savings.js` draws monthly bars stacked by type for a chosen year, and yearly bars with an accumulated line.
- **Income** (Income page): `/getincome` returns `Income.get_overview` as JSON (`totals` with `month`, `year`, `average` (mean of the months with income among the last twelve, this one included) and `all`; `months` per year and source; `entries`), and `income.js` draws monthly bars stacked by source for a chosen year.
- **Cash flow** (Cash flow page): `/getcashflow` returns `CashFlowModel.get_cash_flow` as JSON, and `cashflow.js` draws, per month of a chosen year (months after today left out) and per year, an income bar beside a bar of expenses and savings stacked, with the savings rate as a line on a second (%) axis.
- **Weight** (Health page): `/getweight` returns `entries` (`date`, `weight`, `average`; the 7-day average is over the readings in the seven days ending that day), `week`, `last_week`, `month_ago` (7-day averages ending today, 7 days ago and 30 days ago, `null` without readings) and `goal` (or `null`). `weight.js` draws daily dots, the average line and the target for 3 months, 1 year or all time.
- **Sickness** (Health page): `/getsickness` returns `records`, `days_per_year` (from `Sickness.get_overview`; a day covered by two illnesses counts once, and an ongoing illness counts up to today) and `exercise_per_year` (days with exercise logged, counted in the handler), and `sickness.js` draws sick days and exercise days as yearly bars, from the earliest year with data to this year.
- Nothing writes chart images any more.

## Frontend
The UI is moving from the legacy layout to the new one page by page. A page uses one layout or the other, never both.

**`AppLayout.html` (Bootstrap 5)**, rendered with `render_app`. Used by every page except Login and Register.
- **`AuthLayout.html`**, rendered with `render_auth`, is used by Login and Register: the same Bootstrap, icons, `app.css`, `app.js`, `common.js` and toast container, with the brand above a centred `auth-card` instead of the sidebar and top bar. It also loads `static/js/auth.js`.
- **Home page** (`Home.html`, on `AppLayout`, no page script): a hero with "Create an account" / "Log in" (or "Go to your summary" when logged in) and a grid of links to each section.
- Bootstrap 5.3.3 + Bootstrap Icons 1.11.3 + jQuery 3.7.1 from CDNs, pinned with SRI hashes. Sidebar navigation (an off-canvas drawer below the `lg` breakpoint), a top bar with the user menu, and a toast container.
- `static/css/app.css`: design tokens (colours, radius, shadow, as CSS variables that also override Bootstrap's), plus the shell and shared building blocks: `page-header`, `app-card`, `stat-card`, `app-table`, `category-pill`, `dropzone`, empty states. It does **not** load `common.css`.
- `static/js/app.js`: shared helpers on `window`: `formatINR` (₹, en-IN grouping), `formatDate` (ISO date to "17 Dec 2026"), `escapeHtml`, `appToast(message, type)`, `appToastAfterReload(message, type)` (queues a toast in `sessionStorage` to show after the next page load, for save-then-reload flows), `setBusy(button, busy)`, `createTableView(options)` (client-side column sorting and paging, 20 rows by default, for tables whose rows are held in JavaScript; used by Movies, Books, Expenses, Savings and Income; numbers are compared numerically, everything else as text). On load it highlights the active sidebar link and formats `[data-inr]` elements as rupees and `[data-date]` elements as dates.
- Shared components in `app.css` also include `status-pill` (`status-active` / `status-done`), `btn-icon` (+ `btn-icon-danger`) for row actions, `app-filter` pill tabs, `app-search`, sortable headers (`th-sort`), `app-pager`, and `notes-cell` (single-line truncated text). Summary adds `stat-link` (a stat card that's a link), `stat-sub`, `stat-card-sm`, `category-bars`, `summary-figures`, `summary-list`, `summary-chip`, `summary-count`, `summary-month` and `summary-chart` (the fixed-height box around a chart canvas).
- `common.js` now holds only the logout handler. Page-specific logic goes in its own file, included from the template with `<script defer src="/static/js/<page>.js">` so it runs after jQuery and Bootstrap. Layouts load `app.css`, `app.js` and `common.js` with a `?v=` cache-buster; bump it when a rule, class or handler is renamed or removed.
- Always build HTML from data with `escapeHtml`. Use toasts or inline alerts, not `alert()`.
- **Savings page** (`Savings.html` + `static/js/savings.js`): totals for this month, this year and all time; an entry form (saved or withdrawn, amount, date from 2000 up to today, type, note); all entries, sortable and paged, with delete; and the two charts. Totals are money put in less withdrawals, not market value.
- **Budgets** (on the Expenses page, below the stat cards; `static/js/budgets.js`, loaded before `expenses.js`): a monthly budget per expense category, with history. `/getbudgets?Month=YYYY-MM` (default this month; 2000 up to 12 months ahead) returns `BudgetModel.get_overview`: `month`, `label`, `current`, `pace` (share of the month gone: 1 for past months, 0 for future ones), `days_left`, `has_budgets`, `rows` (per category: `category`, `listed` (in Settings), `budget` or `null`, `spent`, `left`, `per_day` (what's left spread over the days left, this month only), `pct`, `status` (`none`/`ok`/`near` at 80%+/`over`), `avg3` (average per month over the three months before today's month, empty months as 0)), `total_budget`, `total_spent` (spending in budgeted categories only), `unbudgeted_spent`, `total_status` and `income_average` (from `Income.get_overview`). Rows are the Settings categories in order, then any other category with a budget or spending that month.
  - The card has a month picker (this month and the 11 before it), a Total bar, and a bar per budgeted category (most at risk first) coloured green / amber / red, with a line marking how much of the month has gone, "₹x left · ₹y/day for n days" or "Over by ₹x", and the spending in categories without a budget below. With no budgets this month it shows a "Set budgets" prompt.
  - The **Edit budgets** modal has an "Applies from" month (this month up to 12 ahead; earlier months keep their budgets), and a row per Settings category (plus old categories that still have a budget) with the 3-month average and an amount box (blank = no budget, 0 = spend nothing), a live total, the average monthly income, and "Use my averages" (fills empty boxes with the average rounded up to ₹500). It saves with `POST /save_budgets` (`Month`, and `Budgets`, a JSON object `{category: "amount" or ""}`), which returns `"error"` when logged out, for a month before this one or more than 12 ahead, bad JSON, an empty object, a value that isn't a string of digits or is over ₹1,00,00,000 (`BUDGET_MAX`), or an amount for a category that is neither in Settings nor already budgeted (blank values for those are ignored).
  - After an expense is saved, `expenses.js` calls `window.budgets.afterExpenseSaved(category, date)`, which reloads this month's figures and shows a toast when that category has just reached 80% or gone over; after an Excel import it calls `window.budgets.reload()`. Expenses added through the API or the iPhone import count as soon as the page loads.
- **Income page** (`Income.html` + `static/js/income.js`, sidebar link above Expenses): cards for this month, this year, the monthly average and all time; an entry form (amount in whole rupees, date received from 2000 up to today, source from Settings, note; the source stays selected after a save); all entries, sortable and paged, with delete (`window.confirm`); and the monthly chart. `/save_income` (POST `IncomeDate`, `Amount`, `Source`, `Note`) returns `"error"` when logged out, when the date isn't `YYYY-MM-DD`, is before 2000 or in the future, when the amount isn't a whole number above 0, or when the source isn't one of the user's. `/delete_income` (POST `Id`) removes only the user's own entry.
- **Cash flow page** (`CashFlow.html` + `static/js/cashflow.js`, sidebar link below Savings): read-only, built from `/getcashflow`. The JSON has `today` (`{year, month}`), `cards` (`month`, `year`, `all`: each a `summarise` result), `years` (`{"YYYY": {months: [12 summaries, each with `month` and `future`], total}}`, from the first year with any record to the last, this year always included, years in between as zeros) and `yearly` (one summary per year with `year`, oldest first). The page has This month / This year / All time buttons for the four cards (Income, Expenses with % of income, Saved with savings rate, Left over), a note that "left over" isn't a bank balance, a year picker with the monthly chart and a table (newest month first, months with nothing recorded and future months left out, a total row), and the yearly chart and table. Without income, "left over" and rates show "–" rather than a negative; rows where it's negative are tinted red (`cashflow-table`, `cashflow-short`, `cashflow-total` in `app.css`).
- **Places page** (`Places.html` + `static/js/places.js`): counts of places visited, countries and wish list; a zoomable map (Leaflet 1.9.4 and markercluster 1.5.3 from a CDN with SRI, OpenStreetMap tiles) with filters for status, year and visit type; a form to add or edit a place, choosing the spot by searching or clicking the map (OpenStreetMap Nominatim, called from the browser only on a button press or click); and the list of places with their visits. Visit dates run from 1900 to today. Map views and search text go to OpenStreetMap; saved names, dates and notes don't.
- **Expenses page** (`Expenses.html` + `static/js/expenses.js`): stat cards (this month, today, monthly average for completed months this year; the handler passes `CurrentMonthAmount`, `TodayAmount`, `MonthlyAverage`, `MonthLabel`, `Categories`), the entry form (`/save_expense`), this month's transactions loaded on page load (`/getcurrentmonthexpensedetails`, records separated by `` `^` ``), sortable by Date (newest first by default), Category, Description or Amount, 20 rows per page, with the footer total and stat cards covering all pages, Excel import in a modal (`/upload_expenses`, results shown inline), and the trend chart on demand (see Charts). Expense dates must be from 1 Jan 2000 to 366 days ahead (`Common.is_plausible_expense_date`), checked by the form, `/save_expense`, the Excel upload and the API.
- **Books page** (`Books.html` + `static/js/books.js`): the handler sorts books newest-first by `StartDate`, maps the `9999-12-31` "still reading" `EndDate` to `""`, adds `Days` (reading time, inclusive) for finished books, and passes `Books`, `ReadingCount`, `FinishedThisYear`, `FinishedTotal`. The page has stat cards; a list with status pills, All/Reading/Finished filters and search (both client-side); sorting by Book, Status, Started or Finished (newest start first by default; a book still being read counts as the latest finish) with 20 rows per page, where `books.js` passes the server-rendered rows to `createTableView` and keeps only the current page in the table; one add/edit modal (`/getbookone` to prefill, `/savebook` to save, with an empty `hiddenbookid` meaning a new book); and delete through a confirmation modal (`/deletebook`). After a save or delete the page reloads and shows the toast via `appToastAfterReload`.
- **Movies page** (`Movies.html` + `static/js/movies.js`): the handler only passes the Settings lists (`movie_types`, `movie_languages`); if either is empty, the page shows a warning and disables "Add movie". The JS loads every movie once from `/viewallmovies` and builds everything from that: the four stat cards (watched this month; this year up to today; watched overall; watchlist, matching the `MoviesModel` count definitions), the Watched / Watchlist / All tabs, and search. The table sorts by Movie, Status or Date (newest first by default) and shows 20 rows per page (`createTableView`); changing the tab, search or sort goes back to page 1. The add modal posts to `/save_movie`. That endpoint treats the mere presence of a `watched` field as "already watched", so the form disables its hidden `watched` input for watchlist entries. After a save the list and stats reload without a page refresh. There are no edit or delete endpoints for movies. `/viewmoviestowatch` is no longer called by the UI (the watchlist is filtered client-side) but is kept.
- **Journal page** (`Journal.html` + `static/js/journal.js`): notes are shown as a card grid, newest first by `UpdatedDate` (falling back to `CreatedDate`), with ties broken by `_id`. The handler passes `journal_records` (subject, a 240-character `preview`, `sensitive`, `important`, `updated`, `ObjectId`) and `important_count`, and reads optional fields with `.get()` because older records lack `PriorityLevel`, `EncodedInformation` and `UpdatedDate`. There are All/Important filters and search over subject and preview (client-side). Clicking a card opens the editor modal: `/getjournalone` (POST `ObjectId`) loads the full note, and `/createjournal` or `/updatejournal` saves it. Delete works from the card or the editor, through a confirmation modal (`/delete_journal_one`, POST `objectid`). After a save or delete the page reloads and shows the toast via `appToastAfterReload`.
  - **"Sensitive" = `EncodedInformation`.** Despite the field name, notes are **never encoded or encrypted**. The flag only stops the note's text being sent to the list page (the card shows "Sensitive note"). The form field is the `encode_data` checkbox, and its presence means true, on both create and update.
  - `/getjournalone` returns the stored `PriorityLevel` and `EncodedInformation`; it used to hard-code `Normal`/`False`, which reset priority on edit. `JournalModel.updateJournal` sets `PriorityLevel`, `EncodedInformation` and `UpdatedDate` (today).
- **Reminders page** (`Reminders.html` + `static/js/reminders.js`): the template is static and the list loads by AJAX from `/getallreminders`, which returns JSON records separated by `` `^` `` (an empty string when there are none or when logged out). The page shows Overdue / Due in the next 30 days / All counts, Upcoming / Overdue / All filters and search over name and notes (all client-side), with due dates shown as a status pill plus a relative time. "New reminder" opens a modal whose preview shows the date that will be saved; the JS mirrors `getReminderDate`. Delete goes through a confirmation modal (`/delete_reminder_one`, POST `_id`), and the list reloads in place without a page reload.
  - `/savereminder` validates on the server (non-blank name, `YYYY-MM-DD` start date, whole-number interval of 1 or more, `IntervalType` of `Days`/`Months`/`Year`) and returns `"error"` instead of raising a 500. `/delete_reminder_one` returns the Model's real result; it used to always return `"success"`.
  - `ReminderModel.getReminderDate` adds calendar months and years with `dateutil.relativedelta`, clamping to the month end (31 Jan + 1 month = 28 Feb). It used to add 30 or 365 days, so dates drifted. It no longer writes a module-level global.
- **Learnings page** (`Learning.html` + `static/js/learnings.js`): the handler loads this year's learnings with `getLearningsForCurrentYear` (one query; this month's rows are derived from it) and passes `Learnings` (newest first, each with `Subject`, `LearnedDate` as `YYYY-MM-DD`, and `ThisMonth`), `ThisMonthCount`, `ThisYearCount`, `ActiveMonths` (months this year with at least one learning) and `MonthName`. The page has stat cards, an inline "What did you learn today?" form, and a This month / This year filter with search (client-side). The form posts `Subject` to `/savelearning`; after a save the page reloads and shows the toast via `appToastAfterReload`. Earlier years aren't shown, and there are no edit or delete endpoints.
  - `/savelearning` strips the subject and returns `"error"` when logged out or when `Subject` is missing or blank. It used to raise a 500 in the first two cases and save blank subjects. `LearnedDate` is today at midnight.
  - `LearningsModel.getLearningsForCurrentMonth` is no longer called (the page derives the month from the year query); it's kept.
- **Health page** (`Health.html` + `static/js/health.js` for exercise, `static/js/sickness.js` for sickness). Exercise: the handler calls `HealthModel.get_exercise_dates` for 1 Jan last year through today, and passes `ExerciseDates` (sorted `YYYY-MM-DD` strings), `Today` and `RangeStart`. The template puts these in `data-` attributes on `#health-page`, and the JS builds everything from them: stat cards (days this month out of days so far, days this year, current streak), and a Monday-first month calendar that goes back to `RangeStart`. The streak counts consecutive logged days ending today, or yesterday if today isn't logged yet. The "Log exercise" form (date, default today, `max` today) posts `ExerciseDate` to `/updateExerciseStatus`; on success the stats and calendar update in place, without a reload. A day that's already logged is reported without posting. There's no way to un-log a day. The monthly exercise chart is shown only on the Summary page.
  - `/updateExerciseStatus` returns `"error"` when logged out, when `ExerciseDate` is missing or not `YYYY-MM-DD`, or when it's in the future. It used to write a record with an empty `UserId` when logged out and raise a 500 on a missing or bad date.
  - `HealthModel.get_exercise_dates(userid, start_date, end_date)` returns the `RecordDate`s with `ExerciseStatus: True` in the range (inclusive), oldest first. It always gets explicit dates, so it isn't affected by the import-time `current_date` known issue.
  - **Sickness** (below the exercise log): a form to log or edit an illness, the history (newest start first, with length in days, severity, ongoing, couldn't-walk and hospitalised markers, edit and delete) and the yearly chart (see Charts). `sickness.js` loads everything from `/getsickness` and reloads it after a save or delete, without a page reload. Delete asks through `window.confirm`.
  - **Weight** (between the exercise log and sickness, `static/js/weight.js`): three summary cards, quick entry (date defaults to today), the last seven readings with delete, the goal form and progress, and the trend chart. A change of 3 kg or more from a reading in the previous 14 days asks for confirmation (in the browser only, `window.confirmWeight` in `app.js`, shared with the Summary card).
  - `/save_weight` (POST `Date`, `Weight`) replaces any reading for that day. It returns `"error"` when logged out, when the date isn't `YYYY-MM-DD`, is before 1900 or in the future, or the weight isn't between 20 and 300 kg. `/delete_weight` takes `Date`.
  - `/save_weight_goal` (POST `TargetWeight`, optional `TargetDate` after today). The direction (lose or gain) follows from the target and the current 7-day average, saved as `StartWeight`. A new target restarts from today; changing only the date keeps the start. It returns `"error"` with no readings or a target equal to the current average. Progress uses the average ending at the latest reading. `/delete_weight_goal` removes it.
  - `/save_sickness` (POST `Id`, `Illness`, `StartDate`, `EndDate`, `Severity`, `AbleToWalk` and `Hospitalised` as `yes`/`no`, `Notes`) collapses whitespace in `Illness` and returns `"error"` when logged out, when `Illness` is blank or over 100 characters (`ILLNESS_MAX`), when a date isn't `YYYY-MM-DD`, is before 1900 or in the future, or `EndDate` is before `StartDate`, when a choice isn't one of the allowed values, or when `Id` isn't one of the user's records. A blank `EndDate` means still ill. `/delete_sickness` (POST `Id`) removes only the user's own record.
- **Feelings page** (`Feelings.html` + `static/js/feelings.js`): a mood log with one record per day, for today or any earlier day, each with an optional note. The five-level scale is the `MOODS` list in `Controller.py` (`great`, `good`, `okay`, `low`, `bad`, best first, each with a label and emoji). It's part of the feature rather than a user-configurable list, so it isn't in Settings. Records saved before the scale existed hold `happy` or `sad`; `LEGACY_MOODS` shows them as `good` and `low` without rewriting them. Unknown values are skipped.
  - The handler loads all of the user's records up to today with `FeelingsModel.get_feelings` and passes `Moods`, `EntriesJson` (a JSON object `{"YYYY-MM-DD": {"mood", "note"}}`, put in a `data-` attribute on `#feelings-page`; the templator escapes it), `Today`, `RangeStart` (1 Jan last year, or the first month with an entry if that's earlier) and `NoteMax`.
  - The JS builds the stat cards (days logged this month out of days so far, good-or-great days this month, the most frequent mood this month with ties going to the better mood), the form, a month calendar coloured by mood (a dot marks days with a note), and a "Notes in <month>" list for the month on screen. Clicking a calendar day or a note, or changing the date field, loads that day into the form (its mood and note, or an empty form). The form posts `FeltDate`, `Feeling` and `Note` to `/savefeeling`; the page updates in place without a reload.
  - `/savefeeling` returns `"error"` when logged out, when `Feeling` isn't one of the five values (so `happy`/`sad` are no longer accepted), when `FeltDate` isn't `YYYY-MM-DD` or is in the future, or when the trimmed note is over 280 characters (`FEELING_NOTE_MAX`). A missing `FeltDate` means today. It upserts the day's record, setting `Note` or removing it when the note is blank, and returns `"success"` only when the write is acknowledged. It used to raise a 500 when logged out or when `Feeling` was missing, stored any value, and could only save today.
  - `FeelingsModel.get_feelings(userid, start_date=None, end_date=None)` returns `{FeltDate, Feelings, Note}` dicts in the range (inclusive; either bound may be `None`), oldest first. The Summary page calls it for today only, to show today's mood.
- **Settings page** (`Settings.html` + `static/js/settings.js`, sidebar link under "Manage"): one card per list in `SETTING_LISTS` (income sources, savings types, expense categories, movie types, movie languages), each with an add form and a chip per value with a remove button. The handler reads each list with `get_settings` and passes `module`, `attribute`, `title`, `hint`, `icon`, `placeholder` and `values`; values appear in insertion order. Adds and removes update the page in place, with toasts, no reload.
  - `/addsetting` (POST `Module`, `Attribute`, `Content`) collapses runs of whitespace in `Content` and returns `"success"`, `"exists"` (same value ignoring case) or `"error"` (logged out, a `Module`/`Attribute` pair not in `SETTING_LISTS`, or `Content` blank or over 40 characters, `SETTING_VALUE_MAX`). `/deletesetting` takes the same fields and returns `"success"` or `"error"` (including when the value wasn't there).
  - Removing a value only takes it off the drop-down: saved income, expenses, savings and movies keep their category, type or language.
- The month calendar (`app-cal`, `app-cal-head`, `app-cal-grid`, `cal-day` with `is-done`/`is-today`/`is-future`/`is-selected`/`mood-*` modifiers in `app.css`) is shared by Health and Feelings. Days are `<span>`s on Health and `<button>`s on Feelings, where they can be clicked. `app.css` is cache-busted with `?v=` in `AppLayout.html`; bump it when a class is renamed or removed.
- To add a page: a handler that returns `render_app.<Template>(...)`, a template built from the `app-*` building blocks (with an `app-empty-page` logged-out state), its JS in `static/js/<page>.js`, and any page-specific styles in `app.css`.

The legacy Bootstrap 4 layout (`MainLayout.html`, the `render` renderer, `static/css/common.css`, Font Awesome 4.7) was removed once every page had moved, along with the unused stock images in `static/Common/`. The UI uses Bootstrap Icons and no image files.

## Dependencies and environment
- Python 3.11 venv in `venv/` (checked into the working tree, not git). Key packages: web.py, Flask, python-dateutil (installed with pandas; used by `ReminderModel`), flask_wtf, pymongo, pandas + openpyxl (Excel), numpy, bcrypt, humanize, requests. The browser loads Chart.js from a CDN on the Summary, Expenses, Savings, Income, Cash flow and Health pages, and Leaflet on the Places page. The Places map and search need an internet connection (OpenStreetMap).
- Runtime dependencies are pinned in `requirements.txt`; `requirements-dev.txt` adds pytest and ruff. `venv/` also inherits system site-packages, so it holds much more than the app needs, and its `activate` script points at the pre-rename path (use `venv/bin/python`).
- Don't install the PyPI `bson` package in a new environment: it clashes with pymongo's `bson`.
- Lint: `venv/bin/python -m ruff check .`, configured in `ruff.toml` (ruff's standard rules `E4`, `E7`, `E9`, `F`; no formatter).
- CI: `.github/workflows/ci.yml` runs `ruff check` and pytest on Python 3.11 for every pull request and push to `master`.
- MongoDB must be running locally on the default port.
- `LookAtYou_Server.bat` is the legacy Windows launcher (`pythonw Controller.py 8081`), from before the LookAtYou → TrackItEasy rename.

## Demo data
`scripts/seed_demo_data.py` writes ten calendar years of made-up records, ending on the day it runs, for the user `John` only: books, expenses, feelings, health, journal, learnings, movies, reminders, income, savings, budgets, places, sickness, and weight readings with a goal, plus any missing Settings values (including the default income sources and savings types). Exercise isn't logged on sick days, and this month's budgets for Food and Family are set from the spending so that one shows as close to its limit and one as over. It first copies John's existing records to a new `DemoBackup_<timestamp>` database, then replaces them; `--restore <database>` puts a copy back. Passwords aren't touched. It writes to MongoDB through the Models' collections.

## Tests
Run `venv/bin/python -m pytest` (config in `pytest.ini`).
- `tests/conftest.py` replaces `pymongo.MongoClient` with the in-memory fake in `tests/fake_mongo.py` before any app module is imported, and keeps sessions in memory, so tests don't touch MongoDB or `sessions/`.
- The fake supports only the queries the Models use. It doesn't run aggregation pipelines (set `aggregate_rows` on a collection), so aggregate results aren't verified against MongoDB.
- `test_models.py` covers date helpers, settings, passwords and expense totals; `test_app.py` covers page rendering, input validation, login (including separate sessions per browser), CSRF protection and the Excel upload; `test_api.py` covers the Flask API; `test_savings.py`, `test_income.py`, `test_places.py` and `test_sickness.py` cover those features' endpoints, validation and per-user access (plus savings and income totals and sick-day counting); `test_weight.py` covers weight readings, averages, goal progress and the endpoints' validation; `test_budgets.py` covers budget history, the overview, the budget endpoints' validation and the Summary alert; `test_cashflow.py` covers the cash flow figures (`summarise`, `combine`, reading the three collections) and its endpoints; `test_import.py` covers `Client/ImportExpenses.py` with a stand-in for the API.
- Page JavaScript isn't tested.

## Known issues (not yet fixed; don't fix incidentally)
- `BookModel`, `ExpenseModel`, `JournalModel`, `MoviesModel` and `ReminderModel` use bare `except:`, which hides unexpected errors. `ruff.toml` exempts these files from `E722`.
- The web app listens on all network interfaces over plain HTTP.
- The Flask API has no authentication; any caller can act as any `UserId`.
- The Summary "Movies by type" chart counts watchlist entries too; the other movie charts count watched movies only.
- The Summary "Movies per month" chart leaves out 31 December (`$lt` in `MoviesModel.get_count_per_month`).
- Some code paths store `Amount` with `int()`, which drops the decimals.
- `HealthModel` computes `current_date` once at import time and uses it as a default argument.
- Without budgets, the Summary expense warning compares this month's spend with the monthly average and last month minus 5,000. When either is 0 (January, a new account, or a month with no spending), any spending at all triggers the warning. Users with budgets this month get the budget alert instead.
- Journal "sensitive" notes (`EncodedInformation`) are stored as plain text in MongoDB. The UI says so; real encryption would be a separate change.
- Reminders are one-off: `ReminderDate` is computed once on save (`StartDate` + interval) and never rolls forward to the next occurrence after it passes, so a past reminder stays overdue until deleted. `ReminderId` is a random 1–100 number (not unique); no page shows it any more.
- User IDs are case-sensitive, so "Ajith" and "ajith" can be registered as separate accounts. There's no way to change a password or delete an account in the app.

## Keeping this document current
After every change to the repository, compare the change with this document and update any section it affects, in the same commit or PR:
- Routes or handlers → Routes table and the relevant section
- Model methods, collections, fields, indexes → Models table / Dates
- Settings modules or attributes → Settings table
- New or renamed charts → Charts
- API endpoints, request or response shapes → Expense REST API
- Processes, dependencies, run commands → Overview, Dependencies, `requirements.txt`, and the run commands in `CLAUDE.md`
- Test setup or coverage → Tests
- Lint rules or CI → Dependencies and environment
- A known issue fixed or found → Known issues
- A modernization item started or finished (for example a page moved to `AppLayout`) → also update its status in `docs/MODERNIZATION_PLAN.md`

If nothing in this document is affected, say so explicitly when reporting the change.
