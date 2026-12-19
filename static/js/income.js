// Income page (Views/Templates/Income.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    var COLORS = ["#00b894", "#257de0", "#f2a600", "#6a4ce2", "#f47230", "#ee7fac", "#008a17", "#ec4647"];
    var overview = null;    // the last /getincome answer
    var view;               // sorting and paging (app.js createTableView)
    var chart = null;

    function todayIso() {
        var d = new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    function renderRows() {
        var body = document.getElementById("income-body");
        if (!overview.entries.length) {
            view.apply([]);
            body.innerHTML = '<tr><td colspan="5" class="text-center text-secondary py-5">No income recorded yet.</td></tr>';
            return;
        }
        body.innerHTML = view.apply(overview.entries).map(function (r) {
            return "<tr>" +
                '<td class="text-nowrap">' + window.escapeHtml(window.formatDate(r.IncomeDate)) + "</td>" +
                '<td><span class="category-pill">' + window.escapeHtml(r.Source) + "</span></td>" +
                '<td class="text-secondary d-none d-sm-table-cell">' + (r.Note ? window.escapeHtml(r.Note) : "&mdash;") + "</td>" +
                '<td class="text-end amount">' + window.formatINR(r.Amount) + "</td>" +
                '<td class="text-end"><button type="button" class="btn btn-icon btn-sm text-danger income-remove" ' +
                'data-id="' + window.escapeHtml(r._id) + '" aria-label="Delete entry" title="Delete">' +
                '<i class="bi bi-trash"></i></button></td>' +
                "</tr>";
        }).join("");
    }

    function drawMonths() {
        if (!window.Chart) { return; }
        var bySource = overview.months[document.getElementById("income-year").value] || {};
        var compact = new Intl.NumberFormat("en-IN", {notation: "compact", maximumFractionDigits: 1});
        if (chart) { chart.destroy(); }
        chart = new window.Chart(document.getElementById("month-canvas"), {
            type: "bar",
            data: {
                labels: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
                datasets: Object.keys(bySource).sort().map(function (source, i) {
                    return {label: source, data: bySource[source], backgroundColor: COLORS[i % COLORS.length]};
                })
            },
            options: {
                maintainAspectRatio: false,
                interaction: {mode: "index", intersect: false},
                scales: {
                    x: {stacked: true, grid: {display: false}},
                    y: {stacked: true, beginAtZero: true, border: {display: false},
                        ticks: {callback: function (v) { return "\u20b9" + compact.format(v); }}}
                },
                plugins: {
                    legend: {position: "bottom", labels: {usePointStyle: true, padding: 16}},
                    tooltip: {callbacks: {label: function (item) {
                        return " " + item.dataset.label + ": " + window.formatINR(item.raw);
                    }}}
                }
            }
        });
    }

    function render(data) {
        overview = data;
        ["month", "year", "average", "all"].forEach(function (key) {
            document.getElementById("stat-" + key).textContent = window.formatINR(data.totals[key]);
        });
        var count = data.entries.length;
        document.getElementById("income-count").textContent = count + (count === 1 ? " entry" : " entries");
        renderRows();

        var select = document.getElementById("income-year");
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
    }

    function load() {
        $.ajax({url: "/getincome", type: "GET", cache: false, dataType: "json"})
            .done(render)
            .fail(function () { window.appToast("Couldn't load your income.", "danger"); });
    }

    function initForm() {
        var form = document.getElementById("income-form");
        var dateInput = document.getElementById("income-date");
        var saveBtn = document.getElementById("income-save-btn");
        dateInput.value = dateInput.max = todayIso();

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            window.setBusy(saveBtn, true);
            $.ajax({url: "/save_income", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result === "success") {
                        window.appToast("Income saved.", "success");
                        var source = form.elements.Source.value;
                        form.reset();
                        form.elements.Source.value = source;   // often several entries from one source
                        form.classList.remove("was-validated");
                        dateInput.value = todayIso();
                        view.reset();
                        load();
                    } else {
                        window.appToast("Couldn't save the income. Please check it and try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't save the income. Please try again.", "danger"); })
                .always(function () { window.setBusy(saveBtn, false); });
        });
    }

    function initDelete() {
        document.getElementById("income-body").addEventListener("click", function (e) {
            var button = e.target.closest(".income-remove");
            if (!button || !window.confirm("Delete this entry?")) { return; }
            $.ajax({url: "/delete_income", type: "POST", data: {Id: button.dataset.id}})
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
        if (!document.getElementById("income-form")) { return; } // logged-out view
        view = window.createTableView({
            head: document.querySelector("#income-table thead"),
            pager: document.getElementById("income-pager"),
            sort: {key: "date", dir: "desc"},
            columns: {
                date: {value: function (r) { return r.IncomeDate; }, firstDir: "desc"},
                source: {value: function (r) { return r.Source; }},
                note: {value: function (r) { return r.Note; }},
                amount: {value: function (r) { return r.Amount; }, firstDir: "desc"}
            },
            onChange: renderRows
        });
        initForm();
        initDelete();
        document.getElementById("income-year").addEventListener("change", drawMonths);
        load();
    });
})();
