from fractions import Fraction
from dataclasses import FrozenInstanceError
import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
from movie_finder import Movie, MovieCatalog


def ids(movies):
    return [m.movie_id for m in movies]


@pytest.mark.parametrize("method", ["heap", "sort"])
def test_rank_is_mean_not_sum_and_ties_use_smaller_id(catalog, method):
    assert ids(catalog.top_movies(min_ratings=1, k=10, method=method)) == [4, 1, 2, 3]


def test_minimum_is_inclusive_and_applied_before_top_k(catalog):
    assert ids(catalog.top_movies(min_ratings=20, k=2)) == [1, 2]
    assert ids(catalog.top_movies("drama", min_ratings=20, k=10)) == [2, 3]
    assert catalog.top_movies(min_ratings=21) == []


def test_heap_replaces_early_low_scores():
    data = MovieCatalog([Movie(i, str(i), (), 1, i) for i in range(1, 11)])
    assert ids(data.top_movies(min_ratings=1, k=3)) == [10, 9, 8]


def test_large_k_empty_catalog_and_zero(catalog):
    assert len(catalog.top_movies(k=100, min_ratings=1)) == 4
    assert catalog.top_movies(k=0) == []
    assert MovieCatalog([]).top_movies() == []


def test_search_and_detail(catalog):
    assert ids(catalog.search(" FIRST, ")) == [1]
    assert ids(catalog.search("AMÉLIE")) == [4]
    assert ids(catalog.search("200")) == [1, 2, 3, 4, 5]
    assert catalog.search("  ") == []
    assert catalog.search("missing") == []
    assert catalog.get(5).average_rating is None
    assert catalog.get(1).average_rating == Fraction(9, 2)
    with pytest.raises(KeyError):
        catalog.get(999)
    with pytest.raises(TypeError):
        catalog.search(None)


def test_comparison_preserves_selection_order(catalog):
    assert ids(catalog.compare([4, 1, 5])) == [4, 1, 5]
    for bad in [[1], [1, 1], [1, 2, 3, 4, 5, 6]]:
        with pytest.raises(ValueError):
            catalog.compare(bad)
    with pytest.raises(KeyError):
        catalog.compare([1, 100])


@pytest.mark.parametrize("kwargs", [
    {"k": -1}, {"k": True}, {"k": 2.5}, {"min_ratings": 0},
    {"min_ratings": True}, {"min_ratings": "20"}, {"method": "quick"},
    {"genre": "unknown"}, {"genre": "unknown", "k": 0},
])
def test_bad_parameters_rejected(catalog, kwargs):
    with pytest.raises(ValueError):
        catalog.top_movies(**kwargs)


def test_no_mutable_state_leaks(catalog):
    before = catalog.movies
    results = catalog.top_movies()
    results.clear()
    assert catalog.movies == before
    with pytest.raises(FrozenInstanceError):
        catalog.get(1).title = "changed"
    with pytest.raises(ValueError):
        MovieCatalog([catalog.get(1), catalog.get(1)])
    with pytest.raises(ValueError):
        catalog.get(True)


def test_summary(catalog):
    assert catalog.summary() == {"movies": 5, "rated_movies": 4,
                                 "unrated_movies": 1, "ratings": 61, "genres": 2}


# Law: for unique IDs and valid ratings, both algorithms equal an independent
# Fraction-based full-order oracle, under arbitrary thresholds and k values.
@settings(max_examples=100, derandomize=True, deadline=None,
          suppress_health_check=[HealthCheck.too_slow])
@given(rows=st.lists(st.tuples(st.integers(1, 30), st.integers(0, 270)), max_size=30),
       k=st.integers(0, 80), threshold=st.integers(1, 35))
def test_rank_algorithms_match_independent_oracle(rows, k, threshold):
    movies = [Movie(i, str(i), ("Drama",), count, count + offset % (9 * count + 1))
              for i, (count, offset) in enumerate(rows, start=1)]
    catalog = MovieCatalog(movies)
    expected = sorted([m for m in movies if m.rating_count >= threshold],
                      key=lambda m: (-Fraction(m.total_half_stars, 2 * m.rating_count), m.movie_id))[:k]
    assert catalog.top_movies(min_ratings=threshold, k=k, method="heap") == expected
    assert catalog.top_movies(min_ratings=threshold, k=k, method="sort") == expected


def test_rank_uses_exact_mean_not_display_rounding():
    catalog = MovieCatalog([Movie(1, "Lower", (), 2000, 18000),
                            Movie(2, "Higher", (), 2000, 18001)])
    assert ids(catalog.top_movies()) == [2, 1]


# Law: shuffling the same valid movies never changes the ranking.
@settings(max_examples=100, derandomize=True, deadline=None,
          suppress_health_check=[HealthCheck.too_slow])
@given(order=st.permutations([1, 2, 3, 4, 5, 6]))
def test_ranking_independent_of_input_order(order):
    movies = {i: Movie(i, str(i), (), 2, 16) for i in order}
    catalog = MovieCatalog([movies[i] for i in order])
    assert ids(catalog.top_movies(min_ratings=1, k=3)) == [1, 2, 3]


@pytest.mark.parametrize("kwargs", [
    {"movie_id": True}, {"movie_id": 0}, {"title": " "},
    {"genres": ["Drama"]}, {"genres": ("Drama", "Drama")},
    {"rating_count": True}, {"rating_count": -1},
    {"rating_count": 0, "total_half_stars": 1},
    {"rating_count": 1, "total_half_stars": 11},
])
def test_movie_invariants(kwargs):
    defaults = dict(movie_id=1, title="Title", genres=())
    defaults.update(kwargs)
    with pytest.raises(ValueError):
        Movie(**defaults)
