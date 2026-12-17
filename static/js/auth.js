// Login and Register pages (Views/Templates/Login.html, Register.html, AuthLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    function showError(message) {
        var box = document.getElementById("auth-error");
        box.textContent = message;
        box.classList.toggle("d-none", !message);
    }

    // Show / hide password buttons.
    function initReveal() {
        document.querySelectorAll("[data-reveal]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var input = document.getElementById(btn.dataset.reveal);
                var show = input.type === "password";
                input.type = show ? "text" : "password";
                btn.querySelector("i").className = show ? "bi bi-eye-slash" : "bi bi-eye";
                btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
                btn.title = btn.getAttribute("aria-label");
            });
        });
    }

    function initLogin(form) {
        var user = document.getElementById("login-user");
        var password = document.getElementById("login-password");
        var btn = document.getElementById("login-btn");

        // After registering, /login?UserId=... prefills the user ID.
        var prefill = new URLSearchParams(window.location.search).get("UserId");
        if (prefill) {
            user.value = prefill;
            password.focus();
        }

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            showError("");
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                (user.value ? password : user).focus();
                return;
            }
            window.setBusy(btn, true);
            $.ajax({url: "/checklogin", type: "POST", data: {UserId: user.value, password: password.value}})
                .done(function (res) {
                    if (res === "success") {
                        window.location.href = "/summary";
                        return;
                    }
                    showError("That user ID and password don't match. Check them and try again.");
                    password.value = "";
                    password.focus();
                    window.setBusy(btn, false);
                })
                .fail(function () {
                    showError("Couldn't log in right now. Please try again.");
                    window.setBusy(btn, false);
                });
        });
    }

    function initRegister(form) {
        var user = document.getElementById("register-user");
        var password = document.getElementById("register-password");
        var confirm = document.getElementById("register-confirm");
        var passwordError = document.getElementById("register-password-error");
        var confirmError = document.getElementById("register-confirm-error");
        var btn = document.getElementById("register-btn");
        var min = Number(form.dataset.passwordMin);

        // Extra checks the browser can't do on its own: matching passwords, and bcrypt's 72-byte limit.
        function check() {
            var tooLong = new TextEncoder().encode(password.value).length > 72;
            password.setCustomValidity(tooLong ? "too long" : "");
            passwordError.textContent = tooLong ? "That's too long. Use at most 72 bytes (about 72 letters)."
                : "Use at least " + min + " characters.";
            confirm.setCustomValidity(confirm.value === password.value ? "" : "mismatch");
            confirmError.textContent = confirm.value ? "The passwords don't match." : "Re-enter your password.";
        }
        [password, confirm].forEach(function (el) { el.addEventListener("input", check); });
        user.addEventListener("input", function () { user.value = user.value.replace(/\s/g, ""); });

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            showError("");
            check();
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                var firstBad = form.querySelector(":invalid");
                if (firstBad) { firstBad.focus(); }
                return;
            }
            window.setBusy(btn, true);
            var userId = user.value.trim();
            $.ajax({url: "/postregistration", type: "POST", data: {UserId: userId, Password: password.value}})
                .done(function (res) {
                    if (res === "success") {
                        window.appToastAfterReload("Account created. Log in to get started.", "success");
                        window.location.href = "/login?UserId=" + encodeURIComponent(userId);
                        return;
                    }
                    if (res === "exists") {
                        showError("That user ID is already taken. Try a different one.");
                        user.focus();
                    } else if (res === "invalid") {
                        showError("Check the user ID and password rules, then try again.");
                    } else {
                        showError("Couldn't create the account right now. Please try again.");
                    }
                    window.setBusy(btn, false);
                })
                .fail(function () {
                    showError("Couldn't create the account right now. Please try again.");
                    window.setBusy(btn, false);
                });
        });
    }

    $(function () {
        initReveal();
        var login = document.getElementById("auth-login-form");
        var register = document.getElementById("auth-register-form");
        if (login) { initLogin(login); }
        if (register) { initRegister(register); }
    });
})();
