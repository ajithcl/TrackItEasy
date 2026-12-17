$(document).ready(function () {

    // Greeting in summary page
    elmt_greeting = document.getElementById('set-greetings')
    if (elmt_greeting != null){
        let time = new Date();
        let greeting="";
        time = time.getHours();
        if (time < 12) {
        greeting = "Good Morning ";
        } else if (time >= 12 && time < 15) {
        greeting = "Good Afternoon ";
        }
        else if (time >= 15 && time < 20) {
        greeting = "Good Evening"
        }
        else { greeting = "Greetings " }
        elmt_greeting.appendChild(document.createTextNode(greeting));
    }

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

function setimojiaction(inputType){
    if (inputType == "happy"){
        txt = "Good to know that you are happy, Keep going..!";
    }
    else if (inputType == "sad"){
        txt = "No worries...Things will get better."
    }

    $.ajax({
        url: '/savefeeling',
        type: 'POST',
        data: {"Feeling" : inputType},
        success: function(result){
            const msg = document.createElement('div');
            msg.className = "alert-success text-center";
            msg.id = "feelingtext";
            msg.appendChild(document.createTextNode(txt));
            document.getElementById('feelingmsgspace').appendChild(msg);
            setTimeout(removeMsg, 2000)
        }
    })
    function removeMsg(){
        document.getElementById("feelingtext").remove();
    }
}

