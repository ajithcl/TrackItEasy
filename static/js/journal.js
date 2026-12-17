// Journal page (Views/Templates/Journal.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    // ---- Filter tabs + search ----
    function initFilters() {
        var search = document.getElementById("note-search");
        if (!search) { return; } // no notes yet
        var cols = Array.prototype.slice.call(document.querySelectorAll("#note-grid .note-col"));
        var noMatch = document.getElementById("note-no-match");
        var filter = "all";

        function apply() {
            var term = search.value.trim().toLowerCase();
            var visible = 0;
            cols.forEach(function (col) {
                var ok = (filter === "all" || col.dataset.important === "1") &&
                    (!term || (col.dataset.search || "").toLowerCase().indexOf(term) !== -1);
                col.classList.toggle("d-none", !ok);
                if (ok) { visible++; }
            });
            noMatch.classList.toggle("d-none", visible > 0);
        }

        document.querySelectorAll("#note-filter [data-filter]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.querySelectorAll("#note-filter .nav-link").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                filter = btn.dataset.filter;
                apply();
            });
        });
        search.addEventListener("input", apply);
    }

    // ---- Delete (confirmation modal) ----
    var requestDelete;
    function initDelete() {
        var modal = bootstrap.Modal.getOrCreateInstance(document.getElementById("deleteNoteModal"));
        var btn = document.getElementById("confirm-note-delete-btn");
        var pendingId = null;

        requestDelete = function (id, subject) {
            pendingId = id;
            document.getElementById("delete-note-name").textContent = subject || "Untitled";
            modal.show();
        };

        btn.addEventListener("click", function () {
            if (!pendingId) { return; }
            window.setBusy(btn, true);
            $.ajax({url: "/delete_journal_one", type: "POST", data: {objectid: pendingId}})
                .done(function (result) {
                    if (result === "success") {
                        window.appToastAfterReload("Note deleted.", "success");
                        window.location.reload();
                    } else {
                        window.appToast("Couldn't delete the note.", "danger");
                        window.setBusy(btn, false);
                        modal.hide();
                    }
                })
                .fail(function () {
                    window.appToast("Couldn't delete the note.", "danger");
                    window.setBusy(btn, false);
                    modal.hide();
                });
        });
    }

    // ---- Editor (new / open existing) ----
    function initEditor() {
        var modalEl = document.getElementById("noteModal");
        var modal = bootstrap.Modal.getOrCreateInstance(modalEl);
        var form = document.getElementById("note-form");
        var saveBtn = document.getElementById("note-save-btn");
        var deleteBtn = document.getElementById("note-delete-btn");
        var idField = document.getElementById("note-id");

        function setMode(isEdit) {
            document.getElementById("noteModalLabel").textContent = isEdit ? "Edit note" : "New note";
            saveBtn.querySelector(".btn-label").textContent = isEdit ? "Save changes" : "Save note";
            deleteBtn.classList.toggle("d-none", !isEdit);
        }

        function resetForm() {
            form.reset();
            form.classList.remove("was-validated");
            idField.value = "";
            setMode(false);
        }

        function openNew() {
            resetForm();
            modal.show();
        }

        function openExisting(id) {
            $.ajax({url: "/getjournalone", type: "POST", data: {ObjectId: id}, dataType: "text"})
                .done(function (result) {
                    var n;
                    try { n = JSON.parse(result); } catch (e) { n = null; }
                    if (!n || !n.ObjectId) { window.appToast("Couldn't open that note.", "danger"); return; }
                    resetForm();
                    idField.value = n.ObjectId;
                    document.getElementById("note-subject").value = n.Subject || "";
                    document.getElementById("note-text").value = n.Notes || "";
                    document.getElementById(n.PriorityLevel === "Important" ? "priority-important" : "priority-normal").checked = true;
                    document.getElementById("note-sensitive").checked = Boolean(n.EncodedInformation);
                    setMode(true);
                    modal.show();
                })
                .fail(function () { window.appToast("Couldn't open that note.", "danger"); });
        }

        document.getElementById("new-note-btn").addEventListener("click", openNew);
        document.querySelectorAll("[data-new-note]").forEach(function (b) { b.addEventListener("click", openNew); });
        modalEl.addEventListener("shown.bs.modal", function () {
            document.getElementById(idField.value ? "note-text" : "note-subject").focus();
        });

        deleteBtn.addEventListener("click", function () {
            var id = idField.value;
            var subject = document.getElementById("note-subject").value;
            modal.hide();
            requestDelete(id, subject);
        });

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            var subject = document.getElementById("note-subject");
            subject.setCustomValidity(subject.value.trim() ? "" : "required");
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            var isEdit = idField.value !== "";
            window.setBusy(saveBtn, true);
            $.ajax({url: isEdit ? "/updatejournal" : "/createjournal", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result === "success") {
                        window.appToastAfterReload(isEdit ? "Note updated." : "Note saved.", "success");
                        window.location.reload();
                    } else {
                        window.appToast("Couldn't save the note. Please try again.", "danger");
                        window.setBusy(saveBtn, false);
                    }
                })
                .fail(function () {
                    window.appToast("Couldn't save the note. Please try again.", "danger");
                    window.setBusy(saveBtn, false);
                });
        });

        // Card clicks (open) and delete buttons, delegated.
        var grid = document.getElementById("note-grid");
        if (grid) {
            grid.addEventListener("click", function (e) {
                var card = e.target.closest(".note-card");
                if (!card) { return; }
                if (e.target.closest('[data-action="delete"]')) {
                    e.stopPropagation();
                    requestDelete(card.dataset.id, card.querySelector(".note-title").textContent.trim());
                    return;
                }
                openExisting(card.dataset.id);
            });
            grid.addEventListener("keydown", function (e) {
                var card = e.target.closest(".note-card");
                if (card && e.target === card && (e.key === "Enter" || e.key === " ")) {
                    e.preventDefault();
                    openExisting(card.dataset.id);
                }
            });
        }
    }

    $(function () {
        if (!document.getElementById("note-form")) { return; } // logged-out view
        initFilters();
        initDelete();
        initEditor();
    });
})();
