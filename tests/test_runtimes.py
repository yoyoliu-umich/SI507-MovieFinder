import csv
from dataclasses import FrozenInstanceError
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
from movie_finder import Movie, MovieCatalog, load_catalog
from movie_finder.runtimes import RuntimeInfo, RuntimeIndex, load_runtimes


def binding(imdb="tt0000001", entity="Q1", amount="90", unit="Q7727"):
    result = {"imdb": {"value": imdb}, "film": {"value": "http://www.wikidata.org/entity/" + entity}}
    if amount is not None:
        result.update({"amount": {"value": amount}, "unit": {"value": "http://www.wikidata.org/entity/" + unit}})
    return result


def write_snapshot(folder, rows, requested=None):
    requested = requested or ["tt0000001", "tt0000002", "tt0000003"]
    snapshot = {"requested_imdb_ids": requested, "batches": [{"bindings": rows}]}
    (folder / "wikidata_runtime.json").write_text(json.dumps(snapshot))
    with (folder / "links.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["movieId", "imdbId", "tmdbId"])
        writer.writerows([[1, "0000001", ""], [2, "0000002", ""], [3, "0000003", ""]])
    return load_runtimes(folder, {1, 2, 3})


def test_exact_id_join_and_unit_conversion(tmp_path):
    index = write_snapshot(tmp_path, [binding("tt0000002", "Q2", "7200", "Q11574"),
                                      binding(amount="2", unit="Q25235"), binding(amount="120")])
    assert index.get(1).max_minutes == 120
    assert index.get(1).variants_minutes == (Fraction(120),)
    assert index.get(2).max_minutes == 120
    assert index.get(3) is None
    assert index.get(2).source_url == "https://www.wikidata.org/wiki/Q2"


def test_longest_variant_and_unknown_excluded_before_top_k(tmp_path):
    index = write_snapshot(tmp_path, [binding(amount="90"), binding(amount="120"),
                                      binding("tt0000002", "Q2", "100")])
    catalog = MovieCatalog([Movie(1, "Many editions", (), 20, 190),
                            Movie(2, "Fits", (), 20, 180),
                            Movie(3, "Unknown highest", (), 20, 200)], index)
    assert [m.movie_id for m in catalog.top_movies(k=1)] == [3]
    assert [m.movie_id for m in catalog.top_movies(k=1, max_minutes=100)] == [2]
    assert [m.movie_id for m in catalog.top_movies(max_minutes=120)] == [1, 2]
    assert catalog.top_movies(max_minutes=99) == []
    assert catalog.describe(catalog.get(3))["runtime_minutes"] is None
    with pytest.raises(FrozenInstanceError):
        index.get(1).imdb_id = "changed"


def test_ambiguous_entities_are_not_guessed(tmp_path):
    index = write_snapshot(tmp_path, [binding(entity="Q1"), binding(entity="Q2")])
    assert index.get(1) is None
    assert index.summary()["diagnostics"]["ambiguous_entity_ids"] == 1


@pytest.mark.parametrize("amount, unit", [
    ("NaN", "Q7727"), ("-90", "Q7727"), ("0", "Q7727"),
    ("900", "Q7727"), ("2", "Q999"), ("bad", "Q7727"),
])
def test_invalid_duration_does_not_leave_partial_claim(tmp_path, amount, unit):
    index = write_snapshot(tmp_path, [binding(), binding(amount=amount, unit=unit)])
    assert index.get(1) is None
    assert index.summary()["diagnostics"]["excluded_invalid_duration_ids"] == 1


def test_missing_unrequested_and_malformed_bindings(tmp_path):
    index = write_snapshot(tmp_path, [binding(amount=None), {}, binding(imdb="tt9999999")])
    assert index.get(1) is None
    assert index.summary()["diagnostics"]["malformed_bindings"] == 1
    assert index.summary()["diagnostics"]["unrequested_bindings"] == 1


def test_duplicate_links_are_fatal(tmp_path):
    write_snapshot(tmp_path, [])
    with (tmp_path / "links.csv").open("a") as file:
        file.write("1,0000002,\n")
    with pytest.raises(ValueError, match="Duplicate"):
        load_runtimes(tmp_path, {1, 2, 3})


@pytest.mark.parametrize("value", [0, -1, True, 90.5, "120"])
def test_time_budget_validation(value):
    with pytest.raises(ValueError):
        MovieCatalog([]).top_movies(max_minutes=value)


# Law: after requiring an inclusive time budget, heap and sort still equal
# an independently filtered mean-order oracle; unknown durations never fit.
@settings(max_examples=100, derandomize=True, deadline=None,
          suppress_health_check=[HealthCheck.too_slow])
@given(budget=st.integers(1, 200), durations=st.lists(st.one_of(st.none(), st.integers(1, 200)), max_size=15))
def test_runtime_filter_and_ranking_property(budget, durations):
    movies = [Movie(i, str(i), (), 20, 160 + i) for i in range(1, len(durations) + 1)]
    records = [RuntimeInfo(i, f"tt{i:07d}", f"Q{i}", (Fraction(d),))
               for i, d in enumerate(durations, 1) if d is not None]
    catalog = MovieCatalog(movies, RuntimeIndex(records))
    expected = [movie.movie_id for movie, duration in zip(movies, durations)
                if duration is not None and duration <= budget]
    expected.reverse()  # Distinct increasing scores; independent of engine keys.
    for method in ["heap", "sort"]:
        assert [m.movie_id for m in catalog.top_movies(k=5, method=method, max_minutes=budget)] == expected[:5]


def test_real_runtime_snapshot_and_provenance():
    folder = Path(__file__).resolve().parents[1] / "data"
    catalog, _ = load_catalog(folder)
    assert catalog.runtime(1).max_minutes == 80
    assert catalog.runtime(318).max_minutes == 142
    assert catalog.runtime_summary()["usable_runtimes"] == 1295
    manifest = json.loads((folder / "runtime_manifest.json").read_text())
    for name, digest in manifest["files"].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
    for genre in [None, *catalog.genres]:
        assert catalog.top_movies(genre, max_minutes=100) == catalog.top_movies(genre, method="sort", max_minutes=100)
