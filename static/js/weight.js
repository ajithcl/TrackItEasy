// Weight section of the Health page (Views/Templates/Health.html). Requires jQuery and app.js.
(function () {
    "use strict";

    var data = {entries: [], goal: null};
    var range = 90;        // days shown in the chart; 0 = everything
    var chart = null;
    var today;             // "YYYY-MM-DD", from the server

    function byId(id) { return document.getElementById(id); }
    function kg(value) { return Number(value).toFixed(1) + " kg"; }
    function parseIso(iso) {
        var p = String(iso).split("-").map(Number);
        return Date.UTC(p[0], p[1] - 1, p[2]);
    }
    function addDays(iso, n) { return new Date(parseIso(iso) + n * 86400000).toISOString().slice(0, 10); }

    function entryOn(day) { return data.entries.find(function (e) { return e.date === day; }); }

    function lastBefore(day) {
        for (var i = data.entries.length - 1; i >= 0; i--) {
            if (data.entries[i].date < day) { return data.entries[i]; }
        }
        return null;
    }

    function renderStats() {
        byId("weight-week").textContent = data.week === null ? "–" : kg(data.week);
        [["weight-vs-week", data.last_week], ["weight-vs-month", data.month_ago]].forEach(function (pair) {
            var text = "–";
            if (data.week !== null && pair[1] !== null) {
                var change = data.week - pair[1];
                text = (change > 0.05 ? "+" : change < -0.05 ? "−" : "±") + kg(Math.abs(change));
            }
            byId(pair[0]).textContent = text;
        });
    }

    function renderHint() {
        var day = byId("weight-date").value;
        var here = entryOn(day);
        var before = lastBefore(day);
        var text = [];
        if (here) { text.push("Already logged " + kg(here.weight) + ". Saving replaces it."); }
        if (before) { text.push("Previous: " + kg(before.weight) + " on " + window.formatDate(before.date) + "."); }
        byId("weight-hint").textContent = text.join(" ");
    }

    function renderRecent() {
        var rows = data.entries.slice(-7).reverse();
        byId("weight-recent").innerHTML = rows.map(function (e) {
            return '<li class="list-group-item d-flex justify-content-between align-items-center" data-date-key="' +
                window.escapeHtml(e.date) + '"><span class="small text-secondary">' +
                window.escapeHtml(window.formatDate(e.date)) + '</span><span><span class="fw-semibold">' + kg(e.weight) +
                '</span><button type="button" class="btn btn-icon btn-sm text-danger ms-2" aria-label="Delete" title="Delete">' +
                '<i class="bi bi-trash"></i></button></span></li>';
        }).join("") || '<li class="list-group-item text-center text-secondary">No readings yet.</li>';
    }

    function renderGoal() {
        var goal = data.goal;
        byId("weight-goal-remove").classList.toggle("d-none", !goal);
        byId("weight-goal-target").value = goal ? goal.target : "";
        byId("weight-goal-date").value = goal ? goal.target_date : "";
        byId("weight-goal-progress").classList.toggle("d-none", !goal);
        if (!goal) { return; }

        var verb = goal.direction === "loss" ? "lost" : "gained";
        byId("weight-goal-bar").style.width = goal.percent + "%";
        byId("weight-goal-bar").parentNode.setAttribute("aria-valuenow", goal.percent);
        var text = goal.reached ? "Goal reached: " + kg(goal.target) + "." :
            goal.done < 0 ? kg(-goal.done) + " the other way since " + window.formatDate(goal.start_date) +
                ", " + kg(goal.left) + " to go." :
                Number(goal.done).toFixed(1) + " of " + kg(goal.total) + " " + verb + ", " + kg(goal.left) + " to go.";
        byId("weight-goal-text").textContent = text;

        var pace = [];
        if (goal.needed_per_week !== null) {
            pace.push("Needed: " + goal.needed_per_week + " kg a week by " + window.formatDate(goal.target_date) + ".");
        } else if (!goal.reached && goal.target_date && goal.target_date <= today) {
            pace.push("The target date has passed.");
        }
        if (!goal.reached && goal.actual_per_week !== null) {
            var actual = goal.actual_per_week;
            pace.push("Last 4 weeks: " + Math.abs(actual) + " kg a week " +
                (actual < 0 ? "away from" : "towards") + " the goal.");
        }
        byId("weight-goal-pace").textContent = pace.join(" ");
    }

    function drawChart() {
        if (!window.Chart) { return; }
        if (chart) { chart.destroy(); chart = null; }
        var first = range ? addDays(today, 1 - range) : (data.entries.length ? data.entries[0].date : today);
        var byDate = {};
        data.entries.forEach(function (e) { byDate[e.date] = e; });
        var days = [];
        for (var d = first; d <= today; d = addDays(d, 1)) { days.push(d); }
        function series(field) { return days.map(function (d) { return byDate[d] ? byDate[d][field] : null; }); }

        var datasets = [
            {label: "7-day average", data: series("average"), borderColor: "#5b5bd6", backgroundColor: "#5b5bd6",
                borderWidth: 2, pointRadius: 0, spanGaps: true},
            {label: "Daily", data: series("weight"), showLine: false, backgroundColor: "rgba(91, 91, 214, 0.3)",
                borderColor: "rgba(91, 91, 214, 0.3)", pointRadius: range === 90 ? 3 : 1.5}
        ];
        if (data.goal) {
            datasets.push({label: "Target", data: days.map(function () { return data.goal.target; }),
                borderColor: "#00b894", backgroundColor: "#00b894", borderDash: [6, 4], borderWidth: 2, pointRadius: 0});
        }
        chart = new window.Chart(byId("weight-canvas"), {
            type: "line",
            data: {labels: days, datasets: datasets},
            options: {
                maintainAspectRatio: false,
                animation: false,
                interaction: {mode: "index", intersect: false},
                scales: {
                    x: {grid: {display: false}, ticks: {autoSkip: true, maxTicksLimit: 6, maxRotation: 0,
                        callback: function (value) { return window.formatDate(days[value]); }}},
                    y: {border: {display: false}, ticks: {callback: function (value) { return value + " kg"; }}}
                },
                plugins: {
                    legend: {position: "bottom", labels: {usePointStyle: true, padding: 16}},
                    tooltip: {callbacks: {
                        title: function (items) { return window.formatDate(items[0].label); },
                        label: function (item) { return item.dataset.label + ": " + kg(item.parsed.y); }
                    }}
                }
            }
        });
    }

    function load() {
        $.ajax({url: "/getweight", type: "GET", cache: false, dataType: "json"})
            .done(function (result) {
                data = result;
                renderStats();
                renderHint();
                renderRecent();
                renderGoal();
                drawChart();
            })
            .fail(function () { window.appToast("Couldn't load your weight history.", "danger"); });
    }

    function send(url, values, success, failure, button, done) {
        window.setBusy(button, true);
        $.ajax({url: url, type: "POST", data: values})
            .done(function (result) {
                if (result !== "success") {
                    window.appToast(failure, "danger");
                    return;
                }
                window.appToast(success, "success");
                if (done) { done(); }
                load();
            })
            .fail(function () { window.appToast(failure, "danger"); })
            .always(function () { window.setBusy(button, false); });
    }

    $(function () {
        var form = byId("weight-form");
        if (!form) { return; } // logged-out view
        today = byId("weight-date").max;
        byId("weight-date").addEventListener("change", renderHint);

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            var day = byId("weight-date").value;
            var value = Number(byId("weight-value").value);
            if (!window.confirmWeight(value, lastBefore(day), day)) { return; }
            send("/save_weight", $(form).serialize(), "Weight saved.", "Couldn't save that. Please check the details.",
                byId("weight-save-btn"), function () {
                    byId("weight-value").value = "";
                    form.classList.remove("was-validated");
                });
        });

        byId("weight-goal-form").addEventListener("submit", function (e) {
            e.preventDefault();
            var goalForm = e.target;
            if (!goalForm.checkValidity()) {
                goalForm.classList.add("was-validated");
                return;
            }
            send("/save_weight_goal", $(goalForm).serialize(), "Goal saved.",
                "Couldn't save the goal. Log a weight first, and pick a target different from your current weight.",
                byId("weight-goal-save"), function () { goalForm.classList.remove("was-validated"); });
        });

        byId("weight-goal-remove").addEventListener("click", function () {
            if (window.confirm("Remove your weight goal?")) {
                send("/delete_weight_goal", {}, "Goal removed.", "Couldn't remove the goal.");
            }
        });

        byId("weight-recent").addEventListener("click", function (e) {
            if (!e.target.closest("button")) { return; }
            var day = e.target.closest("[data-date-key]").dataset.dateKey;
            if (window.confirm("Delete the reading for " + window.formatDate(day) + "?")) {
                send("/delete_weight", {Date: day}, "Reading deleted.", "Couldn't delete it.");
            }
        });

        byId("weight-range").addEventListener("click", function (e) {
            var button = e.target.closest("[data-days]");
            if (!button) { return; }
            range = Number(button.dataset.days);
            this.querySelectorAll("[data-days]").forEach(function (b) {
                b.classList.toggle("active", b === button);
                b.setAttribute("aria-pressed", b === button);
            });
            drawChart();
        });

        load();
    });
})();
