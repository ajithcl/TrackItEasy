<div align="center">

# 📊 TrackItEasy

### Your money, habits, reading, movies and memories, in one place.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![web.py](https://img.shields.io/badge/web.py-0.62-222222)
![Flask](https://img.shields.io/badge/Flask-REST_API-000000?logo=flask)
![MongoDB](https://img.shields.io/badge/MongoDB-storage-47A248?logo=mongodb&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)
[![CI](https://github.com/ajithcl/TrackItEasy/actions/workflows/ci.yml/badge.svg)](https://github.com/ajithcl/TrackItEasy/actions/workflows/ci.yml)

![Summary dashboard](docs/screenshots/summary.png)

</div>

> All screenshots show **John**, an imaginary user, with made-up data.

## 💡 The story

TrackItEasy started years ago as a personal learning project, built in bits and pieces. With the help of agentic development it has since been redesigned and hardened into the app I had wanted from the start.

## ✨ What you can do

| | Module | Highlights |
|---|---|---|
| 🏠 | **Summary** | Month's spending, weekly budget left, reminders, streaks, weight and charts at a glance, plus a nudge when a backup is due |
| 🗂️ | **Medical records** | Visits, tests and vaccinations with prescriptions, bills and reports attached |
| 🗄️ | **Backup** | Download all your data and attachments as one ZIP and restore it, on Windows or macOS |
| 💰 | **Expenses** | Quick entry, Excel and iPhone Shortcut import, sortable list, monthly budgets per category, year-on-year trend |
| 📚 | **Books** | Reading log with status filters and search |
| 🎬 | **Movies** | Watch history, watchlist, thumbs up/down ratings and optional TMDB recommendations |
| 🏃 | **Health** | Exercise calendar and current streak, weight trend with a goal, plus an illness log with sick days by year |
| 😊 | **Feelings** | One mood a day, with notes, on a colour-coded calendar |
| 📝 | **Journal** | Notes with priority and hidden previews for sensitive ones |
| 🎓 | **Learnings** | Record what you learnt today |
| ⏰ | **Reminders** | Renewals and dates, with overdue and due-soon views |
| 🐷 | **Savings** | Deposits and withdrawals by type, monthly and yearly charts |
| 💵 | **Income** | Salary, interest, rent and other income by source, with a monthly chart |
| 🔁 | **Cash flow** | Income against expenses and savings by month and year, with savings rate and what's left over |
| 📍 | **Places** | Map of where you've lived and visited, and a wish list |
| ⚙️ | **Settings** | Your own income sources, expense categories, savings types, medical record types, movie types and languages; backup and restore |

## 📸 Take a tour

### 💰 Expenses
![Expenses page](docs/screenshots/expenses.png)

### 🎯 Budgets per category
![Monthly budgets on the Expenses page](docs/screenshots/budgets.png)

### 📈 Ten years of spending, compared
![Spending trend chart](docs/screenshots/expense-trend.png)

### 💵 Income
![Income page](docs/screenshots/income.png)

### 🔁 Cash flow
![Cash flow page](docs/screenshots/cashflow.png)

### 🗂️ Medical records and their papers
![Medical records page](docs/screenshots/medical.png)

### ⚖️ Weight trend and goal
![Weight trend on the Health page](docs/screenshots/weight.png)

### 🗄️ Backup and restore
![Backup and restore on the Settings page](docs/screenshots/backup.png)

### 📍 Everywhere you've been
![Places page with a world map](docs/screenshots/places.png)

<table>
<tr>
<td width="50%"><b>🐷 Savings</b><br><img src="docs/screenshots/savings.png" alt="Savings page"></td>
<td width="50%"><b>🤒 Sickness log</b><br><img src="docs/screenshots/sickness.png" alt="Illness history on the Health page"></td>
</tr>
<tr>
<td width="50%"><b>📚 Books</b><br><img src="docs/screenshots/books.png" alt="Books page"></td>
<td width="50%"><b>🎬 Movies</b><br><img src="docs/screenshots/movies.png" alt="Movies page"></td>
</tr>
<tr>
<td><b>🏃 Health</b><br><img src="docs/screenshots/health.png" alt="Exercise calendar"></td>
<td><b>😊 Feelings</b><br><img src="docs/screenshots/feelings.png" alt="Mood calendar"></td>
</tr>
<tr>
<td><b>📝 Journal</b><br><img src="docs/screenshots/journal.png" alt="Journal notes"></td>
<td><b>⏰ Reminders</b><br><img src="docs/screenshots/reminders.png" alt="Reminders list"></td>
</tr>
<tr>
<td><b>🎓 Learnings</b><br><img src="docs/screenshots/learnings.png" alt="Learnings page"></td>
<td><b>⚙️ Settings</b><br><img src="docs/screenshots/settings.png" alt="Settings page"></td>
</tr>
</table>

### 📱 Works on your phone too

<p align="center">
<img src="docs/screenshots/mobile-summary.png" width="30%" alt="Summary on a phone">
<img src="docs/screenshots/mobile-feelings.png" width="30%" alt="Feelings on a phone">
<img src="docs/screenshots/mobile-health.png" width="30%" alt="Health on a phone">
</p>

## 🚀 Getting started

You need Python 3.11 and MongoDB running locally on the default port.

```bash
git clone https://github.com/ajithcl/TrackItEasy.git
cd TrackItEasy
python3.11 -m venv venv
venv/bin/pip install -r requirements-dev.txt
venv/bin/python Controller.py 8081
```

Open <http://localhost:8081>, create an account, then add your expense categories and movie lists under **Settings**.

On Windows, use `venv\Scripts\python` and `venv\Scripts\pip`.

The app accepts connections from this computer only. To use it from a phone or another device on your network, add `--network` (the connection isn't encrypted).

<details>
<summary><b>Optional: expense REST API and tests</b></summary>

```bash
venv/bin/python -m API.ExpenseApi      # expense REST API on :5000
venv/bin/python Client/LoadExpense.py  # load expenses from Excel through the API
venv/bin/python Client/ImportExpenses.py <UserId>  # import expenses logged by the iPhone Shortcut
scripts/import_expenses.command [UserId]  # macOS: same import, starting and stopping the API itself (double-clickable)
venv/bin/python -m pytest              # tests (no MongoDB needed)
venv/bin/python -m pytest --cov=. --cov-branch --cov-report=term-missing  # test coverage
venv/bin/python scripts/seed_demo_data.py  # demo records for a user called John (replaces John's data in MongoDB)
venv/bin/python -m ruff check .        # lint
```

</details>

## 🧱 How it's built

```
Browser (Bootstrap 5, jQuery, Chart.js, Leaflet)
        │
   web.py app ──┐
                ├── Models ── MongoDB
   Flask API ───┘
```

- Passwords hashed with bcrypt, per-browser sessions and CSRF protection in the web app
- Lint and tests run on every pull request
- A review agent for Claude Code (`.claude/agents/code-reviewer.md`) checks changes, test coverage and docs
- Details in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

> ⚠️ **A personal project, meant to run on your own machine.** It is served over plain HTTP and the expense API has no authentication, so don't expose it to the internet.

## 🗓️ Milestones

| When | What |
|---|---|
| Dec 2026 | Redesign on Bootstrap 5, interactive charts, Settings page, CSRF protection, tests and CI, Savings, Places, sickness tracking, iPhone expense import, Income, Cash flow and budgets, weight tracking, Medical records, backup and restore |
| Mar–Aug 2026 | Expense REST API and Excel bulk upload |
| Jun 2025 | UI refresh |
| May 2024 | Renamed from LookAtYou to TrackItEasy |
| Apr 2024 | Configurable categories and movie types, movie summaries |
| Jan 2024 | Exercise tracking |
| Jul 2021 | Movies page |

<div align="center">

⭐ **If you like it, give the repository a star.**

</div>
