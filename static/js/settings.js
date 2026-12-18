// Settings page (Views/Templates/Settings.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    function itemHtml(value) {
        var safe = window.escapeHtml(value);
        return '<li class="setting-item" data-value="' + safe + '">' +
            '<span class="setting-value">' + safe + '</span>' +
            '<button type="button" class="btn btn-icon btn-sm text-danger setting-remove" aria-label="Remove ' + safe +
            '" title="Remove"><i class="bi bi-x-lg"></i></button></li>';
    }

    function syncEmpty(card) {
        var has = card.querySelector(".setting-item") !== null;
        card.querySelector(".setting-empty").classList.toggle("d-none", has);
    }

    function initCard(card) {
        var module = card.dataset.module;
        var attribute = card.dataset.attribute;
        var form = card.querySelector(".setting-form");
        var input = form.querySelector("input");
        var button = form.querySelector("button");
        var list = card.querySelector(".setting-items");

        function normalise() { return input.value.replace(/\s+/g, " ").trim(); }
        function check() { input.setCustomValidity(normalise() ? "" : "required"); }
        input.addEventListener("input", check);

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            check();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                input.focus();
                return;
            }
            var value = normalise();
            window.setBusy(button, true);
            $.ajax({url: "/addsetting", type: "POST", data: {Module: module, Attribute: attribute, Content: value}})
                .done(function (result) {
                    if (result === "success") {
                        list.insertAdjacentHTML("beforeend", itemHtml(value));
                        syncEmpty(card);
                        input.value = "";
                        form.classList.remove("was-validated");
                        window.appToast("Added “" + value + "”.", "success");
                    } else if (result === "exists") {
                        window.appToast("“" + value + "” is already in the list.", "warning");
                    } else {
                        window.appToast("Couldn't add that value. Please try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't add that value. Please try again.", "danger"); })
                .always(function () { window.setBusy(button, false); input.focus(); });
        });

        list.addEventListener("click", function (e) {
            var remove = e.target.closest(".setting-remove");
            if (!remove) { return; }
            var row = remove.closest(".setting-item");
            var value = row.dataset.value;
            remove.disabled = true;
            $.ajax({url: "/deletesetting", type: "POST", data: {Module: module, Attribute: attribute, Content: value}})
                .done(function (result) {
                    if (result === "success") {
                        row.remove();
                        syncEmpty(card);
                        window.appToast("Removed “" + value + "”.", "success");
                    } else {
                        remove.disabled = false;
                        window.appToast("Couldn't remove that value. Please try again.", "danger");
                    }
                })
                .fail(function () {
                    remove.disabled = false;
                    window.appToast("Couldn't remove that value. Please try again.", "danger");
                });
        });
    }

    $(function () {
        document.querySelectorAll(".setting-list").forEach(initCard);
    });
})();
