"""Tries TMDB on some of a user's watched movies: does each title match, and are there
recommendations for it? Reads the database and changes nothing.

    venv/bin/python scripts/tmdb_trial.py <UserId>              # 20 movies
    venv/bin/python scripts/tmdb_trial.py <UserId> --count 40

Uses the key saved on the Settings page. Only movie titles (and the IDs TMDB returns) are
sent. TMDB's terms don't allow its data to be used with AI, so don't paste the movie list
into an AI assistant.
"""
import argparse
import sys
from itertools import zip_longest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Models import MoviesModel, ServerConfigModel, Tmdb  # noqa: E402
from Models.RecommendationModel import best_match  # noqa: E402

def pick(movies, count):
    """Up to count watched movies, taken from each language in turn; thumbs up first, then the
    newest. Thumbs down are left out, as they won't be used for recommendations."""
    by_language, seen = {}, set()
    watched = [m for m in movies if m.get("Watched") is True and m.get("Rating") != "down"]
    watched.sort(key=lambda m: (m.get("Rating") == "up", m["WatchDate"]), reverse=True)
    for movie in watched:
        language = movie.get("Language") or "Unknown"
        title = (language, movie["MovieName"].strip().casefold())
        if title[1] and title not in seen:
            seen.add(title)
            by_language.setdefault(language, []).append(movie)
    turns = zip_longest(*by_language.values())
    return [movie for turn in turns for movie in turn if movie is not None][:count]


def describe(movie):
    year = (movie.get("release_date") or "")[:4] or "year unknown"
    return "%s (%s, %s)" % (movie.get("title"), year, movie.get("original_language"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Try TMDB on some watched movies.")
    parser.add_argument("userid")
    parser.add_argument("--count", type=int, default=20, help="how many movies to try (default 20)")
    args = parser.parse_args(argv)

    key = ServerConfigModel.ServerConfig().get(ServerConfigModel.TMDB_KEY)
    if not key:
        print("No TMDB key saved. Add it on the Settings page first.")
        return 1
    chosen = pick(MoviesModel.Movies().get_movies(args.userid), max(args.count, 1))
    if not chosen:
        print("No watched movies for %s." % args.userid)
        return 1

    skipped = 0
    totals = {}   # language: [tried, matched, sure, with recommendations]
    for movie in chosen:
        title, language = movie["MovieName"], movie.get("Language") or "Unknown"
        total = totals.setdefault(language, [0, 0, 0, 0])
        try:
            match, sure = best_match(Tmdb.search_movie(key, title), title, language)
            similar = Tmdb.recommendations(key, match["id"]) if match else []
        except Tmdb.KeyRefused as error:
            print("\nStopped at %r: %s" % (title, error))
            return 1
        except Tmdb.TmdbError as error:
            print("\n%s [%s]\n  skipped: %s" % (title, language, error))
            skipped += 1
            continue
        total[0] += 1
        print("\n%s [%s]" % (title, language))
        if not match:
            print("  no match")
            continue
        total[1] += 1
        total[2] += sure
        total[3] += bool(similar)
        print("  matched: %s%s" % (describe(match), "" if sure else "  <- check"))
        for result in similar[:5]:
            print("    - " + describe(result))
        if not similar:
            print("    no recommendations")

    print("\nSummary (safe to share: counts only)")
    print("%-12s %6s %8s %5s %17s" % ("Language", "Tried", "Matched", "Sure", "With suggestions"))
    for language, counts in sorted(totals.items()):
        print("%-12s %6d %8d %5d %17d" % ((language,) + tuple(counts)))
    if skipped:
        print("Skipped after %d attempts, not counted above: %d" % (Tmdb.ATTEMPTS, skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
