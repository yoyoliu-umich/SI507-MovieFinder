"""Read and validate the two joined MovieLens CSV tables."""
import csv
import re
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from .catalog import MovieCatalog
from .models import Movie
from .runtimes import load_runtimes


class DataError(ValueError):
    """The data cannot be interpreted without an ambiguous join or schema."""


@dataclass
class LoadReport:
    """Counts every CSV data row once as accepted or rejected."""
    movie_rows: int = 0
    movies_loaded: int = 0
    rating_rows: int = 0
    ratings_loaded: int = 0
    rejected: Counter = field(default_factory=Counter)

    def as_dict(self):
        return {"movie_rows": self.movie_rows, "movies_loaded": self.movies_loaded,
                "rating_rows": self.rating_rows, "ratings_loaded": self.ratings_loaded,
                "rejected": dict(self.rejected)}


def _integer(text, allow_zero=False):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]+", text.strip()):
        raise ValueError("Expected an integer field")
    value = int(text)
    if value < (0 if allow_zero else 1):
        raise ValueError("Integer out of range")
    return value


def _rows(path, required):
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if (reader.fieldnames is None or not set(required) <= set(reader.fieldnames)
                or len(reader.fieldnames) != len(set(reader.fieldnames))):
            raise DataError(f"Missing or duplicate columns in {Path(path).name}")
        for row in reader:
            yield row


def load_catalog(data_dir):
    """Join by movieId; keep first valid rating per (userId, movieId).

    Bad rows are counted and skipped; duplicate movie IDs are fatal.
    Ratings must be finite half-star values in [0.5, 5]. Movies with no
    accepted ratings remain searchable but cannot appear in rankings.
    """
    data_dir = Path(data_dir)
    report = LoadReport()
    metadata = {}
    for row in _rows(data_dir / "movies.csv", ["movieId", "title", "genres"]):
        report.movie_rows += 1
        try:
            if None in row or any(row[f] is None for f in ["movieId", "title", "genres"]):
                raise ValueError("Malformed row")
            movie_id = _integer(row["movieId"])
            title = row["title"].strip()
            if not title:
                raise ValueError("Empty title")
            genres = tuple(dict.fromkeys(g.strip() for g in row["genres"].split("|")
                                        if g.strip() and g.strip() != "(no genres listed)"))
        except (ValueError, TypeError):
            report.rejected["invalid_movie"] += 1
            continue
        if movie_id in metadata:
            raise DataError(f"Duplicate movieId: {movie_id}")
        metadata[movie_id] = (title, genres)
    if not metadata:
        raise DataError("No valid movies found")
    report.movies_loaded = len(metadata)
    counts, totals = Counter(), Counter()
    seen = set()
    for row in _rows(data_dir / "ratings.csv", ["userId", "movieId", "rating", "timestamp"]):
        report.rating_rows += 1
        try:
            if None in row or any(row[f] is None for f in ["userId", "movieId", "rating", "timestamp"]):
                raise ValueError("Malformed row")
            user_id = _integer(row["userId"])
            movie_id = _integer(row["movieId"])
            _integer(row["timestamp"], allow_zero=True)
            rating = Decimal(row["rating"])
            if (not rating.is_finite() or not Decimal("0.5") <= rating <= 5
                    or rating * 2 != (rating * 2).to_integral_value()):
                raise ValueError("Invalid half-star rating")
        except (ValueError, TypeError, InvalidOperation):
            report.rejected["invalid_rating"] += 1
            continue
        if movie_id not in metadata:
            report.rejected["orphan_rating"] += 1
            continue
        pair = (user_id, movie_id)
        if pair in seen:
            report.rejected["duplicate_rating"] += 1
            continue
        seen.add(pair)
        counts[movie_id] += 1
        totals[movie_id] += int(rating * 2)
        report.ratings_loaded += 1
    movies = [Movie(i, title, genres, counts[i], totals[i])
              for i, (title, genres) in metadata.items()]
    runtimes = load_runtimes(data_dir, set(metadata))
    return MovieCatalog(movies, runtimes), report
