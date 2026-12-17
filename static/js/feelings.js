// Feelings page (Views/Templates/Feelings.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    var MONTHS = ["January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"];
    var GOOD = {great: true, good: true};

    var moods = {};          // value -> {label, emoji}
    var order = [];          // mood values, best first
    var entries = {};        // "YYYY-MM-DD" -> {mood, note}
    var today, todayIso, rangeStart;
    var viewYear, viewMonth;
    var selectedMood = null;
    var el = {};             // page elements, looked up once on load

    function pad(n) { return String(n).padStart(2, "0"); }
    function parseIso(iso) {
        var p = String(iso).split("-").map(Number);
        return new Date(p[0], p[1] - 1, p[2]);
    }
    function isIso(v) { return /^\d{4}-\d{2}-\d{2}$/.test(v) && !isNaN(parseIso(v)); }
    function monthPrefix(y, m) { return y + "-" + pad(m + 1) + "-"; }
    function plural(n, word) { return n + " " + word + (n === 1 ? "" : "s"); }
    function friendlyDay(iso) { return iso === todayIso ? "today" : window.formatDate(iso); }

    function monthKeys(y, m) {
        var prefix = monthPrefix(y, m);
        return Object.keys(entries).filter(function (iso) { return iso.indexOf(prefix) === 0; }).sort();
    }

    // ---- Stats (always for the current month) ----
    function renderStats() {
        var list = monthKeys(today.getFullYear(), today.getMonth()).map(function (iso) { return entries[iso].mood; });
        el.statLogged.textContent = list.length;
        el.statLoggedOf.textContent = " / " + today.getDate();
        el.statGood.textContent = list.filter(function (v) { return GOOD[v]; }).length;

        // Most frequent mood; ties go to the better mood.
        var counts = {};
        list.forEach(function (v) { counts[v] = (counts[v] || 0) + 1; });
        var best = null;
        order.forEach(function (v) { if (counts[v] && (best === null || counts[v] > counts[best])) { best = v; } });
        el.statCommon.textContent = best ? moods[best].emoji + " " + moods[best].label : "\u2013";
    }

    // ---- Calendar ----
    function renderCalendar() {
        var first = new Date(viewYear, viewMonth, 1);
        var daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
        var lead = (first.getDay() + 6) % 7; // Monday-first grid
        var selected = el.date.value;
        var cells = [];

        for (var i = 0; i < lead; i++) { cells.push('<span class="cal-day is-blank"></span>'); }
        for (var d = 1; d <= daysInMonth; d++) {
            var iso = monthPrefix(viewYear, viewMonth) + pad(d);
            var entry = entries[iso];
            var future = iso > todayIso;
            var cls = "cal-day" + (entry ? " has-mood mood-" + entry.mood : "") + (future ? " is-future" : "") +
                (iso === todayIso ? " is-today" : "") + (iso === selected ? " is-selected" : "");
            if (future) {
                cells.push('<span class="' + cls + '">' + d + "</span>");
                continue;
            }
            var label = window.formatDate(iso) +
                (entry ? ", " + moods[entry.mood].label + (entry.note ? ", has a note" : "") : ", nothing logged");
            cells.push('<button type="button" class="' + cls + '" data-date="' + iso + '" aria-label="' + window.escapeHtml(label) + '"' +
                (iso === selected ? ' aria-current="date"' : "") +
                (entry && entry.note ? ' title="' + window.escapeHtml(entry.note) + '"' : "") + ">" +
                (entry ? '<span class="cal-emoji" aria-hidden="true">' + moods[entry.mood].emoji + "</span>" : "") + d +
                (entry && entry.note ? '<span class="cal-note-dot" aria-hidden="true"></span>' : "") + "</button>");
        }
        el.grid.innerHTML = cells.join("");
        el.calTitle.textContent = MONTHS[viewMonth] + " " + viewYear;

        var keys = monthKeys(viewYear, viewMonth);
        var isCurrent = viewYear === today.getFullYear() && viewMonth === today.getMonth();
        el.calSummary.textContent = keys.length === 0
            ? (isCurrent ? "No moods logged this month yet." : "No moods logged in " + MONTHS[viewMonth] + ".")
            : plural(keys.length, "day") + " logged in " + MONTHS[viewMonth] + ". Click a day to view or change it.";

        el.prev.disabled = viewYear < rangeStart.getFullYear() ||
            (viewYear === rangeStart.getFullYear() && viewMonth <= rangeStart.getMonth());
        el.next.disabled = isCurrent;
        renderNotes(keys);
    }

    // Notes written in the month on screen, newest first.
    function renderNotes(keys) {
        var withNotes = keys.filter(function (iso) { return entries[iso].note; }).reverse();
        if (withNotes.length === 0) { el.notes.innerHTML = ""; return; }
        el.notes.innerHTML = '<h3 class="mood-notes-title">Notes in ' + MONTHS[viewMonth] + "</h3>" +
            '<ul class="list-unstyled mb-0">' + withNotes.map(function (iso) {
                var e = entries[iso];
                return '<li><button type="button" class="mood-note" data-date="' + iso + '">' +
                    '<span class="mood-note-emoji" aria-hidden="true">' + moods[e.mood].emoji + "</span>" +
                    '<span class="mood-note-body"><span class="mood-note-date">' + window.escapeHtml(window.formatDate(iso)) +
                    " &middot; " + window.escapeHtml(moods[e.mood].label) + "</span>" +
                    '<span class="mood-note-text">' + window.escapeHtml(e.note) + "</span></span></button></li>";
            }).join("") + "</ul>";
    }

    // ---- Form ----
    function setMood(mood) {
        selectedMood = mood;
        el.moodButtons.forEach(function (btn) {
            btn.setAttribute("aria-checked", btn.dataset.mood === mood ? "true" : "false");
            // Only one mood is in the tab order (the chosen one, or the first); arrow keys move between them.
            btn.tabIndex = (mood ? btn.dataset.mood === mood : btn === el.moodButtons[0]) ? 0 : -1;
        });
        if (mood) { el.moodRequired.classList.add("d-none"); }
    }

    function updateCount() {
        el.noteCount.textContent = el.note.value.length + " / " + el.note.getAttribute("maxlength");
    }

    // Show a day in the form and calendar: its saved mood and note, or an empty form if there's none.
    function selectDate(iso) {
        var entry = entries[iso];
        el.date.value = iso;
        el.date.setCustomValidity("");
        el.form.classList.remove("was-validated");
        setMood(entry ? entry.mood : null);
        el.note.value = entry ? entry.note : "";
        updateCount();
        el.saveLabel.textContent = entry ? "Save changes" : "Save";
        el.status.textContent = entry
            ? "You logged " + moods[entry.mood].label.toLowerCase() + " for " + friendlyDay(iso) + ". Change it below."
            : "Nothing logged for " + friendlyDay(iso) + " yet.";
        var d = parseIso(iso);
        viewYear = d.getFullYear();
        viewMonth = d.getMonth();
        renderCalendar();
    }

    function dateValid() {
        var ok = isIso(el.date.value) && el.date.value <= todayIso;
        el.date.setCustomValidity(ok ? "" : "invalid");
        return ok;
    }

    function initForm() {
        el.moodButtons.forEach(function (btn, i) {
            btn.addEventListener("click", function () { setMood(btn.dataset.mood); });
            btn.addEventListener("keydown", function (e) {
                var step = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
                if (!step) { return; }
                e.preventDefault();
                var next = el.moodButtons[(i + step + el.moodButtons.length) % el.moodButtons.length];
                setMood(next.dataset.mood);
                next.focus();
            });
        });

        el.date.addEventListener("change", function () {
            if (!dateValid()) { el.form.classList.add("was-validated"); return; }
            selectDate(el.date.value);
        });
        el.note.addEventListener("input", updateCount);

        // Clicking a day on the calendar, or a note under it, loads that day into the form.
        $(el.grid).add(el.notes).on("click", "[data-date]", function () {
            selectDate(this.dataset.date);
            if (window.matchMedia("(max-width: 991.98px)").matches) {
                el.form.scrollIntoView({behavior: "smooth", block: "start"});
            }
        });

        el.form.addEventListener("submit", function (e) {
            e.preventDefault();
            var okDate = dateValid();
            if (!okDate) { el.form.classList.add("was-validated"); }
            el.moodRequired.classList.toggle("d-none", !!selectedMood);
            if (!okDate || !selectedMood) { return; }

            var iso = el.date.value;
            var mood = selectedMood;
            var note = el.note.value.trim();
            var existing = entries[iso];
            if (existing && existing.mood === mood && existing.note === note) {
                window.appToast("No changes to save for " + friendlyDay(iso) + ".", "info");
                return;
            }
            window.setBusy(el.save, true);
            $.ajax({url: "/savefeeling", type: "POST", data: {FeltDate: iso, Feeling: mood, Note: note}})
                .done(function (result) {
                    if (result === "success") {
                        entries[iso] = {mood: mood, note: note};
                        // A day older than the calendar's first month extends the calendar back to it.
                        if (parseIso(iso) < rangeStart) { rangeStart = parseIso(iso.slice(0, 8) + "01"); }
                        window.appToast((existing ? "Updated " : "Saved ") + friendlyDay(iso) + ": " +
                            moods[mood].label.toLowerCase() + ".", "success");
                        selectDate(iso);
                        renderStats();
                    } else {
                        window.appToast("Couldn't save. Check the day and note, then try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't save. Please try again.", "danger"); })
                .always(function () { window.setBusy(el.save, false); });
        });
    }

    function initCalendarNav() {
        el.prev.addEventListener("click", function () {
            viewMonth--; if (viewMonth < 0) { viewMonth = 11; viewYear--; }
            renderCalendar();
        });
        el.next.addEventListener("click", function () {
            viewMonth++; if (viewMonth > 11) { viewMonth = 0; viewYear++; }
            renderCalendar();
        });
    }

    $(function () {
        var page = document.getElementById("feelings-page");
        if (!page) { return; } // logged-out view
        var byId = function (id) { return document.getElementById(id); };
        el = {
            statLogged: byId("stat-logged"), statLoggedOf: byId("stat-logged-of"),
            statGood: byId("stat-good"), statCommon: byId("stat-common"),
            form: byId("feeling-form"), date: byId("feeling-date"), note: byId("feeling-note"),
            noteCount: byId("feeling-note-count"), save: byId("feeling-save-btn"),
            moodRequired: byId("mood-required"), status: byId("mood-status"),
            grid: byId("cal-grid"), calTitle: byId("cal-title"), calSummary: byId("cal-summary"),
            prev: byId("cal-prev"), next: byId("cal-next"), notes: byId("mood-notes"),
            moodButtons: Array.prototype.slice.call(document.querySelectorAll("#mood-picker .mood-option"))
        };
        el.saveLabel = el.save.querySelector(".btn-label");

        el.moodButtons.forEach(function (btn) {
            moods[btn.dataset.mood] = {label: btn.dataset.label, emoji: btn.dataset.emoji};
            order.push(btn.dataset.mood);
        });
        var raw = {};
        try { raw = JSON.parse(page.dataset.entries || "{}"); } catch (e) { raw = {}; }
        Object.keys(raw).forEach(function (iso) {
            if (raw[iso] && moods[raw[iso].mood]) { entries[iso] = {mood: raw[iso].mood, note: raw[iso].note || ""}; }
        });
        todayIso = page.dataset.today;
        today = parseIso(todayIso);
        rangeStart = parseIso(page.dataset.rangeStart);

        initForm();
        initCalendarNav();
        renderStats();
        selectDate(todayIso);
    });
})();
