// Savings page (Views/Templates/Savings.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    var COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
    var overview = null;    // the last /getsavings answer
    var view;               // sorting and paging (app.js createTableView)
    var charts = {};

    function todayIso() {
        var d = new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    function renderRows() {
        var body = document.getElementById("saving-body");
        if (!overview.entries.length) {
            view.apply([]);
            body.innerHTML = '<tr><td colspan="5" class="text-center text-secondary py-5">No savings recorded yet.</td></tr>';
            return;
        }
        body.innerHTML = view.apply(overview.entries).map(function (r) {
            return "<tr>" +
                '<td class="text-nowrap">' + window.escapeHtml(window.formatDate(r.SavingDate)) + "</td>" +
                '<td><span class="category-pill">' + window.escapeHtml(r.Type) + "</span></td>" +
                '<td class="text-secondary d-none d-sm-table-cell">' + (r.Note ? window.escapeHtml(r.Note) : "&mdash;") + "</td>" +
                '<td class="text-end amount' + (r.Amount < 0 ? " text-danger" : "") + '">' + window.formatINR(r.Amount) + "</td>" +
                '<td class="text-end"><button type="button" class="btn btn-icon btn-sm text-danger saving-remove" ' +
                'data-id="' + window.escapeHtml(r._id) + '" aria-label="Delete entry" title="Delete">' +
                '<i class="bi bi-trash"></i></button></td>' +
                "</tr>";
        }).join("");
    }

    function axisOptions(stacked) {
        var compact = new Intl.NumberFormat("en-IN", {notation: "compact", maximumFractionDigits: 1});
        return {
            maintainAspectRatio: false,
            interaction: {mode: "index", intersect: false},
            scales: {
                x: {stacked: stacked, grid: {display: false}},
                y: {stacked: stacked, beginAtZero: true, border: {display: false},
                    ticks: {callback: function (v) { return "\u20b9" + compact.format(v); }}}
            },
            plugins: {
                legend: {position: "bottom", labels: {usePointStyle: true, padding: 16}},
                tooltip: {callbacks: {label: function (item) {
                    return " " + item.dataset.label + ": " + window.formatINR(item.raw);
                }}}
            }
        };
    }

    function draw(name, config) {
        if (charts[name]) { charts[name].destroy(); }
        charts[name] = new window.Chart(document.getElementById(name + "-canvas"), config);
    }

    function drawMonths() {
        if (!window.Chart) { return; }
        var byType = overview.months[document.getElementById("saving-year").value] || {};
        draw("month", {
            type: "bar",
            data: {
                labels: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
                datasets: Object.keys(byType).sort().map(function (type, i) {
                    return {label: type, data: byType[type], backgroundColor: COLORS[i % COLORS.length]};
                })
            },
            options: axisOptions(true)
        });
    }

    function drawYears() {
        if (!window.Chart) { return; }
        draw("year", {
            data: {
                labels: overview.years.labels,
                datasets: [
                    {type: "line", label: "Accumulated", data: overview.years.accumulated,
                        borderColor: COLORS[1], backgroundColor: COLORS[1]},
                    {type: "bar", label: "Saved in the year", data: overview.years.values, backgroundColor: COLORS[0]}
                ]
            },
            options: axisOptions(false)
        });
    }

    function render(data) {
        overview = data;
        ["month", "year", "all"].forEach(function (key) {
            document.getElementById("stat-" + key).textContent = window.formatINR(data.totals[key]);
        });
        var count = data.entries.length;
        document.getElementById("saving-count").textContent = count + (count === 1 ? " entry" : " entries");
        renderRows();

        var select = document.getElementById("saving-year");
        var thisYear = String(new Date().getFullYear());
        var chosen = select.value || thisYear;
        var years = Object.keys(data.months);
        if (years.indexOf(thisYear) === -1) { years.push(thisYear); }
        years.sort().reverse();
        select.innerHTML = years.map(function (y) { return "<option>" + window.escapeHtml(y) + "</option>"; }).join("");
        select.value = years.indexOf(chosen) === -1 ? thisYear : chosen;

        if (!window.Chart) {
            window.appToast("Couldn't load the chart library. Check your connection and reload.", "danger");
        }
        drawMonths();
        drawYears();
    }

    function load() {
        $.ajax({url: "/getsavings", type: "GET", cache: false, dataType: "json"})
            .done(render)
            .fail(function () { window.appToast("Couldn't load your savings.", "danger"); });
    }

    function initForm() {
        var form = document.getElementById("saving-form");
        var dateInput = document.getElementById("saving-date");
        var saveBtn = document.getElementById("saving-save-btn");
        dateInput.value = dateInput.max = todayIso();

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            window.setBusy(saveBtn, true);
            $.ajax({url: "/save_saving", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result === "success") {
                        window.appToast("Entry saved.", "success");
                        form.reset();
                        form.classList.remove("was-validated");
                        dateInput.value = todayIso();
                        view.reset();
                        load();
                    } else {
                        window.appToast("Couldn't save the entry. Please check it and try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't save the entry. Please try again.", "danger"); })
                .always(function () { window.setBusy(saveBtn, false); });
        });
    }

    function initDelete() {
        document.getElementById("saving-body").addEventListener("click", function (e) {
            var button = e.target.closest(".saving-remove");
            if (!button || !window.confirm("Delete this entry?")) { return; }
            $.ajax({url: "/delete_saving", type: "POST", data: {Id: button.dataset.id}})
                .done(function (result) {
                    if (result !== "success") {
                        window.appToast("Couldn't delete the entry.", "danger");
                    }
                    load();
                })
                .fail(function () { window.appToast("Couldn't delete the entry.", "danger"); });
        });
    }

    $(function () {
        if (!document.getElementById("saving-form")) { return; } // logged-out view
        view = window.createTableView({
            head: document.querySelector("#saving-table thead"),
            pager: document.getElementById("saving-pager"),
            sort: {key: "date", dir: "desc"},
            columns: {
                date: {value: function (r) { return r.SavingDate; }, firstDir: "desc"},
                type: {value: function (r) { return r.Type; }},
                note: {value: function (r) { return r.Note; }},
                amount: {value: function (r) { return r.Amount; }, firstDir: "desc"}
            },
            onChange: renderRows
        });
        initForm();
        initDelete();
        document.getElementById("saving-year").addEventListener("change", drawMonths);
        load();
    });
})();
