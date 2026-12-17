$(document).ready(function () {

    // Login form submision
    $(document).on('submit', '#login-form', function (e) {
        e.preventDefault();

        var formdata = $(this).serialize();
        $.ajax({
            url: '/checklogin',
            type: 'POST',
            data: formdata,
            success: function (res) {
                if (res == 'error') {
                    alert('Login failure');
                }
                else {
                    window.location.href = "/summary";
                };
            }
        });
    });

    // Logout
    $(document).on('click', '#logout-link', function (e) {
        e.preventDefault();
        $.ajax({
            url: '/logout',
            type: 'GET',
            success: function (res) {
                if (res == "success") {
                    window.location.href = "/login";
                }
                else {
                    alert("Error while logging out!");
                }
            }
        })
    })

    // Registration form submission

    $(document).on("submit", "#register-form", function (e) {
        e.preventDefault();

        var formData = $(this).serialize();
        $.ajax({
            url: '/postregistration',
            type: 'POST',
            data: formData,
            success: function (res) {
                if (res == "success") {
                    showMsgCard("Account created successfully! Sign in to see your content.", 'register-form', 'afterbtn');
                }
                else {
                    showMsgCard("Account creation failed. Try with different username.", 'register-form', 'afterbtn');
                    setTimeout(MsgCardTimeOut, 5000);
                };
            }
        });
    });

})

//for showing message card
function showMsgCard(ipError, insideElement, insertBeforeElement) {
    const errDiv = document.createElement('div');
    errDiv.className = 'errorAlert text-warning';
    errDiv.appendChild(document.createTextNode(ipError));
    elmtInside = document.getElementById(insideElement);
    elmtBefore = document.getElementById(insertBeforeElement);
    elmtInside.insertBefore(errDiv, elmtBefore);
}

// for removing message card
function MsgCardTimeOut() {
    document.querySelector('.errorAlert').remove();
}

