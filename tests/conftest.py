import pytest
from movie_finder import Movie, MovieCatalog


@pytest.fixture
def catalog():
    # Mean order: 4 (5.0, one vote), 1 & 2 (4.5), 3 (4.0), 5 (unrated).
    return MovieCatalog([
        Movie(3, "Third (2003)", ("Drama",), 20, 160),
        Movie(2, "Second (2002)", ("Drama", "Comedy"), 20, 180),
        Movie(1, "First, the (2001)", ("Comedy",), 20, 180),
        Movie(4, "Amélie (2001)", ("Comedy",), 1, 10),
        Movie(5, "No ratings (2005)", (), 0, 0),
    ])
