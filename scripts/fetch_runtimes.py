"""Fetch Wikidata durations for the MovieLens collection with >=20 ratings.

Uses exact IMDb IDs from links.csv, not fuzzy titles. Stored raw responses
make the join inspectable. No network calls occur when the app runs.
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from movie_finder import load_catalog

ENDPOINT = "https://query.wikidata.org/sparql"


def query_for(ids):
    values = " ".join(json.dumps(i) for i in ids)
    return """SELECT ?imdb ?film ?amount ?unit WHERE {
      VALUES ?imdb { """ + values + """ }
      ?film wdt:P345 ?imdb .
      OPTIONAL {
        ?film p:P2047 ?statement .
        ?statement a wikibase:BestRank; psv:P2047 ?duration .
        ?duration wikibase:quantityAmount ?amount; wikibase:quantityUnit ?unit .
      }
    }"""


def main():
    catalog, _ = load_catalog(ROOT / "data")
    selected = {m.movie_id for m in catalog.movies if m.rating_count >= 20}
    links = {}
    with (ROOT / "data/links.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if int(row["movieId"]) in selected:
                links[int(row["movieId"])] = "tt" + row["imdbId"].zfill(7)
    ids = sorted(set(links.values()))
    batches = []
    for offset in range(0, len(ids), 100):
        query = query_for(ids[offset:offset + 100])
        url = ENDPOINT + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
        for attempt in range(3):
            try:
                request = urllib.request.Request(url, headers={
                    "User-Agent": "SI507-MovieFinder/1.0 academic data integration",
                    "Accept": "application/sparql-results+json"})
                with urllib.request.urlopen(request, timeout=45) as response:
                    result = json.load(response)
                bindings = result["results"]["bindings"]
                break
            except (OSError, ValueError, KeyError):
                if attempt == 2:
                    raise
                time.sleep(2)
        batches.append({"query": query, "fetched_utc": datetime.now(timezone.utc).isoformat(),
                        "bindings": bindings})
        print(f"Wikidata batch {len(batches)}/{(len(ids) + 99) // 100}: {len(bindings)} bindings", flush=True)
    snapshot = {"endpoint": ENDPOINT, "license": "CC0", "selection_min_ratings": 20,
                "requested_movie_ids": sorted(selected), "requested_imdb_ids": ids, "batches": batches}
    path = ROOT / "data/wikidata_runtime.json"
    temporary = path.with_suffix(".json.partial")
    temporary.write_text(json.dumps(snapshot, indent=2) + "\n")
    temporary.replace(path)
    provenance = {"source": "Wikidata Query Service", "license": "CC0",
                  "documentation": "https://www.wikidata.org/wiki/Property:P2047",
                  "join": "MovieLens movieId -> links.csv imdbId -> Wikidata P345 -> P2047 quantity",
                  "files": {name: hashlib.sha256((ROOT / 'data' / name).read_bytes()).hexdigest()
                            for name in ['links.csv', 'wikidata_runtime.json']}}
    (ROOT / "data/runtime_manifest.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print("Saved complete raw runtime snapshot and provenance.", flush=True)


if __name__ == "__main__":
    main()
