// The TMDB key card on the Settings page. Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    $(function () {
        var card = document.getElementById("tmdb");
        if (!card) { return; }
        var form = document.getElementById("tmdb-form");
        var input = document.getElementById("tmdb-key");
        var saveBtn = document.getElementById("tmdb-save");
        var testBtn = document.getElementById("tmdb-test");
        var removeBtn = document.getElementById("tmdb-remove");

        // hint: the last four characters of the saved key, or "" when there's none.
        function show(hint) {
            document.getElementById("tmdb-status").textContent =
                hint ? "A key ending in " + hint + " is saved." : "No key saved.";
            saveBtn.querySelector(".tmdb-save-label").textContent = hint ? "Replace" : "Save";
            testBtn.classList.toggle("d-none", !hint);
            removeBtn.classList.toggle("d-none", !hint);
        }

        function send(button, url, data, done) {
            window.setBusy(button, true);
            $.ajax({url: url, type: "POST", data: data})
                .done(done)
                .fail(function () { window.appToast("Something went wrong. Please try again.", "danger"); })
                .always(function () { window.setBusy(button, false); });
        }

        var toggle = document.getElementById("recommendations-on");
        toggle.addEventListener("change", function () {
            var on = toggle.checked;
            function undo() {
                toggle.checked = !on;
                window.appToast("Couldn't save that. Please try again.", "danger");
            }
            $.ajax({url: "/save_recommendation_setting", type: "POST", data: {Enabled: on ? "on" : "off"}})
                .done(function (result) {
                    if (result !== "success") { undo(); return; }
                    window.appToast(on ? "Recommendations turned on." : "Recommendations turned off.", "success");
                })
                .fail(undo);
        });

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            var key = input.value.trim();
            send(saveBtn, "/save_tmdb_key", {Key: key}, function (result) {
                if (result !== "success") {
                    window.appToast("That doesn't look like a TMDB key.", "danger");
                    return;
                }
                input.value = "";
                show(key.slice(-4));
                window.appToast("Key saved.", "success");
            });
        });

        testBtn.addEventListener("click", function () {
            send(testBtn, "/test_tmdb_key", {}, function (result) {
                var messages = {
                    ok: ["TMDB accepted the key.", "success"],
                    invalid: ["TMDB refused the key.", "danger"],
                    unreachable: ["Couldn't reach TMDB. Try again later.", "warning"]
                };
                var message = messages[result] || ["Couldn't test the key.", "danger"];
                window.appToast(message[0], message[1]);
            });
        });

        removeBtn.addEventListener("click", function () {
            if (!window.confirm("Remove the TMDB key for everyone on this server?")) { return; }
            send(removeBtn, "/delete_tmdb_key", {}, function (result) {
                if (result !== "success") {
                    window.appToast("Couldn't remove the key.", "danger");
                    return;
                }
                show("");
                window.appToast("Key removed.", "success");
            });
        });
    });
})();
