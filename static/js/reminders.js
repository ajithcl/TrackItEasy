// Reminders page (Views/Templates/Reminders.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    var SOON_DAYS = 30;
    var reminders = [];
    var currentFilter = "upcoming";

    function pad(n) { return String(n).padStart(2, "0"); }
    function toIso(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
    function parseIso(iso) {
        var p = String(iso).split("-").map(Number);
        return new Date(p[0], p[1] - 1, p[2]);
    }
    function todayDate() { var d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate()); }
    function daysBetween(a, b) { return Math.round((b - a) / 86400000); }

    // Mirrors ReminderModel.getReminderDate: calendar months/years, clamped to month end.
    function addInterval(start, n, unit) {
        if (unit === "Days") { return new Date(start.getFullYear(), start.getMonth(), start.getDate() + n); }
        var months = unit === "Months" ? n : n * 12;
        var target = new Date(start.getFullYear(), start.getMonth() + months, 1);
        var lastDay = new Date(target.getFullYear(), target.getMonth() + 1, 0).getDate();
        target.setDate(Math.min(start.getDate(), lastDay));
        return target;
    }

    function describeInterval(n, unit) {
        n = Number(n);
        var word = unit === "Days" ? "day" : unit === "Months" ? "month" : "year";
        return n === 1 ? "Every " + word : "Every " + n + " " + word + "s";
    }

    function relative(days) {
        if (days === 0) { return "Today"; }
        if (days === 1) { return "Tomorrow"; }
        if (days === -1) { return "Yesterday"; }
        return days > 0 ? "in " + days + " days" : Math.abs(days) + " days ago";
    }

    function statusOf(r) {
        var days = daysBetween(todayDate(), parseIso(r.ReminderDate));
        if (days < 0) { return {key: "overdue", days: days}; }
        if (days <= SOON_DAYS) { return {key: "soon", days: days}; }
        return {key: "later", days: days};
    }

    function renderStats() {
        var overdue = 0, soon = 0;
        reminders.forEach(function (r) {
            var s = statusOf(r).key;
            if (s === "overdue") { overdue++; } else if (s === "soon") { soon++; }
        });
        document.getElementById("stat-overdue").textContent = overdue;
        document.getElementById("stat-soon").textContent = soon;
        document.getElementById("stat-total").textContent = reminders.length;
    }

    function emptyRow(icon, text, cls) {
        return '<tr><td colspan="4" class="text-center py-5 ' + (cls || "text-secondary") + '">' +
            '<i class="bi bi-' + icon + ' d-block fs-3 mb-2"></i>' + window.escapeHtml(text) + "</td></tr>";
    }

    function renderList() {
        var body = document.getElementById("reminder-body");
        var term = document.getElementById("reminder-search").value.trim().toLowerCase();
        var rows = reminders.filter(function (r) {
            var s = statusOf(r).key;
            if (currentFilter === "upcoming" && s === "overdue") { return false; }
            if (currentFilter === "overdue" && s !== "overdue") { return false; }
            return !term || [r.EventName, r.Comments].join(" ").toLowerCase().indexOf(term) !== -1;
        });

        if (reminders.length === 0) {
            body.innerHTML = emptyRow("bell", "No reminders yet. Add one for a bill, renewal or service date.");
            return;
        }
        if (rows.length === 0) {
            body.innerHTML = term ? emptyRow("search", "No reminders match.")
                : currentFilter === "overdue" ? emptyRow("check2-circle", "Nothing overdue. You're all caught up.")
                : emptyRow("calendar-check", "No upcoming reminders.");
            return;
        }

        body.innerHTML = rows.map(function (r) {
            var st = statusOf(r);
            var pill = st.key === "overdue"
                ? '<span class="status-pill status-overdue"><i class="bi bi-exclamation-circle"></i>Overdue</span>'
                : st.key === "soon"
                    ? '<span class="status-pill status-soon"><i class="bi bi-hourglass-split"></i>Due soon</span>'
                    : '<span class="status-pill status-active"><i class="bi bi-calendar-event"></i>Upcoming</span>';
            return '<tr data-id="' + window.escapeHtml(r._id) + '">' +
                '<td><div class="fw-semibold reminder-name">' + window.escapeHtml(r.EventName) + "</div>" +
                (r.Comments ? '<div class="small text-secondary notes-cell" title="' + window.escapeHtml(r.Comments) + '">' + window.escapeHtml(r.Comments) + "</div>" : "") +
                "</td>" +
                '<td>' + pill +
                '<div class="small mt-1"><span class="fw-medium text-nowrap">' + window.escapeHtml(window.formatDate(r.ReminderDate)) + "</span>" +
                ' <span class="text-secondary">&middot; ' + relative(st.days) + "</span></div></td>" +
                '<td class="d-none d-md-table-cell small">' + window.escapeHtml(describeInterval(r.IntervalPeriod, r.IntervalType)) +
                '<div class="text-secondary">from ' + window.escapeHtml(window.formatDate(r.StartDate)) + "</div></td>" +
                '<td class="text-end"><button type="button" class="btn btn-icon btn-icon-danger" data-action="delete" ' +
                'aria-label="Delete ' + window.escapeHtml(r.EventName) + '" title="Delete"><i class="bi bi-trash"></i></button></td>' +
                "</tr>";
        }).join("");
    }

    // /getallreminders returns JSON records separated by "`^`" (empty string when there are none).
    function loadReminders() {
        $.ajax({url: "/getallreminders", type: "GET", cache: false, dataType: "text"})
            .done(function (result) {
                try {
                    reminders = String(result).split("`^`").filter(function (c) { return c.trim(); }).map(JSON.parse);
                } catch (e) {
                    document.getElementById("reminder-body").innerHTML =
                        emptyRow("exclamation-circle", "Couldn't load your reminders.", "text-danger");
                    return;
                }
                reminders.sort(function (a, b) { return a.ReminderDate.localeCompare(b.ReminderDate); });
                renderStats();
                renderList();
            })
            .fail(function () {
                document.getElementById("reminder-body").innerHTML =
                    emptyRow("exclamation-circle", "Couldn't load your reminders.", "text-danger");
            });
    }

    function initFilters() {
        document.querySelectorAll("#reminder-filter [data-filter]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.querySelectorAll("#reminder-filter .nav-link").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                currentFilter = btn.dataset.filter;
                renderList();
            });
        });
        document.getElementById("reminder-search").addEventListener("input", renderList);
    }

    function initForm() {
        var modalEl = document.getElementById("reminderModal");
        var modal = bootstrap.Modal.getOrCreateInstance(modalEl);
        var form = document.getElementById("reminder-form");
        var saveBtn = document.getElementById("reminder-save-btn");
        var start = document.getElementById("reminder-start");
        var interval = document.getElementById("reminder-interval");
        var unit = document.getElementById("reminder-unit");
        var preview = document.getElementById("reminder-preview");

        function intervalValid() {
            var n = Number(interval.value);
            return interval.value !== "" && Number.isInteger(n) && n >= 1;
        }

        function updatePreview() {
            if (!start.value || !intervalValid()) { preview.innerHTML = ""; return; }
            var due = addInterval(parseIso(start.value), Number(interval.value), unit.value);
            var days = daysBetween(todayDate(), due);
            preview.innerHTML = '<i class="bi bi-bell me-2"></i>You\'ll be reminded on <strong>' +
                window.escapeHtml(window.formatDate(toIso(due))) + "</strong> <span class=\"text-secondary\">(" + relative(days).toLowerCase() + ")</span>";
        }

        var name = document.getElementById("reminder-name");
        function checkCustom() {
            name.setCustomValidity(name.value.trim() ? "" : "required");
            interval.setCustomValidity(intervalValid() ? "" : "invalid");
        }
        // Re-check as the user types, so fixed fields stop showing as invalid.
        [name, interval].forEach(function (el) { el.addEventListener("input", checkCustom); });
        [start, interval, unit].forEach(function (el) { el.addEventListener("input", updatePreview); });

        document.getElementById("new-reminder-btn").addEventListener("click", function () {
            form.reset();
            form.classList.remove("was-validated");
            start.value = toIso(todayDate());
            updatePreview();
            modal.show();
        });
        modalEl.addEventListener("shown.bs.modal", function () { document.getElementById("reminder-name").focus(); });

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            checkCustom();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            window.setBusy(saveBtn, true);
            $.ajax({url: "/savereminder", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result === "success") {
                        modal.hide();
                        window.appToast("Reminder saved.", "success");
                        loadReminders();
                    } else {
                        window.appToast("Couldn't save the reminder. Check the details and try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't save the reminder. Please try again.", "danger"); })
                .always(function () { window.setBusy(saveBtn, false); });
        });
    }

    function initDelete() {
        var modal = bootstrap.Modal.getOrCreateInstance(document.getElementById("deleteReminderModal"));
        var btn = document.getElementById("confirm-reminder-delete-btn");
        var pendingId = null;

        document.getElementById("reminder-body").addEventListener("click", function (e) {
            var del = e.target.closest('[data-action="delete"]');
            if (!del) { return; }
            var row = del.closest("tr");
            pendingId = row.dataset.id;
            document.getElementById("delete-reminder-name").textContent = row.querySelector(".reminder-name").textContent;
            modal.show();
        });

        btn.addEventListener("click", function () {
            if (!pendingId) { return; }
            window.setBusy(btn, true);
            $.ajax({url: "/delete_reminder_one", type: "POST", data: {_id: pendingId}})
                .done(function (result) {
                    if (result === "success") {
                        window.appToast("Reminder deleted.", "success");
                        loadReminders();
                    } else {
                        window.appToast("Couldn't delete the reminder.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't delete the reminder.", "danger"); })
                .always(function () { window.setBusy(btn, false); modal.hide(); pendingId = null; });
        });
    }

    $(function () {
        if (!document.getElementById("reminder-form")) { return; } // logged-out view
        initFilters();
        initForm();
        initDelete();
        loadReminders();
    });
})();
