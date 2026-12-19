// Backup and restore on the Settings page. Requires app.js.
(function () {
    "use strict";

    var token = document.querySelector('meta[name="csrf-token"]');
    var file = document.getElementById("backup-file");
    if (!file) { return; }   // logged-out view
    var downloadButton = document.getElementById("backup-download");
    var checkButton = document.getElementById("backup-check");
    var restoreButton = document.getElementById("backup-restore");
    var preview = document.getElementById("backup-preview");

    function post(url, body) {
        return fetch(url, {method: "POST", body: body, credentials: "same-origin",
            headers: {"X-CSRF-Token": token.content}}).then(function (response) {
            if (!response.ok) { throw new Error(response.status); }
            return response;
        });
    }

    // Resolves once the backup has been handed to the browser to save.
    function download() {
        return post("/backup").then(function (response) {
            if ((response.headers.get("Content-Type") || "").indexOf("application/zip") !== 0) {
                throw new Error("not a backup");
            }
            var match = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") || "");
            return response.blob().then(function (blob) {
                var link = document.createElement("a");
                link.href = URL.createObjectURL(blob);
                link.download = match ? match[1] : "trackiteasy-backup.zip";
                document.body.appendChild(link);
                link.click();
                link.remove();
                setTimeout(function () { URL.revokeObjectURL(link.href); }, 60000);
                document.getElementById("backup-last").textContent = "Last backup: today.";
            });
        });
    }

    function upload(url) {
        var body = new FormData();
        body.append("backup", file.files[0]);
        return post(url, body).then(function (response) { return response.json(); }).then(function (result) {
            if (result.status !== "success") { throw new Error(result.message); }
            return result;
        });
    }

    function failed(error, fallback) {
        // Messages from the server are sentences; anything else gets the general one.
        window.appToast(/\.$/.test(error.message) ? error.message : fallback, "danger");
    }

    downloadButton.addEventListener("click", function () {
        window.setBusy(downloadButton, true);
        download()
            .catch(function (error) { failed(error, "Couldn't make the backup."); })
            .then(function () { window.setBusy(downloadButton, false); });
    });

    file.addEventListener("change", function () {
        preview.classList.add("d-none");
        checkButton.disabled = !file.files.length;
    });

    checkButton.addEventListener("click", function () {
        window.setBusy(checkButton, true);
        upload("/restore_preview")
            .then(function (result) {
                document.getElementById("backup-about").textContent =
                    "Made " + result.created + " by " + result.user + ".";
                document.getElementById("backup-counts").innerHTML = result.contents.map(function (row) {
                    return "<li>" + window.escapeHtml(row[0]) + ": <span class=\"fw-semibold\">" + Number(row[1]) + "</span></li>";
                }).join("") || "<li>No records.</li>";
                preview.classList.remove("d-none");
            })
            .catch(function (error) { failed(error, "Couldn't read that file."); })
            .then(function () { window.setBusy(checkButton, false); });
    });

    restoreButton.addEventListener("click", function () {
        if (!window.confirm("Replace all your data with this backup? A backup of what you have now is downloaded first.")) {
            return;
        }
        window.setBusy(restoreButton, true);
        download()
            .then(function () { return upload("/restore_backup"); })
            .then(function () {
                window.appToastAfterReload("Backup restored.", "success");
                window.location.reload();
            })
            .catch(function (error) {
                failed(error, "Couldn't restore. Your data hasn't been changed.");
                window.setBusy(restoreButton, false);
            });
    });
})();
