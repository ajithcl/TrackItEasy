// Budgets card and modal on the Expenses page (Views/Templates/Expenses.html).
// Requires jQuery, Bootstrap 5 and app.js. expenses.js calls window.budgets.afterExpenseSaved
// and window.budgets.reload after expenses change.
(function () {
    "use strict";

    var MONTHS_BACK = 11;      // the card's month list: this month and the 11 before it
    var MONTHS_AHEAD = 12;     // budgets can be set from this month up to a year ahead
    var ROUND_TO = 500;        // "Use my averages" rounds up to this
    var BUDGET_MAX = 10000000;

    var shown = null;          // the /getbudgets answer the card is showing
    var thisMonth = null;      // the latest answer for the current month, for the alerts

    function monthKey(date) {
        return date.getFullYear() + "-" + String(date.getMonth() + 1).padStart(2, "0");
    }

    function monthLabel(key) {
        var parts = key.split("-");
        return new Date(Number(parts[0]), Number(parts[1]) - 1, 1)
            .toLocaleDateString("en-GB", {month: "long", year: "numeric"});
    }

    function monthList(from, count, step) {
        var now = new Date();
        var list = [];
        for (var i = 0; i < count; i++) {
            list.push(monthKey(new Date(now.getFullYear(), now.getMonth() + from + i * step, 1)));
        }
        return list;
    }

    function fetchMonth(key) {
        return $.ajax({url: "/getbudgets", type: "GET", cache: false, dataType: "json", data: {Month: key}});
    }

    function inr(value) {
        return window.escapeHtml(window.formatINR(value));
    }

    // ---- The card ----

    var ORDER = {over: 0, near: 1, ok: 2};

    function barHtml(pct, status, pace) {
        var width = Math.min(pct, 100);
        var marker = pace > 0 && pace < 1 ?
            '<span class="budget-pace" style="left:' + (pace * 100).toFixed(1) + '%" title="How much of the month has gone"></span>' : "";
        return '<div class="budget-bar"><div class="budget-fill budget-' + status + '" style="width:' + width.toFixed(1) + '%"></div>' +
            marker + "</div>";
    }

    function detailText(r, data) {
        if (r.status === "over") {
            return '<span class="text-danger">Over by ' + inr(r.spent - r.budget) + "</span>";
        }
        if (!data.current) {
            return inr(r.left) + " under";
        }
        return inr(r.left) + " left" + (r.per_day ? " &middot; " + inr(r.per_day) + "/day for " + data.days_left +
            " day" + (data.days_left === 1 ? "" : "s") : "");
    }

    function rowHtml(r, data) {
        var pct = r.budget ? r.spent * 100 / r.budget : (r.spent > 0 ? 100 : 0);
        return '<div class="budget-row">' +
            '<div class="budget-row-head">' +
            '<span class="budget-name">' + window.escapeHtml(r.category) + "</span>" +
            '<span class="budget-figures"><span class="amount">' + inr(r.spent) + '</span> <span class="text-secondary">of ' +
            inr(r.budget) + "</span></span>" +
            "</div>" +
            barHtml(pct, r.status, data.current ? data.pace : 0) +
            '<div class="budget-detail">' + detailText(r, data) + "</div>" +
            "</div>";
    }

    function renderCard(data) {
        shown = data;
        var body = document.getElementById("budget-body");
        if (!data.has_budgets) {
            body.innerHTML = '<div class="text-center py-4">' +
                '<p class="text-secondary mb-3">' + (data.current ?
                    "Set monthly budgets to see how your spending compares." :
                    "No budgets were set for " + window.escapeHtml(data.label) + ".") + "</p>" +
                (data.current ? '<button class="btn btn-primary" type="button" data-budget-edit>Set budgets</button>' : "") +
                "</div>";
            return;
        }

        var budgeted = data.rows.filter(function (r) { return r.budget !== null; });
        budgeted.sort(function (a, b) {
            return ORDER[a.status] - ORDER[b.status] || (b.pct || 0) - (a.pct || 0);
        });
        var unbudgeted = data.rows.filter(function (r) { return r.budget === null && r.spent > 0; });
        var totalPct = data.total_budget ? data.total_spent * 100 / data.total_budget : 100;
        var totalLeft = data.total_budget - data.total_spent;

        body.innerHTML =
            '<div class="budget-total">' +
            '<div class="budget-row-head">' +
            '<span class="budget-name">Total</span>' +
            '<span class="budget-figures"><span class="amount">' + inr(data.total_spent) + '</span> <span class="text-secondary">of ' +
            inr(data.total_budget) + "</span></span></div>" +
            barHtml(totalPct, data.total_status, data.current ? data.pace : 0) +
            '<div class="budget-detail">' + (totalLeft < 0 ? '<span class="text-danger">Over by ' + inr(-totalLeft) + "</span>" :
                inr(totalLeft) + (data.current ? " left this month" : " under")) +
            (data.current && data.pace < 1 ? ' &middot; <span class="budget-pace-key"></span> ' +
                Math.round(data.pace * 100) + "% of the month gone" : "") + "</div>" +
            "</div>" +
            '<div class="budget-grid">' + budgeted.map(function (r) { return rowHtml(r, data); }).join("") + "</div>" +
            (unbudgeted.length ? '<p class="small text-secondary mb-0 mt-3">No budget: ' + unbudgeted.map(function (r) {
                return window.escapeHtml(r.category) + " " + inr(r.spent);
            }).join(", ") + "</p>" : "");
    }

    function loadCard() {
        var key = document.getElementById("budget-month").value;
        return fetchMonth(key)
            .done(function (data) {
                if (data.current) { thisMonth = data; }
                renderCard(data);
            })
            .fail(function () {
                document.getElementById("budget-body").innerHTML =
                    '<p class="text-secondary text-center py-4 mb-0">Couldn\u2019t load your budgets.</p>';
            });
    }

    // ---- Alerts when an expense takes a category past 80% or 100% ----

    function statusIn(data, category) {
        var row = data && data.rows.filter(function (r) { return r.category === category; })[0];
        return row ? row : null;
    }

    function afterExpenseSaved(category, dateIso) {
        var current = monthKey(new Date());
        var before = statusIn(thisMonth, category);
        fetchMonth(current).done(function (data) {
            thisMonth = data;
            if (document.getElementById("budget-month").value === current) { renderCard(data); }
            var after = statusIn(data, category);
            if (!after || String(dateIso).slice(0, 7) !== current) { return; }
            var was = before ? before.status : "ok";
            if (after.status === "over" && was !== "over") {
                window.appToast(category + " is now over its budget by " + window.formatINR(after.spent - after.budget) + ".", "danger");
            } else if (after.status === "near" && was === "ok") {
                window.appToast(category + " has used " + Math.round(after.pct) + "% of its budget.", "warning");
            }
        });
    }

    // ---- The modal ----

    function parseAmount(text) {
        text = text.trim();
        if (text === "") { return null; }
        return /^\d+$/.test(text) && Number(text) <= BUDGET_MAX ? Number(text) : NaN;
    }

    function updateTotal() {
        var total = 0;
        document.querySelectorAll("#budget-edit-body input").forEach(function (input) {
            var value = parseAmount(input.value);
            if (value) { total += value; }
        });
        document.getElementById("budget-edit-total").textContent = window.formatINR(total);
    }

    function fillModal(data) {
        var body = document.getElementById("budget-edit-body");
        var saveBtn = document.getElementById("budget-save-btn");
        // Your Settings categories, plus any old category that still has a budget (to clear it).
        var rows = data.rows.filter(function (r) { return r.listed || r.budget !== null; });
        if (!rows.length) {
            body.innerHTML = '<tr><td colspan="3" class="text-center text-secondary py-4">No expense categories yet. ' +
                'Add them on the <a href="/settings">Settings page</a>.</td></tr>';
            saveBtn.disabled = true;
            return;
        }
        saveBtn.disabled = false;
        body.innerHTML = rows.map(function (r, i) {
            var id = "budget-input-" + i;
            return "<tr>" +
                '<td><label for="' + id + '" class="mb-0">' + window.escapeHtml(r.category) + "</label>" +
                '<div class="small text-secondary d-sm-none">Avg ' + inr(r.avg3) + "</div></td>" +
                '<td class="text-end text-secondary amount d-none d-sm-table-cell">' + inr(r.avg3) + "</td>" +
                '<td><div class="input-group input-group-sm has-validation">' +
                '<span class="input-group-text">\u20b9</span>' +
                '<input type="text" inputmode="numeric" class="form-control" id="' + id + '" data-category="' +
                window.escapeHtml(r.category) + '" data-avg="' + Number(r.avg3) + '" value="' +
                (r.budget === null ? "" : Number(r.budget)) + '" placeholder="No budget" autocomplete="off">' +
                '<div class="invalid-feedback">Whole rupees, 0 or more.</div>' +
                "</div></td></tr>";
        }).join("");
        document.getElementById("budget-edit-income").textContent = window.formatINR(data.income_average);
        updateTotal();
    }

    function openModal() {
        var from = document.getElementById("budget-from");
        from.innerHTML = monthList(0, MONTHS_AHEAD + 1, 1).map(function (key) {
            return '<option value="' + key + '">' + window.escapeHtml(monthLabel(key)) + "</option>";
        }).join("");
        document.getElementById("budget-edit-body").innerHTML =
            '<tr><td colspan="3" class="text-center text-secondary py-4">Loading…</td></tr>';
        window.bootstrap.Modal.getOrCreateInstance(document.getElementById("budgetModal")).show();
        loadModalMonth();
    }

    function loadModalMonth() {
        fetchMonth(document.getElementById("budget-from").value)
            .done(fillModal)
            .fail(function () { window.appToast("Couldn't load your budgets.", "danger"); });
    }

    function saveModal(e) {
        e.preventDefault();
        var amounts = {};
        var valid = true;
        document.querySelectorAll("#budget-edit-body input").forEach(function (input) {
            var value = parseAmount(input.value);
            var bad = value !== null && isNaN(value);
            input.classList.toggle("is-invalid", bad);
            valid = valid && !bad;
            amounts[input.dataset.category] = input.value.trim();
        });
        if (!valid) {
            window.appToast("Check the highlighted amounts.", "warning");
            return;
        }
        var month = document.getElementById("budget-from").value;
        var saveBtn = document.getElementById("budget-save-btn");
        window.setBusy(saveBtn, true);
        $.ajax({url: "/save_budgets", type: "POST", data: {Month: month, Budgets: JSON.stringify(amounts)}})
            .done(function (result) {
                if (result === "success") {
                    window.bootstrap.Modal.getInstance(document.getElementById("budgetModal")).hide();
                    window.appToast("Budgets saved for " + monthLabel(month) + " onwards.", "success");
                    loadCard();
                } else {
                    window.appToast("Couldn't save the budgets. Please check them and try again.", "danger");
                }
            })
            .fail(function () { window.appToast("Couldn't save the budgets. Please try again.", "danger"); })
            .always(function () { window.setBusy(saveBtn, false); });
    }

    function initModal() {
        var body = document.getElementById("budget-edit-body");
        body.addEventListener("input", function (e) {
            e.target.classList.remove("is-invalid");
            updateTotal();
        });
        document.getElementById("budget-from").addEventListener("change", loadModalMonth);
        document.getElementById("budget-fill-btn").addEventListener("click", function () {
            body.querySelectorAll("input").forEach(function (input) {
                var avg = Number(input.dataset.avg);
                if (input.value.trim() === "" && avg > 0) {
                    input.value = Math.ceil(avg / ROUND_TO) * ROUND_TO;
                }
            });
            updateTotal();
        });
        document.getElementById("budget-form").addEventListener("submit", saveModal);
    }

    $(function () {
        var select = document.getElementById("budget-month");
        if (!select) { return; } // logged-out view
        select.innerHTML = monthList(0, MONTHS_BACK + 1, -1).map(function (key, i) {
            return '<option value="' + key + '">' + (i === 0 ? "This month" : window.escapeHtml(monthLabel(key))) + "</option>";
        }).join("");
        select.addEventListener("change", loadCard);
        document.getElementById("budget-card").addEventListener("click", function (e) {
            if (e.target.closest("#budget-edit-btn, [data-budget-edit]")) { openModal(); }
        });
        initModal();
        loadCard();
    });

    window.budgets = {afterExpenseSaved: afterExpenseSaved, reload: loadCard};
})();
