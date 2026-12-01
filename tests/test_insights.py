"""User-facing explanations must describe the same filters as the ranking."""
from fractions import Fraction
import pytest
from movie_finder import Movie, MovieCatalog
from movie_finder.runtimes import RuntimeInfo, RuntimeIndex


@pytest.fixture
def choices():
    movies = [Movie(1, "One perfect vote", ("Drama",), 1, 10),
              Movie(2, "Ninety minutes", ("Drama",), 20, 180),
              Movie(3, "Highly rated, too long", ("Drama",), 100, 950),
              Movie(4, "Short and established", ("Drama",), 100, 800),
              Movie(5, "Long with few ratings", ("Comedy",), 5, 30)]
    runtimes = RuntimeIndex([RuntimeInfo(i, f"tt{i:07d}", f"Q{i}", (Fraction(minutes),))
                            for i, minutes in [(2, 90), (3, 120), (4, 80), (5, 130)]])
    return MovieCatalog(movies, runtimes)


def test_explanation_has_same_time_filter_as_shortlist(choices):
    rows = choices.threshold_comparison(max_minutes=90)
    assert [row["leader_id"] for row in rows] == [2, 2, 4]
    assert [row["eligible_movies"] for row in rows] == [2, 2, 1]
    assert [row["leader_rating_count"] for row in rows] == [20, 20, 100]


def test_unrestricted_thresholds_show_genuine_winner_change(choices):
    rows = choices.threshold_comparison()
    assert [row["leader_id"] for row in rows] == [1, 3, 3]
    assert [row["eligible_movies"] for row in rows] == [5, 3, 2]


def test_no_results_are_explained_without_zero_star_winner(choices):
    for row in choices.threshold_comparison(max_minutes=1):
        assert row["eligible_movies"] == 0
        assert row["leader_id"] is None
        assert row["leader_average"] is None


def test_summary_distinguishes_missing_runtime_from_too_long(choices):
    assert choices.filter_summary(min_ratings=1, max_minutes=90) == {
        "before_time_filter": 5, "eligible": 2,
        "excluded_unknown_runtime": 1, "excluded_over_budget": 2}
    assert choices.filter_summary("Drama", 20, 90) == {
        "before_time_filter": 3, "eligible": 2,
        "excluded_unknown_runtime": 0, "excluded_over_budget": 1}


def test_unknown_runtime_remains_eligible_without_time_constraint(choices):
    assert choices.filter_summary(min_ratings=1) == {
        "before_time_filter": 5, "eligible": 5,
        "excluded_unknown_runtime": 0, "excluded_over_budget": 0}


@pytest.mark.parametrize("kwargs", [{"min_ratings": 0}, {"max_minutes": True}, {"genre": "unknown"}])
def test_explanation_validates_query_like_ranking(choices, kwargs):
    with pytest.raises(ValueError):
        choices.filter_summary(**kwargs)
