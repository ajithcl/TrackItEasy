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

    // Toggle a button's busy state (disables it and shows its spinner, if any).
    window.setBusy = function (button, busy) {
        if (!button) { return; }
        button.disabled = busy;
        var spinner = button.querySelector(".spinner-border");
        if (spinner) { spinner.classList.toggle("d-none", !busy); }
    };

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
