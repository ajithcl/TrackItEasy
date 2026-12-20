"""Rates a user's already watched movies from their notes, using keyword rules on this computer.

    venv/bin/python scripts/rate_movies.py <UserId>                    # preview; saves nothing
    venv/bin/python scripts/rate_movies.py <UserId> --apply            # save the ratings
    venv/bin/python scripts/rate_movies.py <UserId> --apply --up 2,5   # keep previewed thumbs down 2 and 5 as up

A note with a negative word or phrase is a thumbs down; everything else, including no note,
is a thumbs up. Movies that already have a rating, and watchlist entries, are left alone.
Only English words are recognised.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Models import MoviesModel  # noqa: E402

_WORDS = (r"\b(boring|bad|worst|waste[ds]?|disappoint(?:ing|ed|ment)|hated|poor|terrible|awful|dull|"
          r"predictable|overrated)\b")
_PHRASES = r"\b(not (?:(?:very|so|that|too) )?(?:good|great)|(?:didn'?t|did not) like|not worth)\b"
# "not bad", "never boring", "not a waste": the negative word right after these doesn't count.
_NEGATION = re.compile(r"\b(not|never|isn'?t|wasn'?t)( (?:a|at all|too|so|that|very))?\s+$")


def rating_for(note):
    """'down' if the note reads as negative by the keyword rules, otherwise 'up'."""
    text = " ".join((note or "").lower().replace("\u2019", "'").split())
    if re.search(_PHRASES, text):
        return "down"
    for match in re.finditer(_WORDS, text):
        if not _NEGATION.search(text[:match.start()]):
            return "down"
    return "up"


def proposals(movies, userid):
    """[(movie, rating)] for the user's watched movies that have no rating yet, newest first."""
    return [(movie, rating_for(movie.get("Comments")))
            for movie in movies.get_movies(userid)
            if movie.get("Watched") is True and not movie.get("Rating")]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rate watched movies from their notes.")
    parser.add_argument("userid")
    parser.add_argument("--apply", action="store_true", help="save the ratings")
    parser.add_argument("--up", default="", help="numbers of previewed thumbs down to save as up, e.g. 2,5")
    args = parser.parse_args(argv)

    movies = MoviesModel.Movies()
    rows = proposals(movies, args.userid)
    if not rows:
        print("No unrated watched movies for %s." % args.userid)
        return 0

    downs = [movie for movie, rating in rows if rating == "down"]
    try:
        flipped = {int(number) for number in args.up.split(",") if number.strip()}
    except ValueError:
        parser.error("--up takes numbers separated by commas")
    if not flipped <= set(range(1, len(downs) + 1)):
        parser.error("--up: there are %d thumbs down, numbered from 1" % len(downs))

    print("Unrated watched movies: %d (thumbs up %d, thumbs down %d)"
          % (len(rows), len(rows) - len(downs), len(downs)))
    for number, movie in enumerate(downs, 1):
        print("%3d. %s%s\n     %s" % (number, movie["MovieName"], "  -> thumbs up" if number in flipped else "",
                                     movie.get("Comments", "")))

    if not args.apply:
        print("\nPreview only, nothing saved. Run again with --apply to save.")
        return 0

    keep_up = {downs[number - 1]["_id"] for number in flipped}
    saved = sum(movies.set_rating(args.userid, str(movie["_id"]),
                                  "up" if movie["_id"] in keep_up else rating)
                for movie, rating in rows)
    print("\nSaved %d ratings." % saved)
    return 0 if saved == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
