// "Recommended for you" on the Movies page. Requires jQuery and app.js.
(function () {
    "use strict";

    var card, body;

    function message(text) {
        body.innerHTML = '<p class="small text-secondary mb-0">' + text + "</p>";
    }

    function posterHtml(movie) {
        if (!movie.Poster || movie.Poster.charAt(0) !== "/") {
            return '<div class="rec-poster rec-poster-empty"><i class="bi bi-film" aria-hidden="true"></i></div>';
        }
        return '<img class="rec-poster" alt="" loading="lazy" referrerpolicy="no-referrer" src="https://image.tmdb.org/t/p/w185' +
            window.escapeHtml(movie.Poster) + '">';
    }

    function movieHtml(movie) {
        var title = window.escapeHtml(movie.Title);
        var meta = [movie.Year, (movie.Language || "").toUpperCase()].filter(Boolean).map(window.escapeHtml).join(" &middot; ");
        var buttons = [["watchlist", "bookmark-plus", "Add to watchlist"], ["seen", "check2", "Seen it"],
                       ["dismiss", "x-lg", "Not interested"]].map(function (b) {
            return '<button type="button" class="btn btn-sm btn-light" data-action="' + b[0] + '" data-id="' +
                window.escapeHtml(movie.TmdbId) + '" title="' + b[2] + '" aria-label="' + b[2] + ": " + title +
                '"><i class="bi bi-' + b[1] + '" aria-hidden="true"></i></button>';
        }).join(" ");
        return '<div class="rec-item">' + posterHtml(movie) +
            '<div class="fw-semibold small mt-2">' + title + "</div>" +
            '<div class="small text-secondary">' + meta + "</div>" +
            '<div class="small text-secondary mb-2">Because you watched ' +
            movie.Because.map(window.escapeHtml).join(", ") + "</div>" +
            '<div class="mt-auto text-nowrap">' + buttons + "</div></div>";
    }

    function render(result) {
        if (result.status === "off" && result.hasKey) {
            message('Turn on recommendations in <a href="/settings#tmdb">Settings</a> to see movies you might like.');
        } else if (result.status === "ok") {
            body.innerHTML = '<div class="rec-row">' + result.movies.map(movieHtml).join("") + "</div>";
        } else if (result.status === "nothing") {
            message("Nothing to suggest yet. Add a few more watched movies and check back.");
        } else if (result.status === "refused") {
            message('TMDB refused the server\'s key. Check it in <a href="/settings#tmdb">Settings</a>.');
        } else if (result.status === "unreachable") {
            message("Couldn't reach TMDB. Try again later.");
        } else {
            card.classList.add("d-none");
            return;
        }
        card.classList.remove("d-none");
    }

    function load() {
        $.ajax({url: "/get_recommendations", type: "POST", dataType: "json"})
            .done(render)
            .fail(function () { card.classList.add("d-none"); });
    }

    function act(button) {
        var action = button.dataset.action;
        button.disabled = true;
        $.ajax({url: "/recommendation_action", type: "POST", data: {TmdbId: button.dataset.id, Action: action}})
            .done(function (result) {
                if (result !== "success") {
                    button.disabled = false;
                    window.appToast("Couldn't do that. Please try again.", "danger");
                    return;
                }
                if (action === "watchlist") {
                    window.appToast("Added to your watchlist.", "success");
                    document.dispatchEvent(new CustomEvent("movies:changed"));
                }
                load();
            })
            .fail(function () {
                button.disabled = false;
                window.appToast("Couldn't do that. Please try again.", "danger");
            });
    }

    $(function () {
        card = document.getElementById("recommendations");
        if (!card) { return; }
        body = document.getElementById("recommendations-body");
        card.classList.toggle("d-none", card.dataset.on !== "yes");
        body.addEventListener("click", function (e) {
            var button = e.target.closest("[data-action]");
            if (button) { act(button); }
        });
        load();
    });
})();
