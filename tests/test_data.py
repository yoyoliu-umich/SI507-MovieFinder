import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from fractions import Fraction
import pytest
from movie_finder import DataError, load_catalog


def write_data(tmp_path, movies, ratings):
    for name, header, rows in [
        ("movies.csv", ["movieId", "title", "genres"], movies),
        ("ratings.csv", ["userId", "movieId", "rating", "timestamp"], ratings),
    ]:
        with (tmp_path / name).open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(rows)
    return tmp_path


def test_join_by_id_not_row_position_and_exact_average(tmp_path):
    folder = write_data(tmp_path,
                        [[7, "First, a title", "Drama|Comedy|Drama"], [2, "Amélie", "(no genres listed)"], [9, "Unrated", ""]],
                        [[1, 2, 5, 0], [1, 7, 3.5, 1], [2, 7, 4, 2]])
    catalog, report = load_catalog(folder)
    assert catalog.get(7).average_rating == Fraction(15, 4)
    assert catalog.get(7).rating_count == 2
    assert catalog.get(7).genres == ("Drama", "Comedy")
    assert catalog.get(7).title == "First, a title"
    assert catalog.get(2).title == "Amélie"
    assert catalog.get(2).genres == ()
    assert catalog.get(9).average_rating is None
    assert report.ratings_loaded == 3


def test_duplicate_orphan_and_invalid_rows_counted(tmp_path):
    folder = write_data(tmp_path, [[1, "Good", "Drama"], [2, "  ", "Comedy"]], [
        [1, 1, 4, 10], [1, 1, 1, 20], [2, 999, 5, 0],
        [3, 1, "NaN", 0], [4, 1, 0, 0], [5, 1, 5.5, 0],
        [6, 1, 3.7, 0], [0, 1, 5, 0], [7, 1, 5, -1],
        [8, 1, "Infinity", 0], [9, 1, 5],
    ])
    catalog, report = load_catalog(folder)
    assert catalog.get(1).rating_count == 1
    assert catalog.get(1).average_rating == 4
    assert report.as_dict() == {"movie_rows": 2, "movies_loaded": 1,
                                "rating_rows": 11, "ratings_loaded": 1,
                                "rejected": {"invalid_movie": 1, "duplicate_rating": 1,
                                             "orphan_rating": 1, "invalid_rating": 8}}


def test_invalid_rating_does_not_block_later_valid_pair(tmp_path):
    folder = write_data(tmp_path, [[1, "Good", "Drama"]], [[1, 1, "bad", 0], [1, 1, 4.5, 1]])
    catalog, report = load_catalog(folder)
    assert catalog.get(1).average_rating == Fraction(9, 2)
    assert report.ratings_loaded == 1


def test_duplicate_movie_id_is_fatal(tmp_path):
    folder = write_data(tmp_path, [[1, "First", "Drama"], [1, "Second", "Comedy"]], [])
    with pytest.raises(DataError, match="Duplicate movieId"):
        load_catalog(folder)


def test_missing_schema_is_fatal(tmp_path):
    folder = write_data(tmp_path, [[1, "First", "Drama"]], [])
    (folder / "ratings.csv").write_text("movieId,stars\n1,5\n")
    with pytest.raises(DataError, match="columns"):
        load_catalog(folder)


def test_no_valid_movies_is_fatal(tmp_path):
    folder = write_data(tmp_path, [], [])
    with pytest.raises(DataError, match="No valid movies"):
        load_catalog(folder)


def test_real_snapshot_integrity_and_both_algorithms():
    # Snapshot-specific assertion; an intentionally refreshed dataset needs a new manifest.
    catalog, report = load_catalog(Path(__file__).resolve().parents[1] / "data")
    assert len(catalog) == 9742
    assert report.rating_rows == report.ratings_loaded == 100836
    assert not report.rejected
    assert catalog.summary()["unrated_movies"] == 18
    for genre in [None, *catalog.genres]:
        assert catalog.top_movies(genre) == catalog.top_movies(genre, method="sort")


def test_all_real_aggregates_match_independent_raw_csv_calculation():
    folder = Path(__file__).resolve().parents[1] / "data"
    catalog, _ = load_catalog(folder)
    scores = defaultdict(list)
    with (folder / "ratings.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            scores[int(row["movieId"])].append(float(row["rating"]))
    # Half-star values and these totals are exactly representable as floats.
    for movie in catalog.movies:
        raw = scores[movie.movie_id]
        assert movie.rating_count == len(raw)
        assert movie.total_half_stars == int(sum(raw) * 2)


def test_source_files_match_recorded_checksums():
    folder = Path(__file__).resolve().parents[1] / "data"
    manifest = json.loads((folder / "manifest.json").read_text())
    for name, expected in manifest["files"].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == expected
