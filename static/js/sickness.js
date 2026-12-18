// Sickness section of the Health page (Views/Templates/Health.html). Requires jQuery and app.js.
(function () {
    "use strict";

    var records = [];
    var chart = null;

    function byId(id) { return document.getElementById(id); }
    function plural(n, word) { return n + " " + word + (n === 1 ? "" : "s"); }

    function todayIso() {
        var d = new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    function renderList() {
        var list = byId("sickness-list");
        byId("sickness-total").textContent = records.length + (records.length === 1 ? " illness" : " illnesses");
        if (!records.length) {
            list.innerHTML = '<li class="list-group-item text-center text-secondary py-5">No illness recorded.</li>';
            return;
        }
        list.innerHTML = records.map(function (r) {
            var when = window.formatDate(r.StartDate) +
                (!r.EndDate ? " to now" : r.EndDate === r.StartDate ? "" : " to " + window.formatDate(r.EndDate));
            var facts = [r.Severity.charAt(0).toUpperCase() + r.Severity.slice(1), plural(r.Days, "day")];
            if (!r.AbleToWalk) { facts.push("Couldn't walk"); }
            if (r.Hospitalised) { facts.push("Hospitalised"); }
            return '<li class="list-group-item" data-id="' + window.escapeHtml(r._id) + '">' +
                '<div class="d-flex justify-content-between gap-2"><div>' +
                '<span class="fw-semibold">' + window.escapeHtml(r.Illness) + "</span>" +
                (r.EndDate ? "" : ' <span class="category-pill">Ongoing</span>') +
                '<div class="small text-secondary">' + window.escapeHtml(when) + "</div>" +
                '<div class="small text-secondary">' + window.escapeHtml(facts.join(" · ")) + "</div>" +
                (r.Notes ? '<div class="small">' + window.escapeHtml(r.Notes) + "</div>" : "") +
                '</div><div class="text-nowrap">' +
                '<button type="button" class="btn btn-icon btn-sm" data-action="edit" aria-label="Edit" title="Edit"><i class="bi bi-pencil"></i></button>' +
                '<button type="button" class="btn btn-icon btn-sm text-danger" data-action="delete" aria-label="Delete" title="Delete"><i class="bi bi-trash"></i></button>' +
                "</div></div></li>";
        }).join("");
    }

    function drawChart(sick, exercise) {
        if (!window.Chart) { return; }
        var years = Object.keys(sick).concat(Object.keys(exercise)).map(Number);
        years.push(new Date().getFullYear());
        var labels = [];
        for (var y = Math.min.apply(null, years); y <= Math.max.apply(null, years); y++) { labels.push(y); }
        if (chart) { chart.destroy(); }
        chart = new window.Chart(byId("sickness-canvas"), {
            type: "bar",
            data: {
                labels: labels,
                datasets: [
                    {label: "Sick days", data: labels.map(function (y) { return sick[y] || 0; }), backgroundColor: "#f47230"},
                    {label: "Exercise days", data: labels.map(function (y) { return exercise[y] || 0; }), backgroundColor: "#00b894"}
                ]
            },
            options: {
                maintainAspectRatio: false,
                interaction: {mode: "index", intersect: false},
                scales: {x: {grid: {display: false}}, y: {beginAtZero: true, ticks: {precision: 0}, border: {display: false}}},
                plugins: {legend: {position: "bottom", labels: {usePointStyle: true, padding: 16}}}
            }
        });
    }

    function load() {
        $.ajax({url: "/getsickness", type: "GET", cache: false, dataType: "json"})
            .done(function (data) {
                records = data.records;
                renderList();
                drawChart(data.days_per_year, data.exercise_per_year);
            })
            .fail(function () { window.appToast("Couldn't load your sickness history.", "danger"); });
    }

    function resetForm() {
        var form = byId("sickness-form");
        form.reset();
        form.classList.remove("was-validated");
        byId("sickness-id").value = "";
        byId("sickness-start").value = todayIso();
        byId("sickness-form-title").textContent = "Log an illness";
        byId("sickness-cancel-btn").classList.add("d-none");
    }

    function startEdit(record) {
        resetForm();
        byId("sickness-id").value = record._id;
        byId("sickness-illness").value = record.Illness;
        byId("sickness-start").value = record.StartDate;
        byId("sickness-end").value = record.EndDate;
        byId("sickness-severity").value = record.Severity;
        byId("sickness-walk").value = record.AbleToWalk ? "yes" : "no";
        byId("sickness-hospital").value = record.Hospitalised ? "yes" : "no";
        byId("sickness-notes").value = record.Notes;
        byId("sickness-form-title").textContent = "Edit illness";
        byId("sickness-cancel-btn").classList.remove("d-none");
        byId("sickness-form-card").scrollIntoView({behavior: "smooth", block: "start"});
    }

    $(function () {
        var form = byId("sickness-form");
        if (!form) { return; } // logged-out view
        byId("sickness-start").max = byId("sickness-end").max = todayIso();
        resetForm();
        byId("sickness-cancel-btn").addEventListener("click", resetForm);

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            var start = byId("sickness-start").value;
            var end = byId("sickness-end");
            end.setCustomValidity(end.value && end.value < start ? "Ended is before Started." : "");
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            var button = byId("sickness-save-btn");
            window.setBusy(button, true);
            $.ajax({url: "/save_sickness", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result !== "success") {
                        window.appToast("Couldn't save that. Please check the details.", "danger");
                        return;
                    }
                    window.appToast("Saved.", "success");
                    resetForm();
                    load();
                })
                .fail(function () { window.appToast("Couldn't save that. Please try again.", "danger"); })
                .always(function () { window.setBusy(button, false); });
        });

        byId("sickness-list").addEventListener("click", function (e) {
            var clicked = e.target.closest("[data-action]");
            if (!clicked) { return; }
            var id = clicked.closest("[data-id]").dataset.id;
            if (clicked.dataset.action === "edit") {
                startEdit(records.find(function (r) { return r._id === id; }));
            } else if (window.confirm("Delete this illness?")) {
                $.ajax({url: "/delete_sickness", type: "POST", data: {Id: id}})
                    .done(function (result) {
                        if (result !== "success") { window.appToast("Couldn't delete it.", "danger"); }
                        resetForm();
                        load();
                    })
                    .fail(function () { window.appToast("Couldn't delete it.", "danger"); });
            }
        });

        load();
    });
})();
