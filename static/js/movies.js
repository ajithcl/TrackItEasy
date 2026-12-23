// Movies page (Views/Templates/Movies.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
(function () {
    "use strict";

    var movies = [];          // all movies from /viewallmovies (newest first)
    var currentFilter = "watched";
    var view;                 // sorting and paging (app.js createTableView)

    function todayIso() {
        var d = new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    function isWatched(m) { return m.Watched === true || m.Watched === "True"; }

    // Same definitions as MoviesModel: watched movies dated up to today.
    function renderStats() {
        var today = todayIso();
        var monthPrefix = today.slice(0, 7);
        var yearPrefix = today.slice(0, 4);
        var watched = movies.filter(isWatched);
        document.getElementById("stat-month").textContent =
            watched.filter(function (m) { return m.WatchDate.slice(0, 7) === monthPrefix; }).length;
        document.getElementById("stat-year").textContent =
            watched.filter(function (m) { return m.WatchDate.slice(0, 4) === yearPrefix && m.WatchDate <= today; }).length;
        document.getElementById("stat-total").textContent = watched.length;
        document.getElementById("stat-watchlist").textContent = movies.length - watched.length;
    }

    function emptyRow(icon, text, cls) {
        return '<tr><td colspan="6" class="text-center py-5 ' + (cls || "text-secondary") + '">' +
            '<i class="bi bi-' + icon + ' d-block fs-3 mb-2"></i>' + window.escapeHtml(text) + "</td></tr>";
    }

    // The two thumbs for a watched movie; watchlist entries can't be rated.
    function ratingCell(m) {
        if (!isWatched(m)) { return '<span class="text-secondary">&mdash;</span>'; }
        return [["up", "Thumbs up", "btn-success"], ["down", "Thumbs down", "btn-danger"]].map(function (r) {
            var on = m.Rating === r[0];
            return '<button type="button" class="btn btn-sm me-1 ' + (on ? r[2] : "btn-light") + '"' +
                ' data-rate="' + r[0] + '" data-id="' + window.escapeHtml(m.Id) + '" aria-pressed="' + on + '"' +
                ' aria-label="' + r[1] + " for " + window.escapeHtml(m.MovieName) + '" title="' + r[1] + '">' +
                '<i class="bi bi-hand-thumbs-' + r[0] + (on ? "-fill" : "") + '" aria-hidden="true"></i></button>';
        }).join("");
    }

    // Tapping the selected thumb again clears the rating.
    function rate(id, choice) {
        var movie = movies.find(function (m) { return m.Id === id; });
        if (!movie || movie.saving) { return; }
        var rating = movie.Rating === choice ? "" : choice;
        movie.saving = true;
        $.ajax({url: "/rate_movie", type: "POST", data: {Id: id, Rating: rating}})
            .done(function (result) {
                if (result !== "success") {
                    window.appToast("Couldn't save the rating. Please try again.", "danger");
                    return;
                }
                movie.Rating = rating;
                renderList();
                var button = document.querySelector('#movie-body [data-id="' + id + '"][data-rate="' + choice + '"]');
                if (button) { button.focus(); }
            })
            .fail(function () { window.appToast("Couldn't save the rating. Please try again.", "danger"); })
            .always(function () { movie.saving = false; });
    }

    function actionCell(m) {
        return [["edit", "Edit", "bi-pencil"], ["delete", "Delete", "bi-trash"]].map(function (a) {
            var label = a[1] + " " + window.escapeHtml(m.MovieName);
            return '<button type="button" class="btn btn-sm btn-light me-1" data-action="' + a[0] + '"' +
                ' data-id="' + window.escapeHtml(m.Id) + '" aria-label="' + label + '" title="' + a[1] + '">' +
                '<i class="bi ' + a[2] + '" aria-hidden="true"></i></button>';
        }).join("");
    }

    function remove(id) {
        var movie = movies.find(function (m) { return m.Id === id; });
        if (!movie || movie.saving || !window.confirm("Delete " + movie.MovieName + "?")) { return; }
        movie.saving = true;
        $.ajax({url: "/delete_movie", type: "POST", data: {Id: id}})
            .done(function (result) {
                if (result !== "success") {
                    window.appToast("Couldn't delete the movie. Please try again.", "danger");
                    return;
                }
                window.appToast("Movie deleted.", "success");
                loadMovies();
            })
            .fail(function () { window.appToast("Couldn't delete the movie. Please try again.", "danger"); })
            .always(function () { movie.saving = false; });
    }

    function renderList() {
        var body = document.getElementById("movie-body");
        var term = document.getElementById("movie-search").value.trim().toLowerCase();
        var rows = movies.filter(function (m) {
            if (currentFilter === "watched" && !isWatched(m)) { return false; }
            if (currentFilter === "watchlist" && isWatched(m)) { return false; }
            if (!term) { return true; }
            return [m.MovieName, m.MovieType, m.Language].join(" ").toLowerCase().indexOf(term) !== -1;
        });

        var pageRows = view.apply(rows);

        if (movies.length === 0) {
            body.innerHTML = emptyRow("film", "No movies yet. Add one you've watched or want to watch.");
            return;
        }
        if (rows.length === 0) {
            body.innerHTML = term ? emptyRow("search", "No movies match.")
                : emptyRow(currentFilter === "watchlist" ? "bookmark-star" : "film",
                           currentFilter === "watchlist" ? "Your watchlist is empty." : "No watched movies yet.");
            return;
        }

        body.innerHTML = pageRows.map(function (m) {
            var watched = isWatched(m);
            var meta = [m.MovieType, m.Language].filter(Boolean).map(window.escapeHtml).join(" &middot; ");
            return "<tr>" +
                '<td><div class="fw-semibold">' + window.escapeHtml(m.MovieName) +
                (watched && m.WatchedIn === "theater"
                    ? '<i class="bi bi-ticket-perforated text-secondary ms-2" title="Watched in a theater" aria-hidden="true"></i>' +
                      '<span class="visually-hidden"> (watched in a theater)</span>'
                    : "") + "</div>" +
                (meta ? '<div class="small text-secondary">' + meta + "</div>" : "") + "</td>" +
                "<td>" + (watched
                    ? '<span class="status-pill status-done"><i class="bi bi-check2"></i>Watched</span>'
                    : '<span class="status-pill status-active"><i class="bi bi-bookmark-star"></i>Watchlist</span>') + "</td>" +
                '<td class="d-none d-sm-table-cell text-nowrap">' +
                (watched ? "" : '<span class="text-secondary small">Added </span>') +
                window.escapeHtml(window.formatDate(m.WatchDate)) + "</td>" +
                '<td class="text-nowrap">' + ratingCell(m) + "</td>" +
                '<td class="d-none d-lg-table-cell text-secondary small notes-cell" title="' + window.escapeHtml(m.Comments || "") + '">' +
                (m.Comments ? window.escapeHtml(m.Comments) : "&mdash;") + "</td>" +
                '<td class="text-nowrap text-end">' + actionCell(m) + "</td>" +
                "</tr>";
        }).join("");
    }

    function loadMovies() {
        $.ajax({url: "/viewallmovies", type: "GET", cache: false, dataType: "text"})
            .done(function (result) {
                try {
                    var data = JSON.parse(result);
                    if (!Array.isArray(data)) { throw new Error("not a list"); }
                    movies = data;
                } catch (e) {
                    document.getElementById("movie-body").innerHTML =
                        emptyRow("exclamation-circle", "Couldn't load your movies.", "text-danger");
                    return;
                }
                renderStats();
                renderList();
            })
            .fail(function () {
                document.getElementById("movie-body").innerHTML =
                    emptyRow("exclamation-circle", "Couldn't load your movies.", "text-danger");
            });
    }

    function initFilters() {
        document.querySelectorAll("#movie-filter [data-filter]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                document.querySelectorAll("#movie-filter .nav-link").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                currentFilter = btn.dataset.filter;
                view.reset();
                renderList();
            });
        });
        document.getElementById("movie-search").addEventListener("input", function () {
            view.reset();
            renderList();
        });
    }

    function initForm() {
        var modalEl = document.getElementById("movieModal");
        var modal = bootstrap.Modal.getOrCreateInstance(modalEl);
        var form = document.getElementById("movie-form");
        var saveBtn = document.getElementById("movie-save-btn");
        var watchedField = document.getElementById("movie-watched");
        var dateLabel = document.getElementById("movie-date-label");

        function syncStatus() {
            var toWatchlist = document.getElementById("status-watchlist").checked;
            // Disabled fields aren't submitted, so a watchlist entry sends no "watched" key.
            watchedField.disabled = toWatchlist;
            ["movie-rating-field", "movie-watched-in-field"].forEach(function (id) {
                document.getElementById(id).classList.toggle("d-none", toWatchlist);
            });
            // Disabled checkboxes aren't submitted either.
            form.querySelectorAll('input[name="Rating"], input[name="WatchedIn"]').forEach(function (box) {
                box.disabled = toWatchlist;
            });
            dateLabel.textContent = toWatchlist ? "Added on" : "Watched on";
        }

        var editingId = "";          // empty while adding
        var title = document.getElementById("movieModalLabel");
        var selects = [document.getElementById("movie-type"), document.getElementById("movie-language")];

        // A movie can hold a type or language that's since been removed from Settings, or none.
        function selectValue(select, value) {
            select.required = !!value;
            if (!value) { return; }
            if (!Array.prototype.some.call(select.options, function (o) { return o.value === value; })) {
                var option = new Option(value, value);
                option.dataset.temp = "true";
                select.add(option);
            }
            select.value = value;
        }

        function resetForm() {
            editingId = "";
            title.textContent = "Add movie";
            selects.forEach(function (select) {
                select.querySelectorAll("[data-temp]").forEach(function (o) { o.remove(); });
                select.required = true;
            });
            form.reset();
            form.classList.remove("was-validated");
            document.getElementById("movie-date").value = todayIso();
            syncStatus();
        }

        document.getElementById("add-movie-btn").addEventListener("click", function () {
            resetForm();
            modal.show();
        });
        function edit(movie) {
            resetForm();
            editingId = movie.Id;
            title.textContent = "Edit movie";
            document.getElementById("movie-name").value = movie.MovieName;
            document.getElementById(isWatched(movie) ? "status-watched" : "status-watchlist").checked = true;
            selectValue(selects[0], movie.MovieType);
            selectValue(selects[1], movie.Language);
            document.getElementById("movie-date").value = movie.WatchDate;
            document.getElementById("movie-comments").value = movie.Comments || "";
            form.querySelectorAll('input[name="Rating"]').forEach(function (box) { box.checked = box.value === movie.Rating; });
            form.querySelectorAll('input[name="WatchedIn"]').forEach(function (box) { box.checked = box.value === movie.WatchedIn; });
            syncStatus();
            modal.show();
        }

        modalEl.addEventListener("shown.bs.modal", function () { document.getElementById("movie-name").focus(); });
        form.querySelectorAll('input[name="status"]').forEach(function (r) { r.addEventListener("change", syncStatus); });

        // Checkboxes so the choice can be cleared; only one of each pair can be on.
        ["Rating", "WatchedIn"].forEach(function (field) {
            var boxes = form.querySelectorAll('input[name="' + field + '"]');
            boxes.forEach(function (box) {
                box.addEventListener("change", function () {
                    if (box.checked) { boxes.forEach(function (other) { other.checked = other === box; }); }
                });
            });
        });

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            var name = document.getElementById("movie-name");
            name.setCustomValidity(name.value.trim() ? "" : "required");
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            var toWatchlist = watchedField.disabled;
            var id = editingId;
            var data = $(form).serialize() + (id ? "&Id=" + encodeURIComponent(id) : "");
            window.setBusy(saveBtn, true);
            $.ajax({url: id ? "/update_movie" : "/save_movie", type: "POST", data: data})
                .done(function (result) {
                    if (result === "success") {
                        modal.hide();
                        window.appToast(id ? "Changes saved." : toWatchlist ? "Added to your watchlist." : "Movie saved.", "success");
                        // Show the tab the movie belongs to, then refresh.
                        var tab = document.querySelector('#movie-filter [data-filter="' + (toWatchlist ? "watchlist" : "watched") + '"]');
                        if (currentFilter !== "all" && tab) { tab.click(); }
                        if (!id) { view.reset(); }
                        loadMovies();
                    } else {
                        window.appToast("Couldn't save the movie. Please try again.", "danger");
                    }
                })
                .fail(function () { window.appToast("Couldn't save the movie. Please try again.", "danger"); })
                .always(function () { window.setBusy(saveBtn, false); });
        });
        return edit;
    }

    $(function () {
        if (!document.getElementById("movie-form")) { return; } // logged-out view
        view = window.createTableView({
            head: document.querySelector("#movie-table thead"),
            pager: document.getElementById("movie-pager"),
            sort: {key: "date", dir: "desc"},
            columns: {
                name: {value: function (m) { return m.MovieName; }},
                status: {value: function (m) { return isWatched(m) ? "Watched" : "Watchlist"; }},
                date: {value: function (m) { return m.WatchDate; }, firstDir: "desc"}
            },
            onChange: renderList
        });
        initFilters();
        var edit = initForm();
        document.addEventListener("movies:changed", loadMovies);
        document.getElementById("movie-body").addEventListener("click", function (e) {
            var button = e.target.closest("[data-rate]");
            if (button) { rate(button.dataset.id, button.dataset.rate); return; }
            button = e.target.closest("[data-action]");
            if (!button) { return; }
            if (button.dataset.action === "delete") { remove(button.dataset.id); return; }
            var movie = movies.find(function (m) { return m.Id === button.dataset.id; });
            if (movie) { edit(movie); }
        });
        loadMovies();
    });
})();
