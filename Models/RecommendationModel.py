"""Movie recommendations from TMDB, using simple rules (TMDB's terms don't allow AI).

The user's two most watched genres each give up to three of their latest watched movies as
"seeds"; TMDB's recommendations for those are ranked and cached for a day. Anything watched,
on the watchlist or hidden is left out when the list is read.
"""
import datetime
from collections import Counter

from pymongo import MongoClient

from Models import MoviesModel, ServerConfigModel, SettingsModel, Tmdb

GENRES_USED, SEEDS_PER_GENRE, SEARCHES_PER_GENRE = 2, 3, 8
RECENT_DAYS, RECENT_MINIMUM = 365, 5
SHOWN, KEPT = 5, 40
CACHE_HOURS, RETRY_HOURS = 24, 1
GIVE_UP_AFTER = 2   # movies failing in a row: TMDB is down or blocked
ACTIONS = ("watchlist", "seen", "dismiss")

LANGUAGE_CODES = {"english": "en", "hindi": "hi", "tamil": "ta", "telugu": "te", "malayalam": "ml",
                  "kannada": "kn", "bengali": "bn", "marathi": "mr", "korean": "ko", "japanese": "ja",
                  "french": "fr", "spanish": "es"}
GENRE_IDS = {"action": 28, "adventure": 12, "animation": 16, "comedy": 35, "crime": 80, "documentary": 99,
             "drama": 18, "family": 10751, "fantasy": 14, "history": 36, "horror": 27, "music": 10402,
             "musical": 10402, "mystery": 9648, "romance": 10749, "sciencefiction": 878, "scifi": 878,
             "thriller": 53, "war": 10752, "western": 37}


def genre_id(name):
    return GENRE_IDS.get("".join(c for c in (name or "").lower() if c.isalpha()))


def same_title(title):
    return " ".join(str(title or "").split()).casefold()


def best_match(results, title, language):
    """(result, sure). Prefers the same title, then the same language; 'sure' means both
    agree and no other result does."""
    code = LANGUAGE_CODES.get((language or "").casefold())
    wanted = title.strip().casefold()

    def score(result):
        names = {str(result.get(name, "")).casefold() for name in ("title", "original_title")}
        return (wanted in names, result.get("original_language") == code)

    if not results:
        return None, False
    best = max(results, key=score)   # ties keep TMDB's order
    return best, score(best) == (True, True) and sum(score(r) == (True, True) for r in results) == 1


def seed_candidates(watched, now):
    """[(genre, movies)] for the most watched genres of the last year (all time if there are
    fewer than five), each genre's movies newest first and without thumbs down."""
    watched = sorted(watched, key=lambda m: m["WatchDate"], reverse=True)
    recent = [m for m in watched if m["WatchDate"] >= now - datetime.timedelta(days=RECENT_DAYS)]
    pool = recent if len(recent) >= RECENT_MINIMUM else watched
    genres = Counter(m["MovieType"] for m in pool if m.get("MovieType"))
    return [(genre, [m for m in watched if m.get("MovieType") == genre and m.get("Rating") != "down"]
             [:SEARCHES_PER_GENRE])
            for genre, _ in genres.most_common(GENRES_USED)]


def find_recommendations(key, watched, seeds_by_genre):
    """(ranked movies, failed requests)."""
    languages = Counter(LANGUAGE_CODES.get((m.get("Language") or "").casefold()) for m in watched)
    found, failures, in_a_row = {}, 0, 0
    for genre, candidates in seeds_by_genre:
        used = 0
        for movie in candidates:
            if used == SEEDS_PER_GENRE or in_a_row == GIVE_UP_AFTER:
                break
            try:
                match, sure = best_match(Tmdb.search_movie(key, movie["MovieName"]), movie["MovieName"],
                                         movie.get("Language"))
                if not sure:
                    in_a_row = 0
                    continue
                similar = Tmdb.recommendations(key, match["id"])
            except Tmdb.KeyRefused:
                raise
            except Tmdb.TmdbError:
                failures += 1
                in_a_row += 1
                continue
            in_a_row = 0
            used += 1
            for position, result in enumerate(similar):
                if not result.get("id") or not result.get("title"):
                    continue
                entry = found.setdefault(result["id"], {
                    "TmdbId": result["id"], "Title": result["title"],
                    "OriginalTitle": result.get("original_title"),
                    "Year": (result.get("release_date") or "")[:4],
                    "Language": result.get("original_language"), "Poster": result.get("poster_path"),
                    "GenreIds": result.get("genre_ids") or [], "Because": [], "Genres": [], "Position": position})
                if movie["MovieName"] not in entry["Because"]:
                    entry["Because"].append(movie["MovieName"])
                if genre not in entry["Genres"]:
                    entry["Genres"].append(genre)
                entry["Position"] = min(entry["Position"], position)

    def rank(entry):
        in_genre = any(genre_id(genre) in entry["GenreIds"] for genre in entry["Genres"])
        return (-len(entry["Because"]), not in_genre, -languages.get(entry["Language"], 0), entry["Position"])

    return sorted(found.values(), key=rank), failures


class Recommendations:
    def __init__(self):
        self.client = MongoClient()
        database = self.client.PersonalWebDb
        self.cache = database.MovieRecommendations   # derived, so not in backups
        self.hidden = database.MovieHidden

    # ---- the user's switch (off unless turned on) ----
    def is_on(self, userid):
        return any(True for _ in SettingsModel.Settings().get_settings(userid, "Movies", "Recommendations"))

    def set_on(self, userid, on):
        settings = SettingsModel.Settings()
        if on:
            settings.add_setting(userid, "Movies", "Recommendations", "on")
        else:
            settings.delete_setting(userid, "Movies", "Recommendations", "on")
            self.cache.delete_many({"UserId": userid})

    # ---- the list ----
    def get(self, userid, now=None):
        """{"status": off | nokey | nothing | refused | unreachable | ok, "movies": [...]}"""
        if not self.is_on(userid):
            return {"status": "off", "movies": []}
        key = ServerConfigModel.ServerConfig().get(ServerConfigModel.TMDB_KEY)
        if not key:
            return {"status": "nokey", "movies": []}
        now = now or datetime.datetime.now()
        movies = list(MoviesModel.Movies().get_movies(userid))
        watched = [m for m in movies if m.get("Watched") is True]
        seeds = seed_candidates(watched, now)
        signature = [[genre, [m["MovieName"] for m in candidates]] for genre, candidates in seeds]

        cached = self.cache.find_one({"UserId": userid})
        if not cached or cached["Signature"] != signature or cached["Expires"] <= now:
            try:
                ranked, failures = find_recommendations(key, watched, seeds)
            except Tmdb.KeyRefused:
                return {"status": "refused", "movies": []}
            movies_found = ranked[:KEPT]
            if failures and not ranked:
                # Keep showing the saved list, and don't try TMDB again for a while.
                movies_found = (cached or {}).get("Movies")
                if not movies_found:
                    return {"status": "unreachable", "movies": []}
            cached = {"Signature": signature, "Movies": movies_found,
                      "Expires": now + datetime.timedelta(hours=RETRY_HOURS if failures else CACHE_HOURS)}
            self.cache.update_one({"UserId": userid}, {"$set": cached}, upsert=True)

        picks = self._unseen(userid, cached["Movies"], movies)[:SHOWN]
        return {"status": "ok" if picks else "nothing", "movies": [
            {name: pick[name] for name in ("TmdbId", "Title", "Year", "Language", "Poster", "Because")}
            for pick in picks]}

    def _unseen(self, userid, candidates, movies):
        titles = {same_title(m["MovieName"]) for m in movies}
        ids = {m.get("TmdbId") for m in movies} | {h["TmdbId"] for h in self.hidden.find({"UserId": userid})}
        return [c for c in candidates
                if c["TmdbId"] not in ids
                and same_title(c["Title"]) not in titles and same_title(c["OriginalTitle"]) not in titles]

    # ---- the buttons ----
    def act(self, userid, tmdb_id, action, today=None):
        """'watchlist' adds the movie to the watchlist; 'seen' and 'dismiss' just hide it (no
        watch date is made up). Only movies from the user's own list can be acted on."""
        cached = self.cache.find_one({"UserId": userid})
        pick = next((m for m in (cached or {}).get("Movies", []) if str(m["TmdbId"]) == str(tmdb_id)), None)
        if pick is None or action not in ACTIONS or not self.is_on(userid):
            return False
        if action != "watchlist":
            self.hidden.update_one({"UserId": userid, "TmdbId": pick["TmdbId"]},
                                   {"$set": {"MovieName": pick["Title"], "Reason": action}}, upsert=True)
            return True
        movies = MoviesModel.Movies()
        if not self._unseen(userid, [pick], list(movies.get_movies(userid))):
            return False
        today = today or datetime.date.today()
        return movies.insert_one_movie({
            "UserId": userid, "MovieName": pick["Title"], "MovieType": self._type_for(userid, pick),
            "Language": self._language_for(userid, pick), "Comments": "", "Watched": False,
            "WatchDate": datetime.datetime.combine(today, datetime.time()), "TmdbId": pick["TmdbId"]}) == "success"

    def _values(self, userid, attribute):
        return [d["Content"] for d in SettingsModel.Settings().get_settings(userid, "Movies", attribute)]

    def _type_for(self, userid, pick):
        """The user's own type name matching one of the movie's genres, or blank."""
        names = self._values(userid, "Type")
        preferred = [g for g in pick["Genres"] if g in names] + names
        return next((name for name in preferred if genre_id(name) in pick["GenreIds"]), "")

    def _language_for(self, userid, pick):
        names = self._values(userid, "Language")
        return next((n for n in names if LANGUAGE_CODES.get(n.casefold()) == pick["Language"]),
                    "Others" if "Others" in names else "")
