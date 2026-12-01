# Real-data scale and resource-budget experiment

Input: 1,738,319 unique real IMDb title-rating records; source SHA-256 `4f3fb0b25a1f0546eaf98e013e0ff2fd88e09e4125a8970d599aa878dabe2a1b`.
IMDb includes film, television, and other titles. This is a stress corpus for the same `select_top_k` function used by the app, not an expanded MovieLens movie catalog.
Raw input is not redistributed. Use `python scripts/scale_benchmark.py --download` for personal non-commercial reproduction; review the source terms.

## Method

Validate all IDs for uniqueness with a disk-backed SQLite primary key outside measurements. Each measured run is a fresh Python subprocess, streaming gzip/TSV parsing into the shared ranking engine. Keys are exact source score, then smaller numeric title ID. k=5 unless explicitly changed.
One run per cell (not a stable latency estimate). Wall time includes gzip parsing and key construction; RSS is whole-process peak memory, not Python-only allocation. It must not be directly compared with tracemalloc in BENCHMARK.md.
A separate run sets RLIMIT_AS to 128 MiB total virtual address space. This is an explicit experimental deployment budget, not a course requirement or a claim that sorting cannot run on a larger machine. Time to MemoryError is not a successful query latency.

| Method | Input limit | Address-space cap MiB | Result | Seconds | Peak RSS MiB | Entries read |
|---|---:|---:|---|---:|---:|---:|
| heap | 10000 | none | ok | 0.081 | 19.625 | 10000 |
| sort | 10000 | none | ok | 0.123 | 19.625 | 10000 |
| heap | 100000 | none | ok | 0.698 | 19.625 | 100000 |
| sort | 100000 | none | ok | 1.056 | 34.047 | 100000 |
| heap | all | none | ok | 11.372 | 19.625 | 1738319 |
| sort | all | none | ok | 32.444 | 329.938 | 1738319 |
| heap | all | 128 | ok | 12.246 | 19.625 | 1738319 |
| sort | all | 128 | memory_error | 3.861 | 101.250 | 484452 |

## Result

All uncapped heap/sort result ID lists were identical. The capped heap matched the full uncapped oracle.
The full sort raised MemoryError under the stated cap; the streaming heap completed. This is an observed resource-budget failure, not a fabricated row-count expansion.
The experiment isolates why retaining only k entries matters. It does not validate personalized recommendation quality, IMDb/MovieLens score comparability, or million-record application UI performance.
