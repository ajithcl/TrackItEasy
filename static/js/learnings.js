// Learnings page (Views/Templates/Learning.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    // ---- This month / This year filter + search (client-side) ----
    function initFilters() {
        var currentFilter = "month";
        var search = document.getElementById("learning-search");
        var rows = Array.prototype.slice.call(document.querySelectorAll("#learning-body tr"));
        var emptyMonth = document.getElementById("learning-empty-month");
        var emptyYear = document.getElementById("learning-empty-year");
        var noMatch = document.getElementById("learning-no-match");

        function apply() {
            var term = search.value.trim().toLowerCase();
            var inScope = 0, visible = 0;
            rows.forEach(function (row) {
                var scopeOk = currentFilter === "year" || row.dataset.month === "1";
                var searchOk = !term || (row.dataset.search || "").toLowerCase().indexOf(term) !== -1;
                if (scopeOk) { inScope++; }
                var show = scopeOk && searchOk;
                row.classList.toggle("d-none", !show);
                if (show) { visible++; }
            });
            emptyMonth.classList.toggle("d-none", !(currentFilter === "month" && inScope === 0));
            emptyYear.classList.toggle("d-none", !(currentFilter === "year" && inScope === 0));
            noMatch.classList.toggle("d-none", inScope === 0 || visible > 0);
        }

        document.querySelectorAll("#learning-filter [data-filter]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.querySelectorAll("#learning-filter .nav-link").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                currentFilter = btn.dataset.filter;
                apply();
            });
        });
        search.addEventListener("input", apply);
        apply();
    }

    // ---- Quick add ----
    function initForm() {
        var form = document.getElementById("learning-form");
        var subject = document.getElementById("learning-subject");
        var saveBtn = document.getElementById("learning-save-btn");

        function check() { subject.setCustomValidity(subject.value.trim() ? "" : "required"); }
        subject.addEventListener("input", check);

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            check();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                subject.focus();
                return;
            }
            window.setBusy(saveBtn, true);
            $.ajax({url: "/savelearning", type: "POST", data: {Subject: subject.value.trim()}})
                .done(function (result) {
                    if (result === "success") {
                        window.appToastAfterReload("Subject saved.", "success");
                        window.location.reload();
                    } else {
                        window.appToast("Couldn't save the subject. Please try again.", "danger");
                        window.setBusy(saveBtn, false);
                    }
                })
                .fail(function () {
                    window.appToast("Couldn't save the subject. Please try again.", "danger");
                    window.setBusy(saveBtn, false);
                });
        });
    }

    $(function () {
        if (!document.getElementById("learning-form")) { return; } // logged-out view
        initFilters();
        initForm();
    });
})();
