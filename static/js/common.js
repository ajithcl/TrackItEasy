// Shared by AppLayout and AuthLayout. Page logic lives in static/js/<page>.js.
$(document).ready(function () {

    // Logout (the user menu, and the "Log out" link on the login page when already logged in)
    $(document).on('click', '#logout-link', function (e) {
        e.preventDefault();
        $.ajax({url: '/logout', type: 'POST'})
            .done(function (res) {
                if (res == "success") {
                    window.location.href = "/login";
                } else {
                    window.appToast("Couldn't log out. Please try again.", "danger");
                }
            })
            .fail(function () { window.appToast("Couldn't log out. Please try again.", "danger"); });
    });

});
