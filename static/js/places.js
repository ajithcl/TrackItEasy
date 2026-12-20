// Places page (Views/Templates/Places.html, AppLayout). Requires jQuery, Bootstrap 5 and app.js.
// The map is Leaflet with OpenStreetMap tiles; search and country lookup use OpenStreetMap's
// Nominatim, which allows only occasional requests, so they run on a button press or map click.
(function () {
    "use strict";

    var NOMINATIM = "https://nominatim.openstreetmap.org/";
    var TYPE_LABELS = {visited: "Visited", lived: "Lived", studied: "Studied", worked: "Worked"};
    var places = [];
    var map, markers, chosenPin;

    function todayIso() {
        var d = new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    function byId(id) { return document.getElementById(id); }

    function isVisited(place) { return place.Visits.length > 0; }

    // A visit with no end date is one that's still going on. A visit with no start date has no known date.
    function lastDay(visit) { return visit.ToDate || todayIso(); }

    function visitMatches(visit, year, type) {
        return (!type || visit.Type === type) &&
            (!year || (visit.FromDate !== "" && visit.FromDate.slice(0, 4) <= year && lastDay(visit).slice(0, 4) >= year));
    }

    function filtered() {
        var status = byId("filter-status").value;
        var year = byId("filter-year").value;
        var type = byId("filter-type").value;
        return places.filter(function (p) {
            if (status && (status === "visited") !== isVisited(p)) { return false; }
            // A year or type is about visits, so it leaves out the wish list.
            return (!year && !type) || p.Visits.some(function (v) { return visitMatches(v, year, type); });
        });
    }

    function visitText(visit) {
        if (!visit.FromDate) { return TYPE_LABELS[visit.Type]; }
        var text = TYPE_LABELS[visit.Type] + ": " + window.formatDate(visit.FromDate);
        if (!visit.ToDate) { return text + " to now"; }
        return visit.ToDate === visit.FromDate ? text : text + " to " + window.formatDate(visit.ToDate);
    }

    function pin(className) {
        return window.L.divIcon({className: "place-pin " + className, iconSize: [18, 18]});
    }

    function renderMap(shown, fit) {
        if (!map) { return; }
        markers.clearLayers();
        shown.forEach(function (p) {
            var popup = "<strong>" + window.escapeHtml(p.Name) + "</strong>" +
                (p.Country ? "<br>" + window.escapeHtml(p.Country) : "") +
                p.Visits.map(function (v) { return "<br>" + window.escapeHtml(visitText(v)); }).join("") +
                (p.Notes ? '<br><em>' + window.escapeHtml(p.Notes) + "</em>" : "");
            var marker = window.L.marker([p.Latitude, p.Longitude], {
                icon: pin(isVisited(p) ? "place-pin-visited" : "place-pin-wishlist"), title: p.Name
            }).bindPopup(popup);
            marker.placeId = p._id;
            markers.addLayer(marker);
        });
        if (fit && shown.length) {
            map.fitBounds(markers.getBounds(), {padding: [30, 30], maxZoom: 9});
        }
    }

    function button(action, label, icon, extra) {
        return '<button type="button" class="btn btn-icon btn-sm ' + (action === "delete" ? "text-danger" : "") +
            '" data-action="' + action + '" ' + (extra || "") + ' aria-label="' + label + '" title="' + label + '">' +
            '<i class="bi ' + icon + '"></i></button>';
    }

    function renderList(shown) {
        var list = byId("place-list");
        byId("place-count").textContent = shown.length + (shown.length === 1 ? " place" : " places");
        if (!shown.length) {
            list.innerHTML = '<li class="list-group-item text-center text-secondary py-5">' +
                (places.length ? "Nothing matches these filters." : "No places yet. Search or click the map to add one.") + "</li>";
            return;
        }
        list.innerHTML = shown.map(function (p) {
            var visits = p.Visits.map(function (v) {
                return '<div class="small text-secondary">' + window.escapeHtml(visitText(v)) +
                    button("delete-visit", "Remove this visit", "bi-x", 'data-visit="' + window.escapeHtml(v.VisitId) + '"') + "</div>";
            }).join("");
            return '<li class="list-group-item" data-id="' + window.escapeHtml(p._id) + '">' +
                '<div class="d-flex justify-content-between gap-2"><div>' +
                '<span class="fw-semibold">' + window.escapeHtml(p.Name) + "</span>" +
                (p.Country ? ' <span class="text-secondary small">' + window.escapeHtml(p.Country) + "</span>" : "") +
                (isVisited(p) ? "" : ' <span class="category-pill">Wish list</span>') +
                visits +
                (p.Notes ? '<div class="small">' + window.escapeHtml(p.Notes) + "</div>" : "") +
                '</div><div class="text-nowrap">' +
                button("show", "Show on map", "bi-geo") +
                button("visit", "Add a visit", "bi-plus-lg") +
                button("edit", "Edit", "bi-pencil") +
                button("delete", "Delete place", "bi-trash") +
                "</div></div></li>";
        }).join("");
    }

    function refresh(fit) {
        var shown = filtered();
        renderMap(shown, fit);
        renderList(shown);
    }

    function renderTotals() {
        var visited = places.filter(isVisited);
        var countries = {};
        visited.forEach(function (p) {
            if (p.Country) { countries[p.Country.toLowerCase()] = true; }
        });
        byId("stat-visited").textContent = visited.length;
        byId("stat-countries").textContent = Object.keys(countries).length;
        byId("stat-wishlist").textContent = places.length - visited.length;
    }

    function renderYears() {
        var select = byId("filter-year");
        var chosen = select.value;
        var years = {};
        places.forEach(function (p) {
            p.Visits.forEach(function (v) {
                if (!v.FromDate) { return; }
                for (var y = Number(v.FromDate.slice(0, 4)); y <= Number(lastDay(v).slice(0, 4)); y++) { years[y] = true; }
            });
        });
        select.innerHTML = '<option value="">All years</option>' + Object.keys(years).sort().reverse().map(function (y) {
            return "<option>" + window.escapeHtml(y) + "</option>";
        }).join("");
        select.value = years[chosen] ? chosen : "";
    }

    function load(fit) {
        $.ajax({url: "/getplaces", type: "GET", cache: false, dataType: "json"})
            .done(function (data) {
                places = data;
                renderTotals();
                renderYears();
                refresh(fit);
            })
            .fail(function () { window.appToast("Couldn't load your places.", "danger"); });
    }

    function post(url, data, success, done) {
        return $.ajax({url: url, type: "POST", data: data})
            .done(function (result) {
                if (result !== "success") {
                    window.appToast("Couldn't save that. Please check the details.", "danger");
                    return;
                }
                window.appToast(success, "success");
                if (done) { done(); }
                load(false);
            })
            .fail(function () { window.appToast("Something went wrong. Please try again.", "danger"); });
    }

    function setSpot(lat, lng) {
        byId("place-lat").value = lat.toFixed(6);
        byId("place-lng").value = lng.toFixed(6);
        byId("place-spot").textContent = "Spot chosen: " + lat.toFixed(4) + ", " + lng.toFixed(4);
        byId("place-spot").className = "small mb-3 text-success";
        if (map) {
            if (chosenPin) { chosenPin.remove(); }
            chosenPin = window.L.marker([lat, lng], {title: "New spot", icon: pin("place-pin-visited"), opacity: 0.6}).addTo(map);
        }
    }

    function resetForm() {
        var form = byId("place-form");
        form.reset();
        form.classList.remove("was-validated");
        byId("place-id").value = byId("place-lat").value = byId("place-lng").value = "";
        byId("place-spot").textContent = "No spot chosen yet.";
        byId("place-spot").className = "small mb-3 text-secondary";
        byId("place-form-title").textContent = "Add place";
        byId("new-visit-fields").classList.remove("d-none");
        byId("place-visit").disabled = false;
        byId("place-cancel-btn").classList.add("d-none");
        byId("search-results").innerHTML = "";
        if (chosenPin) { chosenPin.remove(); chosenPin = null; }
    }

    function startEdit(place) {
        resetForm();
        byId("place-id").value = place._id;
        byId("place-name").value = place.Name;
        byId("place-country").value = place.Country;
        byId("place-notes").value = place.Notes;
        setSpot(place.Latitude, place.Longitude);
        byId("place-form-title").textContent = "Edit place";
        byId("new-visit-fields").classList.add("d-none");
        byId("place-visit").disabled = true;     // visits are added and removed from the list
        byId("place-cancel-btn").classList.remove("d-none");
        byId("place-form-card").scrollIntoView({behavior: "smooth", block: "start"});
    }

    // A click on the map picks the spot and looks up its name and country, which can be changed.
    function pickFromMap(event) {
        var spot = event.latlng.wrap();
        setSpot(spot.lat, spot.lng);
        $.ajax({url: NOMINATIM + "reverse", dataType: "json",
            data: {format: "jsonv2", lat: spot.lat, lon: spot.lng, zoom: 10, "accept-language": "en"}})
            .done(function (result) {
                if (byId("place-id").value) { return; }     // editing: keep the saved name
                byId("place-name").value = result.name || "";
                byId("place-country").value = (result.address && result.address.country) || "";
            });
    }

    function initSearch() {
        var results = byId("search-results");
        var searchButton = byId("search-btn");
        byId("search-form").addEventListener("submit", function (e) {
            e.preventDefault();
            var query = byId("place-search").value.trim();
            if (!query) { return; }
            window.setBusy(searchButton, true);
            $.ajax({url: NOMINATIM + "search", dataType: "json",
                data: {format: "jsonv2", q: query, limit: 5, addressdetails: 1, "accept-language": "en"}})
                .done(function (found) {
                    results.innerHTML = found.length ? "" : '<div class="list-group-item small text-secondary">Nothing found.</div>';
                    found.forEach(function (item) {
                        var option = document.createElement("button");
                        option.type = "button";
                        option.className = "list-group-item list-group-item-action small";
                        option.textContent = item.display_name;
                        option.addEventListener("click", function () {
                            setSpot(Number(item.lat), Number(item.lon));
                            if (!byId("place-id").value) {
                                byId("place-name").value = item.name || query;
                                byId("place-country").value = (item.address && item.address.country) || "";
                            }
                            if (map) { map.setView([Number(item.lat), Number(item.lon)], 10); }
                            results.innerHTML = "";
                        });
                        results.appendChild(option);
                    });
                })
                .fail(function () { window.appToast("Search isn't available right now. Click the map instead.", "warning"); })
                .always(function () { window.setBusy(searchButton, false); });
        });
    }

    function initForms() {
        var form = byId("place-form");
        var visitForm = byId("visit-form");
        document.querySelectorAll(".past-date").forEach(function (input) { input.max = todayIso(); });

        form.querySelectorAll('input[name="Status"]').forEach(function (radio) {
            radio.addEventListener("change", function () {
                var wish = byId("status-wishlist").checked;
                byId("place-visit").disabled = wish;
                byId("place-visit").classList.toggle("d-none", wish);
            });
        });
        form.addEventListener("reset", function () { byId("place-visit").classList.remove("d-none"); });
        byId("place-cancel-btn").addEventListener("click", resetForm);

        form.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!byId("place-lat").value) {
                window.appToast("Choose a spot first: search for it or click the map.", "warning");
                return;
            }
            if (byId("status-visited").checked && byId("place-to").value && !byId("place-from").value) {
                window.appToast('Enter a "From" date too, or clear "To".', "warning");
                return;
            }
            if (!form.checkValidity()) {
                form.classList.add("was-validated");
                return;
            }
            var saveButton = byId("place-save-btn");
            window.setBusy(saveButton, true);
            post("/save_place", $(form).serialize(), "Place saved.", resetForm)
                .always(function () { window.setBusy(saveButton, false); });
        });

        visitForm.addEventListener("submit", function (e) {
            e.preventDefault();
            if (!visitForm.checkValidity()) {
                visitForm.classList.add("was-validated");
                return;
            }
            post("/save_visit", $(visitForm).serialize(), "Visit saved.", function () {
                window.bootstrap.Modal.getInstance(byId("visitModal")).hide();
            });
        });
    }

    function initList() {
        byId("place-list").addEventListener("click", function (e) {
            var clicked = e.target.closest("[data-action]");
            if (!clicked) { return; }
            var id = clicked.closest("[data-id]").dataset.id;
            var place = places.find(function (p) { return p._id === id; });
            var action = clicked.dataset.action;
            if (action === "edit") {
                startEdit(place);
            } else if (action === "visit") {
                var form = byId("visit-form");
                form.reset();
                form.classList.remove("was-validated");
                byId("visit-place-id").value = id;
                byId("visitModalLabel").textContent = "Add a visit to " + place.Name;
                window.bootstrap.Modal.getOrCreateInstance(byId("visitModal")).show();
            } else if (action === "show" && map) {
                byId("place-map").scrollIntoView({behavior: "smooth", block: "center"});
                markers.getLayers().forEach(function (marker) {
                    if (marker.placeId === id) { markers.zoomToShowLayer(marker, function () { marker.openPopup(); }); }
                });
            } else if (action === "delete-visit" && window.confirm("Remove this visit?")) {
                post("/delete_visit", {PlaceId: id, VisitId: clicked.dataset.visit}, "Visit removed.");
            } else if (action === "delete" && window.confirm("Delete " + place.Name + " and its visits?")) {
                post("/delete_place", {Id: id}, "Place deleted.", resetForm);
            }
        });
    }

    function initMap() {
        if (!window.L || !window.L.markerClusterGroup) {
            byId("place-map").textContent = "Couldn't load the map. Check your connection and reload.";
            return;
        }
        map = window.L.map("place-map", {worldCopyJump: true}).setView([22, 79], 4);
        window.L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
            maxZoom: 19,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }).addTo(map);
        markers = window.L.markerClusterGroup({maxClusterRadius: 40});
        map.addLayer(markers);
        map.on("click", pickFromMap);
    }

    $(function () {
        if (!byId("place-form")) { return; } // logged-out view
        initMap();
        initSearch();
        initForms();
        initList();
        ["filter-status", "filter-year", "filter-type"].forEach(function (id) {
            byId(id).addEventListener("change", function () { refresh(true); });
        });
        load(true);
    });
})();
