// Shared helpers for pages using AppLayout.html (Bootstrap 5).
(function () {
    "use strict";

    var inrFormatter = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 0
    });

    // Format a number as Indian rupees, e.g. 123456 -> "₹1,23,456".
    window.formatINR = function (value) {
        var n = Number(value);
        return inrFormatter.format(isNaN(n) ? 0 : n);
    };

    // Like formatINR, but keeps the paise when there are any, e.g. 10.5 -> "₹10.50".
    var paiseFormatter = new Intl.NumberFormat("en-IN", {style: "currency", currency: "INR", minimumFractionDigits: 2});
    window.formatINRExact = function (value) {
        var n = Number(value) || 0;
        return Number.isInteger(n) ? inrFormatter.format(n) : paiseFormatter.format(n);
    };

    // Escape text before inserting it into HTML.
    window.escapeHtml = function (value) {
        return String(value == null ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    };

    // Show a Bootstrap toast. type: "success" | "danger" | "warning" | "info".
    window.appToast = function (message, type) {
        var container = document.getElementById("appToasts");
        if (!container || !window.bootstrap) {
            window.alert(message);
            return;
        }
        var icons = {success: "check-circle-fill", danger: "x-circle-fill", warning: "exclamation-triangle-fill", info: "info-circle-fill"};
        type = icons[type] ? type : "info";
        var el = document.createElement("div");
        el.className = "toast align-items-center text-bg-" + type + " border-0";
        el.setAttribute("role", type === "danger" ? "alert" : "status");
        el.setAttribute("aria-live", type === "danger" ? "assertive" : "polite");
        el.setAttribute("aria-atomic", "true");
        el.innerHTML =
            '<div class="d-flex"><div class="toast-body"><i class="bi bi-' + icons[type] + ' me-2"></i>' +
            window.escapeHtml(message) + '</div>' +
            '<button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>';
        container.appendChild(el);
        el.addEventListener("hidden.bs.toast", function () { el.remove(); });
        new bootstrap.Toast(el, {delay: 4000}).show();
    };

    // Show a toast after the next page load (e.g. save, then reload the list).
    window.appToastAfterReload = function (message, type) {
        try {
            sessionStorage.setItem("appFlash", JSON.stringify({message: message, type: type}));
        } catch (e) { /* storage unavailable: skip the toast */ }
    };

    // Format an ISO date (YYYY-MM-DD) as "17 Dec 2026". Empty input gives "".
    window.formatDate = function (iso) {
        var parts = String(iso || "").split("-");
        if (parts.length !== 3) { return iso || ""; }
        var d = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
        return isNaN(d) ? iso : d.toLocaleDateString("en-IN", {day: "numeric", month: "short", year: "numeric"});
    };

    // Asks before saving a weight far from a recent one, which is usually a typo.
    // previous: {weight, date} or null. Returns true to go ahead.
    window.confirmWeight = function (value, previous, date) {
        if (!previous || Math.abs(value - previous.weight) < 3 ||
                (new Date(date) - new Date(previous.date)) / 86400000 > 14) {
            return true;
        }
        return window.confirm(value.toFixed(1) + " kg is a big change from " + previous.weight.toFixed(1) + " kg on " +
            window.formatDate(previous.date) + ". Save it?");
    };

    // Toggle a button's busy state (disables it and shows its spinner, if any).
    window.setBusy = function (button, busy) {
        if (!button) { return; }
        button.disabled = busy;
        var spinner = button.querySelector(".spinner-border");
        if (spinner) { spinner.classList.toggle("d-none", !busy); }
    };

    // Sorting and paging for a table whose rows are held in JavaScript.
    //   head:  the <thead>; each sortable <th> has data-sort="<name>"
    //   pager: an empty element below the table
    //   columns: {name: {value: function (row), firstDir: "asc" | "desc"}}
    //   sort: {key: name, dir: "asc" | "desc"} to start with
    //   onChange: called after a header or pager click; re-render by calling apply() again
    // apply(rows) sorts them and returns the current page. reset() goes back to page 1.
    window.createTableView = function (options) {
        var pageSize = options.pageSize || 20;
        var sort = {key: options.sort.key, dir: options.sort.dir};
        var page = 1;
        var headers = options.head.querySelectorAll("th[data-sort]");
        var pager = options.pager;

        headers.forEach(function (th) {
            var button = document.createElement("button");
            button.type = "button";
            button.className = "th-sort";
            button.innerHTML = window.escapeHtml(th.textContent.trim()) + '<i class="bi" aria-hidden="true"></i>';
            th.textContent = "";
            th.appendChild(button);
            button.addEventListener("click", function () {
                var key = th.dataset.sort;
                if (sort.key === key) {
                    sort.dir = sort.dir === "asc" ? "desc" : "asc";
                } else {
                    sort = {key: key, dir: options.columns[key].firstDir || "asc"};
                }
                page = 1;
                showSort();
                options.onChange();
            });
        });

        function showSort() {
            headers.forEach(function (th) {
                var active = th.dataset.sort === sort.key;
                th.setAttribute("aria-sort", !active ? "none" : sort.dir === "asc" ? "ascending" : "descending");
                th.querySelector("i").className = "bi " +
                    (!active ? "bi-arrow-down-up" : sort.dir === "asc" ? "bi-arrow-up" : "bi-arrow-down");
            });
        }

        pager.addEventListener("click", function (e) {
            var button = e.target.closest("[data-step]");
            if (!button || button.disabled) { return; }
            var step = button.dataset.step;
            page += Number(step);
            options.onChange();
            // The pager is redrawn, so put keyboard focus back on the same button.
            var next = pager.querySelector('[data-step="' + step + '"]:not(:disabled)') ||
                pager.querySelector("[data-step]:not(:disabled)");
            if (next) { next.focus(); }
        });

        function renderPager(total, pages) {
            pager.classList.toggle("d-none", total <= pageSize);
            if (total <= pageSize) { pager.innerHTML = ""; return; }
            var first = (page - 1) * pageSize + 1;
            var last = Math.min(page * pageSize, total);
            pager.innerHTML =
                '<span class="small text-secondary">' + first + "&ndash;" + last + " of " + total + "</span>" +
                '<div class="btn-group btn-group-sm">' +
                '<button type="button" class="btn btn-outline-secondary" data-step="-1"' + (page === 1 ? " disabled" : "") +
                '><i class="bi bi-chevron-left" aria-hidden="true"></i> Previous</button>' +
                '<button type="button" class="btn btn-outline-secondary" data-step="1"' + (page === pages ? " disabled" : "") +
                '>Next <i class="bi bi-chevron-right" aria-hidden="true"></i></button></div>';
        }

        showSort();

        return {
            apply: function (rows) {
                var value = options.columns[sort.key].value;
                var direction = sort.dir === "asc" ? 1 : -1;
                // Array sort is stable, so ties keep the order the rows came in.
                var sorted = rows.slice().sort(function (a, b) {
                    var x = value(a), y = value(b);
                    // Text comparison gets decimals and negative numbers wrong.
                    if (typeof x === "number" && typeof y === "number") { return direction * (x - y); }
                    return direction * String(x || "").localeCompare(String(y || ""), undefined,
                        {numeric: true, sensitivity: "base"});
                });
                var pages = Math.max(1, Math.ceil(sorted.length / pageSize));
                page = Math.min(Math.max(page, 1), pages);
                renderPager(sorted.length, pages);
                return sorted.slice((page - 1) * pageSize, page * pageSize);
            },
            reset: function () { page = 1; }
        };
    };

    // Send the CSRF token with every same-site jQuery request that can change something.
    if (window.jQuery) {
        var meta = document.querySelector('meta[name="csrf-token"]');
        window.jQuery.ajaxPrefilter(function (options, original, xhr) {
            if (meta && !options.crossDomain && !/^(GET|HEAD|OPTIONS)$/i.test(options.type)) {
                xhr.setRequestHeader("X-CSRF-Token", meta.content);
            }
        });
        // A 403 means the token is stale, e.g. this tab was open across a logout or login.
        window.jQuery(document).ajaxError(function (event, xhr) {
            if (xhr.status === 403) { window.appToast("This page is out of date. Reload it and try again.", "warning"); }
        });
    }

    document.addEventListener("DOMContentLoaded", function () {
        // Highlight the current page in the sidebar.
        var path = window.location.pathname;
        document.querySelectorAll(".app-nav-link").forEach(function (link) {
            if (link.getAttribute("href") === path) {
                link.classList.add("active");
                link.setAttribute("aria-current", "page");
            }
        });

        // Render server-provided amounts as rupees.
        document.querySelectorAll("[data-inr]").forEach(function (el) {
            el.textContent = window.formatINR(el.getAttribute("data-inr"));
        });

        // Render server-provided ISO dates in a readable form.
        document.querySelectorAll("[data-date]").forEach(function (el) {
            el.textContent = window.formatDate(el.getAttribute("data-date"));
        });

        // Show a toast queued by appToastAfterReload.
        try {
            var flash = JSON.parse(sessionStorage.getItem("appFlash") || "null");
            sessionStorage.removeItem("appFlash");
            if (flash && flash.message) { window.appToast(flash.message, flash.type); }
        } catch (e) { /* ignore malformed flash */ }
    });
})();
