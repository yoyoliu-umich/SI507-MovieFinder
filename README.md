# Movie Finder and Ranking Tool

SI 507 capstone · Weichen Liu · Section 005

Find movies by title, rank a genre by average community rating, fit a film into your available time, and compare a shortlist. Scores are shown with rating counts and sourced running times. The app integrates MovieLens and an independent Wikidata snapshot and works offline after installation.

Before submitting, use [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) to distinguish verified technical evidence from pending student review, video, and Canvas delivery.

## Run the app

Use Python 3.11 or newer (tested on Python 3.12). Open a terminal in this folder:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/fetch_data.py
python -m streamlit run app.py
```

On Windows, activate with `.venv\Scripts\activate` instead. Streamlit prints a local URL; open it in a browser. The GitHub version uses a one-time verified MovieLens download; it also restores the exact archived Wikidata response from `data/wikidata_runtime.zlib.b64`. No API key or account is needed. After setup, the app runs offline. If you use the earlier full project ZIP, its data files are already present.

Rerunning setup reuses local MovieLens files when their checksums match, without contacting the source. If you already have the original ZIP, use `python scripts/fetch_data.py --archive /path/to/ml-latest-small.zip`. Both routes verify the same archive/member checksums. All supplied source bytes, including the duration archive, validate before data files are written. A validation error preserves existing files; a filesystem write failure is not transactional.

The three tabs support:

1. **Search & details:** case-insensitive title search and individual movie details.
2. **Top movies:** genre, minimum rating count, top-k selection, optional time budget, and CSV export.
3. **Compare:** two to five movies with average ratings, rating counts, and running times.

Turn on **Fit my available time** and enter, for example, 90 minutes. Unknown running times are excluded while the filter is active. If Wikidata lists multiple durations, every retained variant must fit; the longest is used. The snapshot covers movies with at least 20 MovieLens ratings, not every title in the catalog.

The ranking page now explains the same query it displays. When a time limit is active, three counts separate movies that fit, movies whose longest listed edition is too long, and movies whose running time is unknown. A threshold comparison holds genre/time fixed and shows how minimum rating counts of 1, 20, and 100 change the eligible pool and its first-ranked movie. Empty pools have no winner, rather than a made-up zero-star result.

## Command-line alternative

The CLI uses only Python's standard library:

```sh
python -m movie_finder search "Toy Story"
python -m movie_finder rank --genre Drama --min-ratings 20 --k 5
python -m movie_finder rank --genre Drama --min-ratings 20 --k 5 --method sort
python -m movie_finder rank --min-ratings 20 --k 5 --max-minutes 90
python -m movie_finder detail 1
python -m movie_finder compare 1 260
python -m movie_finder summary
```

Each command returns JSON. Put `--data /path/to/data` before the subcommand to use other compatible CSV files. Unknown IDs and invalid parameters produce an error and nonzero exit status.

## Verify the project

```sh
python -m pytest -q
python scripts/check_mutations.py
python scripts/benchmark.py
```

For the video's falsification demonstration, read the line in SPEC.md, show the small hand-calculated example, then run:

```sh
python -m pytest -v tests/test_falsification.py
```

The expected top three are `[90, 7, 30]` for Drama, at least 20 ratings, and at most 100 minutes. The example combines unknown durations, multiple editions, exact boundaries, close means, and ID ties. It runs both methods in both input orders. The mutation runner checks this same demonstration test alongside each targeted regression.

`.github/workflows/verify.yml` installs dependencies, restores data, runs pytest, and runs mutation checks on Python 3.11 and 3.12 from a clean GitHub checkout. Its presence is not evidence that a hosted workflow has already passed; inspect Actions after publishing changes.

Optional large-scale experiment on Unix:

```sh
python scripts/scale_benchmark.py --download
```

This downloads IMDb title-rating data for a local personal/non-commercial experiment. It is not required to run the app or tests. The raw file stays in ignored `private_data/` and is not included in the project package. The corpus contains TV and other titles as well as films; it tests the shared ranking engine, not a million-movie interface.

The tests include hand-checked rankings, an independent exact-arithmetic oracle, Hypothesis properties, CSV edge cases, CLI commands, real-data integration, and Streamlit interaction checks. Mutation checks run in temporary copies and leave the source unchanged.

`reports/VALIDATION.md` records the completed checks. `reports/BENCHMARK.md` includes measured timings, memory allocation, and the effect of the rating-count threshold. `reports/SCALE.md` records the shared engine on 1,738,319 genuine unique title ratings and an actual 128 MiB resource-cap experiment. Regeneration will change timings; the daily IMDb source may also change its size and results.

## The main design decision

The normal ranking path uses a bounded min-heap to retain only k eligible movies. The comparison path sorts every eligible movie. Both return exactly the same ordered results: exact mean descending, then movie ID ascending. A genre index narrows the candidate pool. See [SPEC.md](SPEC.md) for the contracts and complexity bounds.

Neither approach improves recommendation accuracy. The heap improves the space budget of top-k selection and can improve time when k is small. Full sorting remains useful when a complete ranking is needed.

## Project map

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `movie_finder/models.py` | Immutable Movie and exact score key |
| `movie_finder/catalog.py` | Search, genre index, two ranking algorithms, comparison |
| `movie_finder/ranking.py` | Shared streaming top-k engine used by the app and scale experiment |
| `movie_finder/runtimes.py` | ID-based cross-source join, unit conversion, duration variants |
| `movie_finder/data.py` | CSV validation, join, rating aggregation, rejection report |
| `movie_finder/__main__.py` | JSON command-line interface |
| `tests/` | Contract, property, ingestion, CLI, and interface tests |
| `DEMO_GUIDE.md` | Suggested four-minute video outline and concrete demo inputs |
| `scripts/` | Benchmark, mutation checks, snapshot restoration |
| `SPEC.md` | System contract and falsification condition |
| `AI_LOG.md` | Actual assistance and verification record |
| `GUIDE_ZH.md` | Chinese explanation and defense preparation prompts |
| `data/` | MovieLens tables and links, Wikidata raw query responses, credits and checksum manifests |
| `reports/` | Measured results and validation evidence |

## Data and limitations

MovieLens contributes 9,742 movies, 100,836 ratings, and ID links. Eighteen movies have no accepted ratings. Ratings span 1996–2018. Wikidata independently contributes running-time quantities joined through IMDb IDs, with 1,295 usable runtimes out of 1,297 requested movies. One ambiguous entity match and one missing duration are left unknown. There are 101 films with multiple retained duration variants.

The Wikidata selection is deliberately limited to movies meeting the default 20-rating threshold. Do not interpret missing enrichment as proof that a film has no known runtime elsewhere. Duration metadata was retrieved later than the historical ratings; it is not a synchronized 2018 snapshot. A runtime is a sourced catalog value, not a promise about the version on a streaming service.

Scores describe this sample. The tool does not predict personal taste, provide current availability, estimate rating confidence, or cover recent releases. A minimum count is an eligibility filter, not a statistical correction.

Source: [GroupLens MovieLens latest-small](https://grouplens.org/datasets/movielens/latest/).
Snapshot archive and member checksums are recorded in `data/manifest.json`. `python scripts/fetch_data.py` can restore the original MovieLens files and rejects a changed upstream archive before overwriting files. The additional links/runtime files have their own `data/runtime_manifest.json`.

Wikidata source: https://www.wikidata.org/wiki/Property:P2047 (duration), linked through P345 (IMDb ID). Structured data is CC0; see `data/WIKIDATA_CREDITS.md`. `python scripts/fetch_runtimes.py` intentionally refreshes the runtime snapshot and records the exact queries, retrieval times, and checksums. Refreshed data can change coverage; review and update snapshot-specific tests instead of silently treating it as the old snapshot.

The original terms are retained in `data/README.txt`; they allow research use and redistribution under the same conditions and require permission for commercial or revenue-bearing use. No endorsement is implied.

Citation: F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. *ACM Transactions on Interactive Intelligent Systems* 5(4), Article 19. https://doi.org/10.1145/2827872

## Optional real-browser smoke check

Ordinary tests do not require Playwright. To repeat the additional UI check, install Playwright separately and install a compatible Chromium browser (for example, `pip install playwright` followed by `python -m playwright install chromium`). Then run:

```bash
python scripts/browser_check.py
```

Use `--browser-path /absolute/path/to/chromium` for an existing executable and `--screenshots /path/to/output` to retain screenshots. The check starts and stops its own local Streamlit server, exercises time filtering/search/comparison/CSV export, and writes `reports/browser_check.json`. The recorded run used Chrome headless shell; this optional tooling is separate from the application's runtime requirements.
