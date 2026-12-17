// Health page (Views/Templates/Health.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    var MONTHS = ["January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"];

    var logged = new Set();   // "YYYY-MM-DD" strings of exercised days
    var today, rangeStart;    // Date objects (local midnight); from the server, so they match its clock
    var viewYear, viewMonth;  // month shown in the calendar

    function pad(n) { return String(n).padStart(2, "0"); }
    function toIso(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
    function parseIso(iso) {
        var p = String(iso).split("-").map(Number);
        return new Date(p[0], p[1] - 1, p[2]);
    }
    function addDays(d, n) { return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n); }
    function plural(n, word) { return n + " " + word + (n === 1 ? "" : "s"); }

    function countWhere(prefix) {
        var n = 0;
        logged.forEach(function (iso) { if (iso.indexOf(prefix) === 0) { n++; } });
        return n;
    }

    // Consecutive logged days ending today, or ending yesterday if today isn't logged yet.
    function currentStreak() {
        var day = logged.has(toIso(today)) ? today : addDays(today, -1);
        var n = 0;
        while (logged.has(toIso(day))) { n++; day = addDays(day, -1); }
        return n;
    }

    function renderStats() {
        var monthPrefix = today.getFullYear() + "-" + pad(today.getMonth() + 1) + "-";
        document.getElementById("stat-month").textContent = countWhere(monthPrefix);
        document.getElementById("stat-month-of").textContent = " / " + today.getDate();
        document.getElementById("stat-year").textContent = countWhere(today.getFullYear() + "-");
        var streak = currentStreak();
        document.getElementById("stat-streak").textContent = plural(streak, "day");
    }

    function renderCalendar() {
        var first = new Date(viewYear, viewMonth, 1);
        var daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
        var lead = (first.getDay() + 6) % 7; // Monday-first grid
        var todayIso = toIso(today);
        var cells = [];
        var count = 0;

        for (var i = 0; i < lead; i++) { cells.push('<span class="cal-day is-blank" role="gridcell"></span>'); }
        for (var d = 1; d <= daysInMonth; d++) {
            var iso = viewYear + "-" + pad(viewMonth + 1) + "-" + pad(d);
            var done = logged.has(iso);
            var future = iso > todayIso;
            if (done) { count++; }
            var cls = "cal-day" + (done ? " is-done" : "") + (future ? " is-future" : "") + (iso === todayIso ? " is-today" : "");
            var label = window.formatDate(iso) + (done ? ", exercised" : "");
            cells.push('<span class="' + cls + '" role="gridcell" aria-label="' + window.escapeHtml(label) + '"' +
                (done ? ' title="Exercised"' : "") + ">" + d + "</span>");
        }
        document.getElementById("cal-grid").innerHTML = cells.join("");
        document.getElementById("cal-title").textContent = MONTHS[viewMonth] + " " + viewYear;

        var isCurrent = viewYear === today.getFullYear() && viewMonth === today.getMonth();
        var summary = document.getElementById("cal-summary");
        summary.textContent = count === 0
            ? (isCurrent ? "No exercise logged this month yet." : "No exercise logged in " + MONTHS[viewMonth] + ".")
            : plural(count, "day") + " of exercise in " + MONTHS[viewMonth] + ".";

        document.getElementById("cal-prev").disabled =
            viewYear < rangeStart.getFullYear() || (viewYear === rangeStart.getFullYear() && viewMonth <= rangeStart.getMonth());
        document.getElementById("cal-next").disabled = isCurrent;
    }

    function initCalendar() {
        viewYear = today.getFullYear();
        viewMonth = today.getMonth();
        document.getElementById("cal-prev").addEventListener("click", function () {
            viewMonth--; if (viewMonth < 0) { viewMonth = 11; viewYear--; }
            renderCalendar();
        });
        document.getElementById("cal-next").addEventListener("click", function () {
            viewMonth++; if (viewMonth > 11) { viewMonth = 0; viewYear++; }
            renderCalendar();
        });
    }

    function initForm() {
        var form = document.getElementById("exercise-form");
        var input = document.getElementById("exercise-date");
        var hint = document.getElementById("exercise-date-hint");
        var saveBtn = document.getElementById("exercise-save-btn");

        function check() {
            var ok = /^\d{4}-\d{2}-\d{2}$/.test(input.value) && input.value <= toIso(today);
            input.setCustomValidity(ok ? "" : "invalid");
            hint.textContent = ok && logged.has(input.value) ? "Already logged for this day." : "";
            return ok;
        }
        input.addEventListener("input", check);
        input.addEventListener("change", check);
        check();

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!check()) {
                form.classList.add("was-validated");
                return;
            }
            form.classList.remove("was-validated");
            var iso = input.value;
            if (logged.has(iso)) {
                window.appToast("Exercise is already logged for " + window.formatDate(iso) + ".", "info");
                return;
            }
            window.setBusy(saveBtn, true);
            $.ajax({url: "/updateExerciseStatus", type: "POST", data: {ExerciseDate: iso}})
                .done(function (result) {
                    if (result === "success") {
                        logged.add(iso);
                        var d = parseIso(iso);
                        viewYear = d.getFullYear();
                        viewMonth = d.getMonth();
                        renderStats();
                        renderCalendar();
                        check();
                        window.appToast("Exercise logged for " + window.formatDate(iso) + ".", "success");
                    } else {
                        window.appToast("Couldn't log that day. Check the date and try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't log that day. Please try again.", "danger"); })
                .always(function () { window.setBusy(saveBtn, false); });
        });
    }

    $(function () {
        var page = document.getElementById("health-page");
        if (!page) { return; } // logged-out view
        today = parseIso(page.dataset.today);
        rangeStart = parseIso(page.dataset.rangeStart);
        (page.dataset.dates || "").split(",").forEach(function (iso) { if (iso) { logged.add(iso); } });
        renderStats();
        initCalendar();
        renderCalendar();
        initForm();
    });
})();
