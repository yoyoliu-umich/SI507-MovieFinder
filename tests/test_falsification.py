"""A small, hand-checkable witness for the SPEC's falsification line."""
from fractions import Fraction

import pytest

from movie_finder import Movie, MovieCatalog
from movie_finder.runtimes import RuntimeIndex, RuntimeInfo


@pytest.mark.parametrize("method", ["heap", "sort"])
@pytest.mark.parametrize("reverse_input", [False, True])
def test_falsification_line(method, reverse_input):
    """Genre, count, longest runtime, exact mean and ID ties act together.

    For Drama, >=20 ratings, <=100 minutes, k=3, only IDs 90, 7,
    30 and 40 qualify. Their exact means are 4.75, 4.50025,
    4.5 and 4.5. Thus [90, 7, 30] is the unique correct answer.
    """
    movies = [
        Movie(30, "Exact tie, smaller ID", ("Drama",), 20, 180),
        Movie(40, "Exact tie, larger ID", ("Drama",), 20, 180),
        Movie(1, "Short edition fits, long edition does not", ("Drama",), 20, 200),
        Movie(2, "Wrong genre", ("Comedy",), 20, 200),
        Movie(3, "Below count threshold", ("Drama",), 19, 190),
        Movie(4, "Fractionally over budget", ("Drama",), 20, 200),
        Movie(5, "Unknown runtime", ("Drama",), 20, 200),
        Movie(6, "No ratings", ("Drama",)),
        Movie(7, "Higher exact mean, same displayed mean", ("Drama",), 2000, 18001),
        Movie(90, "Exactly on both boundaries", ("Drama",), 20, 190),
    ]
    durations = {30: (90,), 40: (90,), 1: (90, 120), 2: (90,),
                 3: (90,), 4: (Fraction(10001, 100),), 6: (90,),
                 7: (90,), 90: (100,)}
    runtimes = RuntimeIndex([
        RuntimeInfo(i, f"tt{i:07d}", f"Q{i}", tuple(Fraction(v) for v in values))
        for i, values in durations.items()
    ])
    catalog = MovieCatalog(reversed(movies) if reverse_input else movies, runtimes)
    actual = catalog.top_movies("Drama", min_ratings=20, k=3,
                                method=method, max_minutes=100)
    assert [movie.movie_id for movie in actual] == [90, 7, 30]
