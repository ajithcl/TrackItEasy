// Cash flow page (Views/Templates/CashFlow.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
// Read-only: everything comes from /getcashflow (Models/CashFlowModel.py).
(function () {
    "use strict";

    var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
        "September", "October", "November", "December"];
    var COLORS = {income: "#00b894", expenses: "#ec4647", savings: "#257de0", rate: "#f2a600"};
    var data = null;    // the last /getcashflow answer
    var charts = {};

    function pct(value) {
        return value === null ? "&mdash;" : window.escapeHtml(value.toFixed(1)) + "%";
    }

    function money(value) {
        return value === null ? "&mdash;" : window.escapeHtml(window.formatINR(value));
    }

    function leftoverCell(value) {
        var tone = value === null ? "text-secondary" : value < 0 ? "text-danger" : "";
        return '<td class="text-end amount ' + tone + '">' + money(value) + "</td>";
    }

    function row(label, s, extraClass) {
        return '<tr class="' + (extraClass || "") + (s.leftover !== null && s.leftover < 0 ? " cashflow-short" : "") + '">' +
            '<td class="text-nowrap fw-medium">' + label + "</td>" +
            '<td class="text-end amount">' + (s.income ? money(s.income) : "&mdash;") + "</td>" +
            '<td class="text-end amount">' + money(s.expenses) + "</td>" +
            '<td class="text-end amount' + (s.savings < 0 ? " text-danger" : "") + '">' + money(s.savings) + "</td>" +
            leftoverCell(s.leftover) +
            '<td class="text-end">' + pct(s.savings_rate) + "</td>" +
            "</tr>";
    }

    function isEmpty(s) {
        return !s.income && !s.expenses && !s.savings;
    }

    function renderCards() {
        var period = document.querySelector('input[name="cf-period"]:checked').value;
        var s = data.cards[period];
        document.getElementById("cf-income").textContent = window.formatINR(s.income);
        document.getElementById("cf-expenses").textContent = window.formatINR(s.expenses);
        document.getElementById("cf-savings").textContent = window.formatINR(s.savings);
        var left = document.getElementById("cf-leftover");
        left.textContent = s.leftover === null ? "\u2013" : window.formatINR(s.leftover);
        left.classList.toggle("text-danger", s.leftover !== null && s.leftover < 0);

        var noIncome = s.income ? "" : "No income recorded";
        document.getElementById("cf-income-sub").innerHTML = s.income ? "&nbsp;" :
            'None recorded. <a href="/income">Add income</a>';
        document.getElementById("cf-expenses-sub").textContent = noIncome || s.expense_rate.toFixed(1) + "% of income";
        document.getElementById("cf-savings-sub").textContent = noIncome || "Savings rate " + s.savings_rate.toFixed(1) + "%";
        document.getElementById("cf-leftover-sub").textContent = noIncome ||
            (s.leftover < 0 ? "Spent and saved more than came in" : "Not spent or saved");
    }

    function axisOptions() {
        var compact = new Intl.NumberFormat("en-IN", {notation: "compact", maximumFractionDigits: 1});
        return {
            maintainAspectRatio: false,
            interaction: {mode: "index", intersect: false},
            scales: {
                x: {stacked: true, grid: {display: false}},
                y: {stacked: true, beginAtZero: true, border: {display: false},
                    ticks: {callback: function (v) { return "\u20b9" + compact.format(v); }}},
                rate: {position: "right", beginAtZero: true, grid: {display: false}, border: {display: false},
                    ticks: {callback: function (v) { return v + "%"; }}}
            },
            plugins: {
                legend: {position: "bottom", labels: {usePointStyle: true, padding: 16}},
                tooltip: {callbacks: {label: function (item) {
                    if (item.dataset.yAxisID === "rate") {
                        return " Savings rate: " + (item.raw === null ? "\u2013" : item.raw.toFixed(1) + "%");
                    }
                    return " " + item.dataset.label + ": " + window.formatINR(item.raw);
                }}}
            }
        };
    }

    // Income as one bar; expenses and savings stacked in a second bar beside it.
    function draw(name, labels, list) {
        if (!window.Chart) { return; }
        if (charts[name]) { charts[name].destroy(); }
        charts[name] = new window.Chart(document.getElementById(name + "-canvas"), {
            data: {
                labels: labels,
                datasets: [
                    {type: "line", label: "Savings rate", yAxisID: "rate", data: list.map(function (s) { return s.savings_rate; }),
                        borderColor: COLORS.rate, backgroundColor: COLORS.rate, spanGaps: false},
                    {type: "bar", label: "Income", stack: "in", data: list.map(function (s) { return s.income; }),
                        backgroundColor: COLORS.income},
                    {type: "bar", label: "Expenses", stack: "out", data: list.map(function (s) { return s.expenses; }),
                        backgroundColor: COLORS.expenses},
                    {type: "bar", label: "Savings", stack: "out", data: list.map(function (s) { return s.savings; }),
                        backgroundColor: COLORS.savings}
                ]
            },
            options: axisOptions()
        });
    }

    function renderYear() {
        var year = document.getElementById("cf-year").value;
        var info = data.years[year];
        var shown = info.months.filter(function (m) { return !m.future; });

        var body = document.getElementById("cf-month-body");
        var rows = shown.slice().reverse().filter(function (m) { return !isEmpty(m); });
        body.innerHTML = rows.length ? rows.map(function (m) {
            return row(window.escapeHtml(MONTHS[m.month - 1]), m);
        }).join("") : '<tr><td colspan="6" class="text-center text-secondary py-5">Nothing recorded in ' +
            window.escapeHtml(year) + ".</td></tr>";
        document.getElementById("cf-month-foot").innerHTML = rows.length ?
            row("Total " + window.escapeHtml(year), info.total, "cashflow-total") : "";

        draw("month", shown.map(function (m) { return MONTHS[m.month - 1].slice(0, 3); }), shown);
    }

    function renderYears() {
        var list = data.yearly;
        document.getElementById("cf-year-body").innerHTML = list.slice().reverse().map(function (s) {
            return row(window.escapeHtml(String(s.year)), s);
        }).join("");
        draw("year", list.map(function (s) { return String(s.year); }), list);
    }

    function render(answer) {
        data = answer;
        renderCards();

        var select = document.getElementById("cf-year");
        var chosen = select.value || String(data.today.year);
        var years = Object.keys(data.years).sort().reverse();
        select.innerHTML = years.map(function (y) { return "<option>" + window.escapeHtml(y) + "</option>"; }).join("");
        select.value = years.indexOf(chosen) === -1 ? String(data.today.year) : chosen;

        if (!window.Chart) {
            window.appToast("Couldn't load the chart library. Check your connection and reload.", "danger");
        }
        renderYear();
        renderYears();
    }

    $(function () {
        if (!document.getElementById("cf-year")) { return; } // logged-out view
        document.getElementById("cf-year").addEventListener("change", renderYear);
        document.querySelectorAll('input[name="cf-period"]').forEach(function (input) {
            input.addEventListener("change", renderCards);
        });
        $.ajax({url: "/getcashflow", type: "GET", cache: false, dataType: "json"})
            .done(render)
            .fail(function () { window.appToast("Couldn't load your cash flow.", "danger"); });
    });
})();
