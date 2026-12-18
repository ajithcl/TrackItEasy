// Books page (Views/Templates/Books.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    function todayIso() {
        var d = new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    // ---- Filter tabs, search, sorting and paging ----
    function initFilters() {
        var currentFilter = "all";
        var search = document.getElementById("book-search");
        var noMatch = document.getElementById("book-no-match");
        var body = document.getElementById("book-body");
        // The server renders every book, newest start date first; only the current page stays in the table.
        var rows = Array.prototype.slice.call(body.querySelectorAll("tr"));
        var view = window.createTableView({
            head: document.querySelector("#book-table thead"),
            pager: document.getElementById("book-pager"),
            sort: {key: "start", dir: "desc"},
            columns: {
                title: {value: function (row) { return row.dataset.title; }},
                status: {value: function (row) { return row.dataset.status; }},
                start: {value: function (row) { return row.dataset.start; }, firstDir: "desc"},
                // A book still being read counts as the latest finish date.
                end: {value: function (row) { return row.dataset.end || "9999-12-31"; }, firstDir: "desc"}
            },
            onChange: apply
        });

        function apply() {
            var term = search.value.trim().toLowerCase();
            var matches = rows.filter(function (row) {
                var statusOk = currentFilter === "all" || row.dataset.status === currentFilter;
                var searchOk = !term || (row.dataset.search || "").toLowerCase().indexOf(term) !== -1;
                return statusOk && searchOk;
            });
            body.replaceChildren.apply(body, view.apply(matches));
            noMatch.classList.toggle("d-none", rows.length === 0 || matches.length > 0);
        }

        document.querySelectorAll("#book-filter [data-filter]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.querySelectorAll("#book-filter .nav-link").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                currentFilter = btn.dataset.filter;
                view.reset();
                apply();
            });
        });
        search.addEventListener("input", function () {
            view.reset();
            apply();
        });
        apply();
    }

    // ---- Add / edit modal ----
    function initBookForm() {
        var modalEl = document.getElementById("bookModal");
        var modal = bootstrap.Modal.getOrCreateInstance(modalEl);
        var form = document.getElementById("book-form");
        var saveBtn = document.getElementById("book-save-btn");
        var title = document.getElementById("bookModalLabel");
        var start = document.getElementById("book-start");
        var end = document.getElementById("book-end");

        function setMode(isEdit) {
            title.textContent = isEdit ? "Edit book" : "Add book";
            saveBtn.querySelector(".btn-label").textContent = isEdit ? "Save changes" : "Add book";
        }

        function resetForm() {
            form.reset();
            form.classList.remove("was-validated");
            document.getElementById("book-id").value = "";
            start.value = todayIso();
            setMode(false);
        }

        document.getElementById("add-book-btn").addEventListener("click", function () {
            resetForm();
            modal.show();
        });
        modalEl.addEventListener("shown.bs.modal", function () { document.getElementById("book-name").focus(); });

        // Open in edit mode with the book's current values.
        window.openBookEditor = function (bookId) {
            $.ajax({url: "/getbookone", type: "GET", data: {_id: bookId}, cache: false})
                .done(function (result) {
                    var b;
                    try { b = typeof result === "string" ? JSON.parse(result) : result; } catch (e) { b = null; }
                    if (!b) { window.appToast("Couldn't load that book.", "danger"); return; }
                    resetForm();
                    document.getElementById("book-id").value = bookId;
                    document.getElementById("book-name").value = b.BookName || "";
                    document.getElementById("book-author").value = b.Author || "";
                    document.getElementById("book-related").value = b.RelatedTo || "";
                    document.getElementById("book-comments").value = b.Comments || "";
                    document.getElementById("book-private").checked = Boolean(b.PrivateInfo);
                    start.value = b.StartDate || "";
                    end.value = b.EndDate || "";
                    setMode(true);
                    modal.show();
                })
                .fail(function () { window.appToast("Couldn't load that book.", "danger"); });
        };

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            end.setCustomValidity(end.value && start.value && end.value < start.value ? "before-start" : "");
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            var isEdit = document.getElementById("book-id").value !== "";
            window.setBusy(saveBtn, true);
            $.ajax({url: "/savebook", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result === "success") {
                        window.appToastAfterReload(isEdit ? "Book updated." : "Book added.", "success");
                        window.location.reload();
                    } else {
                        window.appToast("Couldn't save the book. Please try again.", "danger");
                        window.setBusy(saveBtn, false);
                    }
                })
                .fail(function () {
                    window.appToast("Couldn't save the book. Please try again.", "danger");
                    window.setBusy(saveBtn, false);
                });
        });
    }

    // ---- Delete with confirmation ----
    function initDelete() {
        var modal = bootstrap.Modal.getOrCreateInstance(document.getElementById("deleteBookModal"));
        var confirmBtn = document.getElementById("confirm-delete-btn");
        var pendingId = null;

        window.confirmBookDelete = function (bookId, bookName) {
            pendingId = bookId;
            document.getElementById("delete-book-name").textContent = bookName;
            modal.show();
        };

        confirmBtn.addEventListener("click", function () {
            if (!pendingId) { return; }
            window.setBusy(confirmBtn, true);
            $.ajax({url: "/deletebook", type: "POST", data: {_id: pendingId}})
                .done(function (result) {
                    if (result === "success") {
                        window.appToastAfterReload("Book deleted.", "success");
                        window.location.reload();
                    } else {
                        window.appToast("Couldn't delete the book.", "danger");
                        window.setBusy(confirmBtn, false);
                        modal.hide();
                    }
                })
                .fail(function () {
                    window.appToast("Couldn't delete the book.", "danger");
                    window.setBusy(confirmBtn, false);
                    modal.hide();
                });
        });
    }

    // ---- Row actions (delegated) ----
    function initRowActions() {
        document.getElementById("book-body").addEventListener("click", function (e) {
            var btn = e.target.closest("[data-action]");
            if (!btn) { return; }
            var row = btn.closest("tr");
            var name = row.querySelector(".fw-semibold").textContent.trim();
            if (btn.dataset.action === "edit") { window.openBookEditor(row.dataset.id); }
            if (btn.dataset.action === "delete") { window.confirmBookDelete(row.dataset.id, name); }
        });
    }

    $(function () {
        if (!document.getElementById("book-form")) { return; } // logged-out view
        initFilters();
        initBookForm();
        initDelete();
        initRowActions();
    });
})();
