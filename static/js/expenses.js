// Expenses page (Views/Templates/Expenses.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    function todayIso() {
        var d = new Date();
        var month = String(d.getMonth() + 1).padStart(2, "0");
        var day = String(d.getDate()).padStart(2, "0");
        return d.getFullYear() + "-" + month + "-" + day;
    }

    // /getcurrentmonthexpensedetails returns JSON records separated by "`^`", or "error".
    function parseExpenseRecords(result) {
        if (typeof result !== "string" || result === "error") { return null; }
        var records = [];
        result.split("`^`").forEach(function (chunk) {
            if (chunk.trim().length) { records.push(JSON.parse(chunk)); }
        });
        return records;
    }

    function setStat(id, amount) {
        var el = document.getElementById(id);
        if (el) {
            el.setAttribute("data-inr", amount);
            el.textContent = window.formatINR(amount);
        }
    }

    var transactions = [];    // this month's records, newest first
    var view;                 // sorting and paging (app.js createTableView)

    // Draws the current page. The footer total and the stat cards cover every record.
    function renderRows() {
        var body = document.getElementById("txn-body");
        body.innerHTML = view.apply(transactions).map(function (r) {
            return "<tr>" +
                '<td class="text-nowrap">' + window.escapeHtml(window.formatDate(r.ExpenseDate)) + "</td>" +
                '<td><span class="category-pill">' + window.escapeHtml(r.Category) + "</span></td>" +
                '<td class="text-secondary d-none d-sm-table-cell">' + (r.Description ? window.escapeHtml(r.Description) : "&mdash;") + "</td>" +
                '<td class="text-end amount">' + window.formatINR(Number(r.Amount) || 0) + "</td>" +
                "</tr>";
        }).join("");
        body.closest(".app-table-wrap").scrollTop = 0;
    }

    function renderTransactions(records) {
        var body = document.getElementById("txn-body");
        var count = document.getElementById("txn-count");
        var table = body.closest("table");
        var oldFoot = table.querySelector("tfoot");
        if (oldFoot) { oldFoot.remove(); }

        // Also hides the pager when there's nothing to show.
        transactions = records || [];
        if (transactions.length === 0) { view.apply(transactions); }

        if (records === null) {
            body.innerHTML = '<tr><td colspan="4" class="text-center text-danger py-5">' +
                '<i class="bi bi-exclamation-circle me-2"></i>Couldn\'t load transactions.</td></tr>';
            count.textContent = "";
            return;
        }
        if (records.length === 0) {
            body.innerHTML = '<tr><td colspan="4" class="text-center text-secondary py-5">' +
                '<i class="bi bi-inbox d-block fs-3 mb-2"></i>No expenses recorded this month yet.</td></tr>';
            count.textContent = "0 entries";
            return;
        }

        records.sort(function (a, b) { return String(b.ExpenseDate).localeCompare(String(a.ExpenseDate)); });
        var total = 0, todayTotal = 0, today = todayIso();
        records.forEach(function (r) {
            var amount = Number(r.Amount) || 0;
            total += amount;
            if (r.ExpenseDate === today) { todayTotal += amount; }
        });
        renderRows();

        var foot = document.createElement("tfoot");
        foot.innerHTML = '<tr><td colspan="2">Total</td><td class="d-none d-sm-table-cell"></td><td class="text-end amount">' + window.formatINR(total) + "</td></tr>";
        table.appendChild(foot);

        count.textContent = records.length + (records.length === 1 ? " entry" : " entries");
        setStat("stat-month", total);
        setStat("stat-today", todayTotal);
    }

    function loadTransactions() {
        $.ajax({url: "/getcurrentmonthexpensedetails", type: "GET", cache: false})
            .done(function (result) {
                var records;
                try { records = parseExpenseRecords(result); } catch (e) { records = null; }
                renderTransactions(records);
            })
            .fail(function () { renderTransactions(null); });
    }

    function initEntryForm() {
        var form = document.getElementById("expense-form");
        var dateInput = document.getElementById("expense-date");
        var saveBtn = document.getElementById("expense-save-btn");
        dateInput.value = todayIso();

        document.getElementById("add-expense-btn").addEventListener("click", function (e) {
            e.preventDefault();
            document.getElementById("expense-form-card").scrollIntoView({behavior: "smooth", block: "start"});
            document.getElementById("expense-amount").focus({preventScroll: true});
        });

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            var amount = document.getElementById("expense-amount");
            amount.setCustomValidity(Number(amount.value) > 0 ? "" : "invalid");
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            window.setBusy(saveBtn, true);
            $.ajax({url: "/save_expense", type: "POST", data: $(form).serialize()})
                .done(function (result) {
                    if (result === "success") {
                        window.appToast("Expense saved.", "success");
                        form.reset();
                        form.classList.remove("was-validated");
                        dateInput.value = todayIso();
                        view.reset();
                        loadTransactions();
                    } else {
                        window.appToast("Couldn't save the expense. Please try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't save the expense. Please try again.", "danger"); })
                .always(function () { window.setBusy(saveBtn, false); });
        });
    }

    function renderUploadResult(summary) {
        var box = document.getElementById("upload-result");
        var type = summary.failed === 0 && summary.ok > 0 ? "success" : (summary.ok > 0 ? "warning" : "danger");
        var heading = summary.ok + " imported" + (summary.failed ? ", " + summary.failed + " failed" : "");
        if (summary.ok === 0 && !summary.failed) { heading = "Nothing was imported"; }
        var errors = (summary.errors || []).slice(0, 8).map(function (msg) {
            return "<li>" + window.escapeHtml(msg) + "</li>";
        }).join("");
        var more = (summary.errors || []).length > 8 ? '<div class="small mt-1">…and ' + (summary.errors.length - 8) + " more</div>" : "";
        box.innerHTML = '<div class="alert alert-' + type + ' mb-0"><div class="fw-semibold">' + window.escapeHtml(heading) + "</div>" +
            (errors ? '<ul class="small mb-0 mt-2 ps-3">' + errors + "</ul>" + more : "") + "</div>";
    }

    function initImport() {
        var form = document.getElementById("expense-upload-form");
        var fileInput = document.getElementById("expense-file");
        var fileName = document.getElementById("expense-file-name");
        var dropzone = document.getElementById("dropzone");
        var uploadBtn = document.getElementById("upload-btn");
        var modal = document.getElementById("importModal");

        function showFileName() {
            var hasFile = fileInput.files && fileInput.files.length > 0;
            fileName.textContent = hasFile ? fileInput.files[0].name : ".xlsx or .xls";
            fileName.classList.toggle("is-selected", hasFile);
            document.getElementById("upload-result").innerHTML = "";
        }

        fileInput.addEventListener("change", showFileName);

        ["dragenter", "dragover"].forEach(function (evt) {
            dropzone.addEventListener(evt, function (e) { e.preventDefault(); dropzone.classList.add("is-dragover"); });
        });
        ["dragleave", "drop"].forEach(function (evt) {
            dropzone.addEventListener(evt, function (e) { e.preventDefault(); dropzone.classList.remove("is-dragover"); });
        });
        dropzone.addEventListener("drop", function (e) {
            if (e.dataTransfer && e.dataTransfer.files.length) {
                fileInput.files = e.dataTransfer.files;
                showFileName();
            }
        });

        modal.addEventListener("hidden.bs.modal", function () {
            form.reset();
            showFileName();
        });

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!fileInput.files || !fileInput.files.length) {
                window.appToast("Choose an Excel file first.", "warning");
                return;
            }
            window.setBusy(uploadBtn, true);
            $.ajax({url: "/upload_expenses", type: "POST", data: new FormData(form), processData: false, contentType: false})
                .done(function (result) {
                    var summary;
                    try {
                        summary = typeof result === "string" ? JSON.parse(result) : result;
                    } catch (err) {
                        window.appToast("Upload failed: unexpected server response.", "danger");
                        return;
                    }
                    renderUploadResult(summary);
                    if (summary.ok > 0) {
                        window.appToast(summary.ok + " expense(s) imported.", "success");
                        view.reset();
                        loadTransactions();
                    }
                })
                .fail(function () { window.appToast("Upload failed. Please try again.", "danger"); })
                .always(function () { window.setBusy(uploadBtn, false); });
        });
    }

    function initTrend() {
        var btn = document.getElementById("trend-load-btn");
        var img = document.getElementById("trend-img");
        btn.addEventListener("click", function () {
            window.setBusy(btn, true);
            $.ajax({url: "/getAllExpenseTrend", type: "GET", cache: false})
                .done(function (result) {
                    if (result && result !== "error") {
                        img.onload = function () {
                            document.getElementById("trend-placeholder").classList.add("d-none");
                            img.classList.remove("d-none");
                        };
                        img.src = "/" + String(result).replace(/^\//, "") + "?t=" + Date.now();
                    } else {
                        window.appToast("No expense data to chart yet.", "warning");
                    }
                })
                .fail(function () { window.appToast("Couldn't generate the trend chart.", "danger"); })
                .always(function () { window.setBusy(btn, false); });
        });
    }

    $(function () {
        if (!document.getElementById("expense-form")) { return; } // logged-out view
        view = window.createTableView({
            head: document.querySelector("#txn-table thead"),
            pager: document.getElementById("txn-pager"),
            sort: {key: "date", dir: "desc"},
            columns: {
                date: {value: function (r) { return r.ExpenseDate; }, firstDir: "desc"},
                category: {value: function (r) { return r.Category; }},
                description: {value: function (r) { return r.Description; }},
                amount: {value: function (r) { return Number(r.Amount) || 0; }, firstDir: "desc"}
            },
            onChange: renderRows
        });
        initEntryForm();
        initImport();
        initTrend();
        loadTransactions();
    });
})();
