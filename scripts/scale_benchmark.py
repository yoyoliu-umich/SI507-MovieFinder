"""Stress the shared ranking engine on genuine IMDb title ratings.

The source is local/non-commercial benchmark input, not bundled or a movie
catalog expansion. Workers use only the standard library. On Unix, a real
128 MiB total address-space cap tests failure under a stated resource budget.
"""
import argparse
import csv
from datetime import datetime, timezone
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from movie_finder.ranking import select_top_k

URL = "https://datasets.imdbws.com/title.ratings.tsv.gz"


def entries(path, limit, stats):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t")
        if reader.fieldnames != ["tconst", "averageRating", "numVotes"]:
            raise ValueError("Unexpected IMDb rating schema")
        for row in reader:
            stats["read_rows"] += 1
            token = row["tconst"]
            if not token.startswith("tt") or not token[2:].isascii() or not token[2:].isdigit():
                raise ValueError("Invalid title ID")
            movie_id = int(token[2:])
            score = Fraction(row["averageRating"])
            votes = int(row["numVotes"])
            if movie_id <= 0 or not 0 <= score <= 10 or votes < 1:
                raise ValueError("Invalid source rating")
            stats["accepted"] += 1
            yield score, -movie_id, movie_id
            if limit and stats["accepted"] >= limit:
                return


def worker(args):
    import resource
    if args.cap:
        resource.setrlimit(resource.RLIMIT_AS, (args.cap * 1024**2, args.cap * 1024**2))
    stats = {"read_rows": 0, "accepted": 0}
    start = time.perf_counter()
    try:
        result = select_top_k(entries(args.source, args.limit, stats), args.k, args.method)
        status = "ok"
    except MemoryError:
        result = None
        status = "memory_error"
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        rss /= 1024
    print(json.dumps({"method": args.method, "limit": args.limit or "all", "k": args.k,
                      "address_space_cap_mib": args.cap or None, "status": status,
                      "elapsed_s": round(time.perf_counter() - start, 4),
                      "peak_process_rss_mib": round(rss / 1024, 3), **stats, "top_ids": result}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "private_data/title.ratings.tsv.gz")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--method", choices=["heap", "sort"], default="heap")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--cap", type=int, default=0)
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return
    if platform.system() not in ("Linux", "Darwin"):
        parser.error("This optional resource-cap experiment requires Unix resource.setrlimit; the app works on Windows.")
    if args.download:
        args.source.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL, timeout=60) as response:
            temporary = args.source.with_suffix(".part")
            with temporary.open("wb") as output:
                while block := response.read(1024 * 1024):
                    output.write(block)
        temporary.replace(args.source)
    if not args.source.exists():
        parser.error("Source missing; use --download to get the non-commercial personal-use input.")
    # Validate unique IDs on disk before timing. This does not inflate worker
    # memory or assume uniqueness just because both algorithms agree.
    stats = {"read_rows": 0, "accepted": 0}
    with tempfile.TemporaryDirectory() as folder:
        with sqlite3.connect(str(Path(folder) / "ids.sqlite")) as connection:
            connection.execute("CREATE TABLE ids (id INTEGER PRIMARY KEY)")
            batch = []
            for _, _, token in entries(args.source, 0, stats):
                batch.append((token,))
                if len(batch) == 10000:
                    connection.executemany("INSERT INTO ids VALUES (?)", batch)
                    batch.clear()
            connection.executemany("INSERT INTO ids VALUES (?)", batch)
    print(f"Validated {stats['accepted']:,} genuine unique title ratings.", flush=True)
    rows = []
    def measure(method, limit, cap=0):
        command = [sys.executable, str(Path(__file__).resolve()), "--worker", "--source", str(args.source.resolve()),
                   "--method", method, "--limit", str(limit), "--cap", str(cap), "--k", str(args.k)]
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        row = json.loads(result.stdout)
        rows.append(row)
        print(method, limit or "all", "cap", cap or "none", row["status"], row["elapsed_s"], "s", flush=True)
        return row
    for size in (10000, 100000, 0):
        heap = measure("heap", size)
        sort = measure("sort", size)
        assert heap["status"] == sort["status"] == "ok"
        assert heap["top_ids"] == sort["top_ids"]
    expected = rows[-1]["top_ids"]
    capped_heap = measure("heap", 0, 128)
    capped_sort = measure("sort", 0, 128)
    assert capped_heap["status"] == "ok" and capped_heap["top_ids"] == expected
    payload = args.source.read_bytes()
    report = {"source_url": URL, "source_documentation": "https://developer.imdb.com/non-commercial-datasets/",
              "observed_utc": datetime.now(timezone.utc).isoformat(), "source_sha256": hashlib.sha256(payload).hexdigest(),
              "source_gzip_bytes": len(payload), "validated_unique_rows": stats["accepted"],
              "python": sys.version, "platform": platform.platform(), "measurements": rows}
    (ROOT / "reports/scale_benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = ["# Real-data scale and resource-budget experiment", "",
             f"Input: {stats['accepted']:,} unique real IMDb title-rating records; source SHA-256 `{report['source_sha256']}`.",
             "IMDb includes film, television, and other titles. This is a stress corpus for the same `select_top_k` function used by the app, not an expanded MovieLens movie catalog.",
             "Raw input is not redistributed. Use `python scripts/scale_benchmark.py --download` for personal non-commercial reproduction; review the source terms.",
             "", "## Method", "",
             "Validate all IDs for uniqueness with a disk-backed SQLite primary key outside measurements. Each measured run is a fresh Python subprocess, streaming gzip/TSV parsing into the shared ranking engine. Keys are exact source score, then smaller numeric title ID. k=5 unless explicitly changed.",
             "One run per cell (not a stable latency estimate). Wall time includes gzip parsing and key construction; RSS is whole-process peak memory, not Python-only allocation. It must not be directly compared with tracemalloc in BENCHMARK.md.",
             "A separate run sets RLIMIT_AS to 128 MiB total virtual address space. This is an explicit experimental deployment budget, not a course requirement or a claim that sorting cannot run on a larger machine. Time to MemoryError is not a successful query latency.",
             "", "| Method | Input limit | Address-space cap MiB | Result | Seconds | Peak RSS MiB | Entries read |",
             "|---|---:|---:|---|---:|---:|---:|"]
    for row in rows:
        lines.append(f"| {row['method']} | {row['limit']} | {row['address_space_cap_mib'] or 'none'} | {row['status']} | {row['elapsed_s']:.3f} | {row['peak_process_rss_mib']:.3f} | {row['accepted']} |")
    lines += ["", "## Result", "",
              "All uncapped heap/sort result ID lists were identical. The capped heap matched the full uncapped oracle.",
              ("The full sort raised MemoryError under the stated cap; the streaming heap completed. This is an observed resource-budget failure, not a fabricated row-count expansion."
               if capped_sort['status'] == 'memory_error' else
               "The full sort also completed under the cap in this environment. No memory-failure claim is supported here."),
              "The experiment isolates why retaining only k entries matters. It does not validate personalized recommendation quality, IMDb/MovieLens score comparability, or million-record application UI performance.", ""]
    (ROOT / "reports/SCALE.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
