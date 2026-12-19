// Medical records page (Views/Templates/Medical.html). Requires jQuery and app.js.
(function () {
    "use strict";

    var data = {records: []};

    function byId(id) { return document.getElementById(id); }
    var esc = function (value) { return window.escapeHtml(value); };

    function renderStats() {
        byId("med-visits").textContent = data.visits_this_year;
        byId("med-spend").textContent = window.formatINR(data.spend_this_year);
        byId("med-next").textContent = data.next_visit ? window.formatDate(data.next_visit.date) : "None";
        byId("med-next-sub").textContent = data.next_visit ? data.next_visit.title : "";
    }

    function renderYears() {
        var most = Math.max.apply(null, data.spend_by_year.map(function (y) { return y.amount; }).concat(1));
        byId("med-years").innerHTML = data.spend_by_year.map(function (y) {
            return '<li><div class="d-flex justify-content-between small mb-1"><span class="fw-medium">' + y.year +
                '</span><span class="fw-semibold">' + window.formatINR(y.amount) + "</span></div>" +
                '<div class="progress" role="presentation"><div class="progress-bar" style="width: ' +
                (y.amount * 100 / most) + '%"></div></div></li>';
        }).join("") || '<li class="text-secondary">No bills recorded.</li>';
    }

    function renderFilter() {
        var select = byId("med-filter"), chosen = select.value;
        var types = Array.from(new Set(data.records.map(function (r) { return r.Type; }))).sort();
        select.innerHTML = '<option value="">All types</option>' + types.map(function (t) {
            return "<option>" + esc(t) + "</option>";
        }).join("");
        select.value = types.indexOf(chosen) >= 0 ? chosen : "";
    }

    function fileRow(f) {
        var url = "/medical_file?id=" + encodeURIComponent(f._id);
        var size = f.Size < 1048576 ? Math.max(1, Math.round(f.Size / 1024)) + " KB" : (f.Size / 1048576).toFixed(1) + " MB";
        return '<div class="small d-flex align-items-center gap-2" data-file="' + esc(f._id) + '">' +
            '<span class="category-pill">' + esc(f.Label) + "</span>" +
            '<a href="' + url + '" target="_blank" rel="noopener">' + esc(f.Name) + "</a>" +
            '<span class="text-secondary text-nowrap">' + size + "</span>" +
            '<a class="btn btn-icon btn-sm" href="' + url + '&download=1" aria-label="Download" title="Download"><i class="bi bi-download"></i></a>' +
            '<button type="button" class="btn btn-icon btn-sm text-danger" data-action="delete-file" aria-label="Delete file" title="Delete file"><i class="bi bi-x-lg"></i></button></div>';
    }

    function renderList() {
        var words = byId("med-search").value.trim().toLowerCase();
        var type = byId("med-filter").value;
        var shown = data.records.filter(function (r) {
            var text = [r.Title, r.Doctor, r.Hospital, r.Notes, r.Type].join(" ").toLowerCase();
            return (!type || r.Type === type) && text.indexOf(words) >= 0;
        });
        byId("med-list").innerHTML = shown.map(function (r) {
            var where = [r.Doctor, r.Hospital].filter(Boolean).join(" · ");
            return '<li class="list-group-item" data-id="' + esc(r._id) + '">' +
                '<div class="d-flex justify-content-between gap-2"><div>' +
                '<span class="fw-semibold">' + esc(r.Title) + '</span> <span class="category-pill">' + esc(r.Type) + "</span>" +
                '<div class="small text-secondary">' + esc(window.formatDate(r.RecordDate)) + (where ? " · " + esc(where) : "") + "</div>" +
                (r.Notes ? '<div class="small">' + esc(r.Notes) + "</div>" : "") +
                (r.BillAmount ? '<div class="small text-secondary">Bill ' + window.formatINRExact(r.BillAmount) + (r.InExpenses ? " · in Expenses" : "") + "</div>" : "") +
                (r.NextVisitDate ? '<div class="small text-secondary">Next visit ' + esc(window.formatDate(r.NextVisitDate)) + "</div>" : "") +
                r.Files.map(fileRow).join("") +
                '</div><div class="text-nowrap">' +
                '<button type="button" class="btn btn-icon btn-sm" data-action="edit" aria-label="Edit" title="Edit"><i class="bi bi-pencil"></i></button>' +
                '<button type="button" class="btn btn-icon btn-sm text-danger" data-action="delete" aria-label="Delete" title="Delete"><i class="bi bi-trash"></i></button>' +
                "</div></div></li>";
        }).join("") || '<li class="list-group-item text-center text-secondary py-5">' +
            (data.records.length ? "Nothing matches." : "No records yet.") + "</li>";
    }

    function load() {
        $.ajax({url: "/getmedical", type: "GET", cache: false, dataType: "json"})
            .done(function (result) {
                data = result;
                renderStats();
                renderYears();
                renderFilter();
                renderList();
            })
            .fail(function () { window.appToast("Couldn't load your records.", "danger"); });
    }

    function setOnce(box, done, doneText, text) {
        byId(box).checked = done;
        byId(box).disabled = done;
        byId(box + "-label").textContent = done ? doneText : text;
    }

    function renderFileLabels() {
        var holder = byId("med-file-labels");
        var labels = holder.dataset.labels.split(",");
        holder.innerHTML = Array.from(byId("med-files").files).map(function (file) {
            return '<div class="input-group input-group-sm mt-1"><span class="input-group-text text-truncate" style="max-width: 60%">' +
                esc(file.name) + '</span><select class="form-select" aria-label="Kind of file">' +
                labels.map(function (l) { return "<option>" + esc(l) + "</option>"; }).join("") + "</select></div>";
        }).join("");
    }

    function resetForm() {
        var form = byId("med-form");
        form.reset();
        form.classList.remove("was-validated");
        byId("med-id").value = "";
        byId("med-date").value = byId("med-date").dataset.today;
        byId("med-form-title").textContent = "Add a record";
        byId("med-cancel-btn").classList.add("d-none");
        setOnce("med-add-expense", false, "", "Add to Expenses");
        setOnce("med-remind", false, "", "Remind me");
        renderFileLabels();
    }

    function startEdit(r) {
        resetForm();
        var type = byId("med-type");
        // A type since removed in Settings still has to be selectable.
        if (!Array.from(type.options).some(function (o) { return o.value === r.Type; })) { type.add(new Option(r.Type)); }
        var values = {"med-id": r._id, "med-date": r.RecordDate, "med-type": r.Type, "med-title": r.Title,
            "med-doctor": r.Doctor, "med-hospital": r.Hospital, "med-sickness": r.SicknessId, "med-notes": r.Notes,
            "med-amount": r.BillAmount === null ? "" : r.BillAmount, "med-next-date": r.NextVisitDate};
        Object.keys(values).forEach(function (id) { byId(id).value = values[id]; });
        setOnce("med-add-expense", r.InExpenses, "Already added to Expenses", "Add to Expenses");
        setOnce("med-remind", r.ReminderSet, "Reminder already created", "Remind me");
        byId("med-form-title").textContent = "Edit record";
        byId("med-cancel-btn").classList.remove("d-none");
        byId("med-form-card").scrollIntoView({behavior: "smooth", block: "start"});
    }

    // Sends the chosen files one at a time and resolves with what went wrong.
    function upload(recordId) {
        var labels = byId("med-file-labels").querySelectorAll("select");
        var problems = [];
        return Array.from(byId("med-files").files).reduce(function (chain, file, n) {
            return chain.then(function () {
                if (file.size > 10 * 1024 * 1024) {
                    problems.push(file.name + ": files can be up to 10 MB.");
                    return;
                }
                var body = new FormData();
                body.append("RecordId", recordId);
                body.append("Label", labels[n].value);
                body.append("upload", file);
                return $.ajax({url: "/upload_medical_file", type: "POST", data: body, processData: false, contentType: false})
                    .then(function (result) {
                        if (result.status !== "success") { problems.push(file.name + ": " + result.message); }
                    }, function () {
                        problems.push(file.name + ": couldn't upload it.");
                        return $.Deferred().resolve();
                    });
            });
        }, $.Deferred().resolve().promise()).then(function () { return problems; });
    }

    function remove(url, id, question) {
        if (!window.confirm(question)) { return; }
        $.ajax({url: url, type: "POST", data: {Id: id}})
            .done(function (result) {
                if (result !== "success") { window.appToast("Couldn't delete it.", "danger"); }
                resetForm();
                load();
            })
            .fail(function () { window.appToast("Couldn't delete it.", "danger"); });
    }

    $(function () {
        var form = byId("med-form");
        if (!form) { return; } // logged-out view
        resetForm();
        byId("med-cancel-btn").addEventListener("click", resetForm);
        byId("med-files").addEventListener("change", renderFileLabels);
        byId("med-search").addEventListener("input", renderList);
        byId("med-filter").addEventListener("change", renderList);

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            var button = byId("med-save-btn");
            window.setBusy(button, true);
            $.ajax({url: "/save_medical", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result.status !== "success") {
                        window.appToast(result.message, "danger");
                        window.setBusy(button, false);
                        return;
                    }
                    upload(result.id).then(function (problems) {
                        window.setBusy(button, false);
                        window.appToast(problems.length ? "Saved, but " + problems.join(" ") : "Saved.",
                            problems.length ? "warning" : "success");
                        resetForm();
                        load();
                    });
                })
                .fail(function () {
                    window.appToast("Couldn't save that. Please try again.", "danger");
                    window.setBusy(button, false);
                });
        });

        byId("med-list").addEventListener("click", function (e) {
            var clicked = e.target.closest("[data-action]");
            if (!clicked) { return; }
            var id = clicked.closest("[data-id]").dataset.id;
            if (clicked.dataset.action === "edit") {
                startEdit(data.records.find(function (r) { return r._id === id; }));
            } else if (clicked.dataset.action === "delete") {
                remove("/delete_medical", id, "Delete this record and its attachments?");
            } else {
                remove("/delete_medical_file", clicked.closest("[data-file]").dataset.file, "Delete this file?");
            }
        });

        load();
    });
})();
