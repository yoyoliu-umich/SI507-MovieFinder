from fractions import Fraction
import pytest
from movie_finder.ranking import select_top_k


@pytest.mark.parametrize("method", ["heap", "sort"])
def test_engine_accepts_one_pass_stream_and_exact_ties(method):
    def stream():
        yield Fraction(4), -10, 10
        yield Fraction(9, 2), -3, 3
        yield Fraction(9, 2), -2, 2
        yield Fraction(5), -99, 99
    assert select_top_k(stream(), 3, method) == [99, 2, 3]


def test_zero_does_not_consume_stream():
    def never():
        raise AssertionError("Stream must not be consumed")
        yield
    assert select_top_k(never(), 0) == []
