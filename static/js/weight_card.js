// Quick weight entry on the Summary page's weight card. Requires jQuery and app.js.
(function () {
    "use strict";

    $(function () {
        var form = document.getElementById("weight-quick-form");
        if (!form) { return; } // logged-out view
        var input = document.getElementById("weight-quick-value");

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            var value = Number(input.value);
            var previous = form.dataset.previous ? {weight: Number(form.dataset.previous), date: form.dataset.previousDate} : null;
            if (!window.confirmWeight(value, previous, form.dataset.today)) { return; }

            var button = document.getElementById("weight-quick-save");
            window.setBusy(button, true);
            $.ajax({url: "/save_weight", type: "POST", data: {Date: form.dataset.today, Weight: value}})
                .done(function (result) {
                    if (result !== "success") {
                        window.appToast("Couldn't save that. Please check the weight.", "danger");
                        window.setBusy(button, false);
                        return;
                    }
                    window.appToastAfterReload("Weight saved.", "success");
                    window.location.reload();
                })
                .fail(function () {
                    window.appToast("Couldn't save that. Please try again.", "danger");
                    window.setBusy(button, false);
                });
        });
    });
})();
