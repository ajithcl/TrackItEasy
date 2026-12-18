#!/bin/bash
# Double-click in Finder to import the expenses logged by the iPhone Shortcut.
# Starts the expense API if it isn't running, imports, then stops the API it started.
# MongoDB must be running. Usage: import_expenses.command [user_id]

cd "$(dirname "$0")/.." || exit 1
user="${1:-Ajith}"

# AirPlay also listens on port 5000, so check that it's the Flask app that answers.
api_is_up() {
    curl -s -i -m 2 http://127.0.0.1:5000/api/expense/current_month/total | grep -qi "^Server: Werkzeug"
}

if ! api_is_up; then
    venv/bin/python -m flask --app API.ExpenseApi run --port 5000 >/dev/null 2>&1 &
    api_pid=$!
    trap 'kill "$api_pid" 2>/dev/null' EXIT
    for _ in {1..20}; do
        api_is_up && break
        sleep 0.5
    done
    if ! api_is_up; then
        echo "The expense API didn't start. Nothing was imported."
        exit 1
    fi
fi

venv/bin/python Client/ImportExpenses.py "$user"
