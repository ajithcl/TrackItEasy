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

    // Learning save button
    $(document).on("click", "#btnsavelearning", function(e){
        e.preventDefault();
        subject = $("#subject").val();
        formData = {"Subject" : subject};
        $.ajax({
            url: '/savelearning',
            type: 'POST',
            data: formData,
            success : function (result){
                if (result == "success"){
                    alertElmt = document.createElement('div');
                    alertElmt.className="alert alert-success";
                    alertElmt.id="learningresultalert";
                    alertElmt.setAttribute("role", "alert");
                    alertElmt.appendChild(document.createTextNode("Subject saved."));
                    insideElmt = document.getElementById("learningentrydiv");
                    beforeElmt =  document.getElementById("AfterSaveplaceholder");
                    insideElmt.insertBefore(alertElmt, beforeElmt);
                    setTimeout(removeLearningMsg,2000);
                }
                else{
                    alertElmt = document.createElement('div');
                    alertElmt.className="alert alert-danger";
                    alertElmt.id="learningresultalert";
                    alertElmt.setAttribute("role", "alert");
                    alertElmt.appendChild(document.createTextNode("Subject didn't saved."));
                    insideElmt = document.getElementById("learningentrydiv");
                    beforeElmt =  document.getElementById("AfterSaveplaceholder");
                    insideElmt.insertBefore(alertElmt, beforeElmt);
                    setTimeout(removeLearningMsg,2000);
                }
            }
        })

    })

    //Reminders save form
    $(document).on("submit", "#form_reminder_input", function(e){
        var formData = $(this).serialize();
        $.ajax({
            url: '/savereminder',
            type : 'POST',
            data : formData,
            success : function (result){
                if (result != "success")
                    alert("Unable to save the record");
            }
        })
    })

    // Exercise single date entry save
    $(document).on("submit", "#exercise_single_entry_form", function(e){
        e.preventDefault();
        const form_element = document.getElementById('exercise_single_entry_form');
        const msg_space = document.getElementById('exercise_entry_msg_space');
        const div_element = document.createElement('div');
        var exercise_date = form_element.elements['ExerciseDate'].value;

        if (exercise_date == ""){
            div_element.className = "alert alert-warning text-center exercise-message";
            div_element.appendChild(document.createTextNode("Invalid exercise date!"));
            form_element.insertBefore(div_element, msg_space);
            setTimeout(clearExerciseEntryMessage, 2000);
            return;
        }
        var formData = $(this).serialize();

        $.ajax({
            url: '/updateExerciseStatus',
            type: 'POST',
            data: formData,
            success: function(result){
                if (result=="success"){
                    div_element.className = "alert alert-success text-center exercise-message";
                    div_element.appendChild(document.createTextNode("Exercise saved."));
                    form_element.insertBefore(div_element, msg_space);
                    setTimeout(clearExerciseEntryMessage, 2000);
                }
                else{
                div_element.className = "alert alert-danger text-center exercise-message";
                div_element.appendChild(document.createTextNode("Error while updating exercise."));
                form_element.insertBefore(div_element, msg_space);
                setTimeout(clearExerciseEntryMessage, 2000);
                }
            }
        })
    })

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

function removeLearningMsg(){
    document.getElementById("learningresultalert").remove();
}

//function for removing messages from Exercise form
function clearExerciseEntryMessage(){
    document.querySelector(".exercise-message").remove();
}

function getAllReminders(){
    $.ajax({
    url : '/getallreminders',
    type : 'GET',
    success : function (result){
        if (result==""){
            alert('No reminders');
        }
        else{
            reminder_all = document.getElementById('reminder_all');
            resultArray = result.split("`^`");
            jsonRecord={};
            htmlString="<table class='table table-striped'><tbody><thead>" +
            "<tr><th>Id</th>" +
            "<th>Name</th>" +
            "<th>StartDate</th>" +
            "<th>ReminderDate</th>" +
            "<th>IntervalPeriod</th>" +
            "<th>Comments</th>" +
            "<th></th>" +
            "</tr></thead><tbody>";
            quotes="'";
            resultArray.forEach(function(record){
                if (record.length!= 0){
                    jsonRecord=JSON.parse(record);
                    htmlString=htmlString+
                    '<tr>'+
                    '<td>' + jsonRecord['ReminderId']      + '</td>'+
                    '<td>' + jsonRecord['EventName']     + '</td>'+
                    '<td>' + jsonRecord['StartDate']      + '</td>'+
                    '<td>' + jsonRecord['ReminderDate']   + '</td>'+
                    '<td>' + jsonRecord['IntervalPeriod'] + '</td>'+
                    '<td>' + jsonRecord['Comments']       + '</td>'+
                    '<td>' +  "<button class=\"btn btn_icon\" onclick=\"reminder_row_delete(\'"+jsonRecord['_id']+"\')\"><i class=\"fa fa-trash\"></i></button>" + '</td>'
                    + '</tr>';
                    }
            });
            htmlString = htmlString + '</tbody></table>';
            reminder_all.innerHTML = htmlString;
            }
        }
    })
}

function reminder_row_delete(id){
    if (confirm('Delete Reminder?')==true){
        $.ajax({
            url : '/delete_reminder_one',
            data : {"_id" : id},
            type : 'POST',
            success : function (result){
                if (result == "error"){
                    alert("Error occured while deleting the journal record!");
                }
                else{
                    getAllReminders();
                }
            }
        })
    }
}