"""Conservative ID-based join of MovieLens links and Wikidata quantities."""
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from pathlib import Path
import re
from types import MappingProxyType

UNIT_TO_MINUTES = {"Q7727": Fraction(1), "Q25235": Fraction(60), "Q11574": Fraction(1, 60)}


@dataclass(frozen=True)
class RuntimeInfo:
    """One unambiguous entity, with distinct positive duration variants."""
    movie_id: int
    imdb_id: str
    wikidata_id: str
    variants_minutes: tuple[Fraction, ...]

    def __post_init__(self):
        if type(self.movie_id) is not int or self.movie_id <= 0:
            raise ValueError("Invalid runtime movie ID")
        if not re.fullmatch(r"tt[0-9]{7,}", self.imdb_id):
            raise ValueError("Invalid IMDb ID")
        if not re.fullmatch(r"Q[1-9][0-9]*", self.wikidata_id):
            raise ValueError("Invalid Wikidata ID")
        if (not isinstance(self.variants_minutes, tuple) or not self.variants_minutes
                or any(not isinstance(v, Fraction) or not 0 < v <= 600 for v in self.variants_minutes)
                or tuple(sorted(set(self.variants_minutes))) != self.variants_minutes):
            raise ValueError("Durations must be distinct sorted positive Fractions <=600 minutes")

    @property
    def max_minutes(self):
        return self.variants_minutes[-1]

    @property
    def source_url(self):
        return "https://www.wikidata.org/wiki/" + self.wikidata_id


class RuntimeIndex:
    """Read-only enrichment records; unknown means no claim, never zero."""
    def __init__(self, records=(), report=None):
        by_id = {}
        for info in records:
            if not isinstance(info, RuntimeInfo) or info.movie_id in by_id:
                raise ValueError("Runtime records must have unique movie IDs")
            by_id[info.movie_id] = info
        self._by_id = MappingProxyType(by_id)
        self._report = MappingProxyType(dict(report or {}))

    def get(self, movie_id):
        return self._by_id.get(movie_id)

    @property
    def records(self):
        return tuple(self._by_id.values())

    def summary(self):
        return {**self._report, "usable_runtimes": len(self._by_id)}


def _entity_id(uri):
    match = re.fullmatch(r"https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)", uri)
    if not match:
        raise ValueError("Invalid entity URI")
    return match.group(1)


def load_runtimes(data_dir, known_movie_ids):
    """Join by external IDs, convert supported units, and keep all variants.

    Multiple entities for one IMDb ID or any invalid supplied duration cause
    that ID to be excluded. A time filter uses the longest retained variant.
    """
    folder = Path(data_dir)
    path = folder / "wikidata_runtime.json"
    if not path.exists():
        return RuntimeIndex(report={"snapshot_available": False})
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(snapshot, dict) or not isinstance(snapshot.get("batches"), list)
            or not isinstance(snapshot.get("requested_imdb_ids"), list)):
        raise ValueError("Invalid runtime snapshot schema")
    requested = set(snapshot["requested_imdb_ids"])
    links = defaultdict(list)
    seen = set()
    with (folder / "links.csv").open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not {"movieId", "imdbId"} <= set(reader.fieldnames or []):
            raise ValueError("Missing links columns")
        for row in reader:
            try:
                movie_id = int(row["movieId"])
                raw = row["imdbId"]
                if not raw or not re.fullmatch(r"[0-9]+", raw):
                    raise ValueError("Invalid external ID")
                imdb = "tt" + raw.zfill(7)
            except (TypeError, ValueError):
                raise ValueError("Invalid links row") from None
            if movie_id in seen:
                raise ValueError("Duplicate movie ID in links")
            seen.add(movie_id)
            if movie_id in known_movie_ids and imdb in requested:
                links[imdb].append(movie_id)
    entities = defaultdict(set)
    durations = defaultdict(set)
    invalid_ids = set()
    diagnostics = Counter()
    for batch in snapshot["batches"]:
        if not isinstance(batch, dict) or not isinstance(batch.get("bindings"), list):
            raise ValueError("Invalid query batch schema")
        for row in batch["bindings"]:
            try:
                imdb = row["imdb"]["value"]
                entity = _entity_id(row["film"]["value"])
            except (TypeError, KeyError, ValueError):
                diagnostics["malformed_bindings"] += 1
                continue
            if imdb not in links:
                diagnostics["unrequested_bindings"] += 1
                continue
            entities[imdb].add(entity)
            if "amount" not in row and "unit" not in row:
                continue
            try:
                unit = _entity_id(row["unit"]["value"])
                amount = Decimal(row["amount"]["value"])
                if unit not in UNIT_TO_MINUTES or not amount.is_finite():
                    raise ValueError("Unsupported unit or non-finite amount")
                minutes = Fraction(amount) * UNIT_TO_MINUTES[unit]
                if not 0 < minutes <= 600:
                    raise ValueError("Implausible film runtime")
            except (TypeError, KeyError, ValueError, InvalidOperation):
                diagnostics["invalid_duration_bindings"] += 1
                invalid_ids.add(imdb)
                continue
            durations[imdb].add(minutes)
    records = []
    for imdb, ids in links.items():
        if len(entities[imdb]) > 1:
            diagnostics["ambiguous_entity_ids"] += 1
        elif imdb in invalid_ids:
            diagnostics["excluded_invalid_duration_ids"] += 1
        elif len(entities[imdb]) == 1 and durations[imdb]:
            for movie_id in ids:
                records.append(RuntimeInfo(movie_id, imdb, next(iter(entities[imdb])), tuple(sorted(durations[imdb]))))
        else:
            diagnostics["missing_duration_ids"] += 1
    report = {"snapshot_available": True, "requested_ids": len(requested),
              "linked_movie_ids": sum(len(ids) for ids in links.values()),
              "multiple_variant_movies": sum(len(r.variants_minutes) > 1 for r in records),
              "diagnostics": dict(diagnostics)}
    return RuntimeIndex(records, report)
