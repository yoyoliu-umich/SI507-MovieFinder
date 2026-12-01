"""Domain objects and exact ranking keys."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Movie:
    """Immutable movie; totals use half-star units to avoid rounding ties.

    IDs are positive integers, genres are distinct nonempty strings, and
    1 <= total_half_stars / rating_count <= 10 for rated movies.
    An unrated movie has both totals zero and average_rating None.
    """
    movie_id: int
    title: str
    genres: tuple[str, ...]
    rating_count: int = 0
    total_half_stars: int = 0

    def __post_init__(self):
        if type(self.movie_id) is not int or self.movie_id <= 0:
            raise ValueError("movie_id must be a positive integer")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must be nonempty")
        if (not isinstance(self.genres, tuple)
                or any(not isinstance(g, str) or not g.strip() for g in self.genres)
                or len(set(self.genres)) != len(self.genres)):
            raise ValueError("genres must be a tuple of distinct nonempty strings")
        if (type(self.rating_count) is not int or self.rating_count < 0
                or type(self.total_half_stars) is not int
                or not self.rating_count <= self.total_half_stars <= 10 * self.rating_count):
            raise ValueError("rating count and half-star total are inconsistent")

    @property
    def average_rating(self):
        if self.rating_count == 0:
            return None
        return Fraction(self.total_half_stars, 2 * self.rating_count)

    def as_dict(self):
        return {
            "movie_id": self.movie_id, "title": self.title,
            "genres": " | ".join(self.genres) or "Unspecified",
            "average_rating": (float(self.average_rating)
                               if self.average_rating is not None else None),
            "rating_count": self.rating_count,
        }


def ranking_key(movie):
    """Larger is better: exact mean first, then smaller movie ID."""
    if movie.average_rating is None:
        raise ValueError("Unrated movies cannot be ranked")
    return movie.average_rating, -movie.movie_id
