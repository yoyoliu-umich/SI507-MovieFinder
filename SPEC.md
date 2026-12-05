# Movie Finder: system contract

## Purpose, inputs, outputs

This system searches a local collection of movie titles, ranks eligible movies that can optionally fit a time budget, and compares selected records. Inputs are MovieLens-format `movies.csv`, `ratings.csv`, and `links.csv`, a bundled independent Wikidata duration snapshot, plus user queries, genre, minimum count, k, and optional available minutes. Outputs are deterministic ordered Movie records, source-linked durations, structured load diagnostics, and display tables. A streaming top-k engine is shared by the app and scale experiment; a full-sort baseline is independently callable.

## Data contract

Source: GroupLens MovieLens latest-small, https://grouplens.org/datasets/movielens/latest/. The actual archive URL, download timestamp, and SHA-256 values are in `data/manifest.json`. The bundled source README and its terms are unchanged. The snapshot has 9,742 metadata rows and 100,836 rating rows, covering historical ratings through September 2018.

MovieLens's related tables form one dataset. Independent Wikidata quantities add the second application data source; they materially affect optional time-budget eligibility and movie details/comparison. IMDb title ratings are used only as an additional scale-experiment corpus and are not joined into app scores.

| Table | Required fields | Validation and transformation |
|---|---|---|
| `movies.csv` | `movieId,title,genres` | Positive integer ID; nonempty trimmed title; split pipe-delimited genres, trim, remove empty segments and `(no genres listed)`, deduplicate in source order |
| `ratings.csv` | `userId,movieId,rating,timestamp` | Positive integer user/movie IDs; nonnegative integer timestamp; finite Decimal rating in [0.5,5] in half-star increments |

Both files use UTF-8 (an optional BOM is accepted) and standard CSV quoting. Required column names are case-sensitive. Additional named columns are ignored. Missing/duplicate headers are fatal `DataError`s. Rows with missing required values or extra unheaded fields are rejected and counted. A missing file raises `OSError`; unreadable encodings propagate decoding errors.

For integer CSV fields, trimmed ASCII decimal digits are accepted, including leading zeroes. Blank and signed fields are rejected. Decimal ratings accept equivalent numeric strings; values such as NaN, Infinity, 0, 5.5, or 3.7 are invalid. Titles are retained as provided after trimming; years and alternate titles are not parsed or corrected. There is no stemming or accent removal. An unspecified genre becomes an empty tuple.

The loader validates metadata, then joins ratings by movie ID, never row position. Duplicate valid metadata IDs raise `DataError` rather than choosing an ambiguous title. No valid metadata records is fatal. Invalid metadata/ratings are skipped and counted. Valid ratings referencing missing metadata are counted as `orphan_rating`. The first valid, non-orphan row per `(userId,movieId)` is retained; later rows for that pair are counted as `duplicate_rating`, even if newer. This is a deliberate policy, not a claim that latest ratings are always preferable. Invalid rows do not occupy the deduplication set.

Rejection precedence for a rating row is invalid field/shape, then orphan ID, then duplicate pair. Every data row is counted once as accepted or rejected on successful loads. Metadata IDs with invalid metadata are absent from the join. Empty ratings files with headers are valid.

Accepted ratings are accumulated as integer half-star units. For n accepted ratings and unit total u, the exact mean is `Fraction(u, 2*n)`. This prevents display rounding from changing ties. Timestamp is validated but not used in the ranking. Individual user ratings are not retained in the final catalog. Unrated movies remain searchable with count 0 and mean `None`.

### Independent duration data contract

MovieLens `links.csv` supplies `movieId` and numeric `imdbId`; prefix the latter with `tt` and pad to at least seven digits. Join these exact external IDs to Wikidata P345. The `wikidata_runtime.json` snapshot retains each complete SPARQL query, retrieval time, and raw returned binding. P2047 best-ranked statements supply entity URI, quantity amount, and unit URI. No title similarity or guessed crosswalk is used.

The acquisition scope is the 1,297 movies with >=20 accepted MovieLens ratings in this snapshot. There are 1,295 usable matches, 101 with multiple duration variants. Missing enrichment for the rest of the catalog is expected, not zero runtime. One ambiguous entity ID and one missing duration remain unknown. `runtime_manifest.json` records checksums for links and raw bindings; `WIKIDATA_CREDITS.md` records the CC0 source. Per-movie entity links are displayed in details.

Parse finite Decimal quantities as exact Fractions; convert minutes Q7727 by 1, hours Q25235 by 60, and seconds Q11574 by 1/60. Only values in (0,600] minutes are accepted. Unsupported units, non-finite/invalid quantities, or out-of-range amounts exclude that external ID's duration rather than keeping a partial favorable value. An IMDb ID resolving to multiple Wikidata entities is ambiguous and excluded even if one duration looks plausible. Repeated identical bindings/converted durations are deduplicated. One valid entity with several valid durations retains all distinct variants in ascending order.

Missing both amount and unit means no duration claim. Malformed and unrequested bindings are counted separately. Bad links/schema files fail loading; a completely absent runtime snapshot leaves core search/ranking available with unknown durations. A supplied but corrupt snapshot is not silently ignored. Coverage diagnostics describe reasons and may count source bindings as well as IDs; they are not a single row-partition count like LoadReport.

`max_minutes` uses the **longest** retained variant, with an inclusive boundary. Every retained variant must fit. Unknown/ambiguous runtimes are excluded only while the optional filter is active. This guarantees consistency with the recorded quantities, not the length of a particular edition or platform version. The 600-minute bound is a documented plausibility policy, not a claim that longer films do not exist.

Wikidata retrieval is later than the 2018 rating snapshot. No synchronized-historical-metadata claim is made. Normal app/test use is offline. `fetch_runtimes.py` is an intentional refresh, which may change coverage and requires updating snapshot-specific expectations after review.

## Object design and invariants

`Movie` is a frozen domain record. It owns a positive integer ID, title, distinct genre tuple, count, and half-star total. Boolean counts/IDs are not accepted as integers. A zero count requires zero total; otherwise `count <= total_half_stars <= 10*count`. The class computes the exact mean and formats a serializable record.

`MovieCatalog` owns unique immutable Movies, an ID-to-Movie mapping, and a genre-to-frozen-ID-set index. Each posting contains exactly the IDs carrying that genre. Public record collections/results are new sequences; callers cannot mutate the internal mappings or records through the public API. Catalog construction rejects duplicate IDs or non-Movie entries. The intended path is construction through the validated loader.

`LoadReport` owns ingestion counts and rejection categories, separate from domain queries. Modules separate parsing, algorithms, and interfaces. The Streamlit resource cache reuses one loaded catalog per process; editing data while it runs requires a restart/cache clear.

`RuntimeInfo` is an immutable record of one MovieLens/IMDb/Wikidata identity and distinct exact durations. `RuntimeIndex` owns read-only records and coverage diagnostics. A catalog rejects enrichment for unknown movie IDs. `runtime(id)` returns a RuntimeInfo or None after validating the movie; `describe(movie)` adds nullable duration, variants, and source URL to its output.

## Interaction contracts

### Search and details

`search(query)` requires a string. Strip surrounding whitespace, apply Unicode `casefold`, and perform a contiguous substring search in title only. Blank query returns `[]`; no match returns `[]`. Return all matches ordered by ascending movie ID, including unrated movies. The app displays the first 100 matching table rows, clearly labels truncation, and lets any matching record be selected for details. CLI returns all matches.

`get(movie_id)` accepts a positive non-boolean integer. Invalid IDs raise `ValueError`; well-formed unknown IDs raise `KeyError`. Details show ID, title, genres, count, and mean; unrated means are not zero scores.

### Filtered top-k ranking

`top_movies(genre=None, min_ratings=20, k=5, method='heap', max_minutes=None)`:

- Genre `None` means all movies. A string genre is trimmed and matched case-insensitively against known genre names. A selected genre uses exact membership, never title substring matching. An unknown genre raises `ValueError`; a wrong genre type raises `TypeError`.
- `min_ratings` must be an integer >= 1; the threshold is inclusive. Unrated movies are excluded.
- `k` must be an integer >= 0. Booleans are rejected. Zero returns an empty list after validating parameters. Fewer than k eligible movies returns all eligible movies.
- `method` is exactly `heap` or `sort`; unknown values raise `ValueError`.
- `max_minutes` is None (no time constraint) or a positive non-boolean integer. Invalid values raise ValueError. If enabled, a movie needs an unambiguous known longest duration <= the budget. Apply this before top-k selection, never filter only the already-ranked shortlist.
- Rank by exact arithmetic mean descending, then numeric movie ID ascending. Rating count is an eligibility rule, not a tie-breaker. Display rounds to three decimals; internal order never uses rounded means.
- Filtering happens before selecting top k. Both methods return the same unique records in the same order and leave the catalog unchanged.

For the heap, larger `(exact_mean, -movie_id)` keys are better. The root is the worst retained entry. On each eligible movie, push if fewer than k entries exist; otherwise replace the root only if the new key is larger. Sort the retained entries descending at the end. Unique IDs make keys total and deterministic.

The UI offers top 5/10/20/50 and minimum counts 1–1000. It exports exactly the displayed shortlist to UTF-8 CSV. The Python API/CLI allow any nonnegative k and positive threshold.

The time-budget toggle offers 1–600 minutes; the CLI adds `--max-minutes`. No time constraint is applied by default. The exported shortlist includes the same displayed duration column. Runtime support does not alter the mean/ID ranking key or mix ratings from different sources.

### Filter explanations and threshold insight

`filter_summary(genre, min_ratings, max_minutes)` uses the same input validation and eligibility policies as ranking. It reports the candidate count after genre/count qualification but before duration filtering, then partitions it into eligible, excluded for unknown duration, and excluded for the longest variant exceeding the budget. These three outcomes sum exactly to the before-time-filter count. With no duration constraint both exclusion counts are zero and unknown durations remain eligible.

`threshold_comparison(genre, max_minutes)` reports the inclusive count thresholds 1, 20, and 100. For each, it returns eligible count and the leading movie's ID/title/exact-mean-as-float/count. Genre and duration constraint remain fixed across all rows and match the primary shortlist. Empty pools return None for leader fields; the UI labels them as no eligible movies. The comparison changes count eligibility only; it does not estimate statistical confidence or identify causal popularity effects.

This fixes the earlier explanation-panel inconsistency, where the shortlist applied a time budget but its example leaders did not. The updated UI makes coverage loss visible: with default minimum 20, all genres, and 90 minutes, 1,297 candidates partition into 127 eligible, 1,168 too long, and 2 unknown. At minimum 1 and the same time budget the eligible count still equals 127, reflecting the deliberately limited runtime snapshot, not a finding that low-support films never fit.

Computing the filter partition uses O(G+p) time and O(1) additional counting state. The three-row comparison uses three bounded ranking queries plus three eligibility scans, so its comparison complexity is O(3*(G+p+m*log(2))) for the fixed top-1 leaders and O(1) output size; it does not build a full ranking. This is extra explanatory UI work, separate from the single-query benchmark.

### Comparison

`compare(movie_ids)` accepts a list/tuple of 2–5 distinct known positive integer IDs and returns records in selection order. Invalid length or duplicates raises `ValueError`; wrong container type raises `TypeError`; unknown IDs raise `KeyError`. Unrated movies can be compared; a missing mean remains absent. The app shows a table plus a mean-only bar chart; counts remain separately visible.

The comparison table also includes the nullable longest recorded runtime. Charts remain rating-only; minutes are not placed on the star-rating axis.

Summary counts report movies, rated/unrated movies, accepted ratings, and distinct non-placeholder genres. These are descriptive counts of this snapshot.

## DS&A decision and complexity budget

Choose the bounded min-heap for small-k ranking; compare with complete sorting. The heap avoids retaining all eligible ranking entries. Neither algorithm changes the answer, and the baseline remains useful when k is large or a complete ordered list is needed. The choice is a performance/space decision, not an accuracy improvement.

Let M be loaded movies, R be rating rows, A be total movie-genre associations, G be distinct genres, p be candidate movies examined (M without a genre filter or the genre posting size), m be eligible movies, q=min(k,m), L bound title length, and h be title matches. Assume dictionary/set operations are expected O(1) and rating/key sizes fit normal machine-scale inputs. Fraction comparison uses integer arithmetic; its bit cost grows with integer sizes, so these bounds count score comparisons rather than claiming arbitrary-precision arithmetic is free.

For enrichment, let B be raw quantity bindings, J be links rows, D be usable enriched movies, and V be total retained variants. Loading the JSON/links join uses expected O(J+B) grouping work plus variant sorting O(V log(V+1)) in the worst case, and O(J+B+V) peak space. Persistent enrichment is O(D+V); the time filter performs expected O(1) runtime lookup and one rational comparison per candidate. These are additions to the MovieLens ingestion budget below. The query's O(q) ranking workspace excludes the preloaded catalog and enrichment.

| Operation | Chosen approach | Straightforward alternative |
|---|---|---|
| Parse/join/aggregate and construct catalog | Expected O(M+R+A) time; O(M+R+A) peak space because accepted user/movie pairs are remembered | Same loader for both algorithms; this cost is included separately in measurements |
| Genre candidate lookup | O(G+p) traversal/normalization, using genre postings | O(M) scan for genre membership |
| Top-k ranking, k>0 | O(G+p+m log(q+1)+q log(q+1)) time; O(q) extra query space | O(G+p+m log(m+1)) worst-case time; O(m) extra space for full sort |
| Title search | O(M*L+h log(h+1)) time; O(h) returned matches | Same search for both ranking versions |
| Details | Expected O(1) lookup | O(M) scan by ID |
| Comparison | Expected O(c) time/space for c<=5 | O(cM) repeated scans |
| Summary | O(M) time and O(M) temporary list in this implementation | Could use a single-pass aggregate with O(1) extra space |

For k=0, parameter validation is performed but no ranking scan occurs; a genre lookup may still scan G genre names. Persistent catalog storage is O(M+A); transient deduplication state from ingestion is released before queries. `movies` creates an O(M) tuple snapshot when requested; that accessor is not used inside the ranking loop.

### Measured evidence and limitations

See `reports/BENCHMARK.md`, `benchmark.csv`, and `benchmark.json`. Four nested subsets of genuine movie records (100, 1,000, 5,000, 9,742) and k=5/50/500 are evaluated. No synthetic data is used to claim production scale. Each table reports seven-run medians, separate allocation measurements, and both algorithms' equality checks. A repeated-query experiment includes ingestion/index building plus 20 queries.

The current MovieLens measurements and exact environment are in BENCHMARK.md rather than duplicated here as fixed constants. In this catalog both methods fit in memory. The heap uses less ranking workspace; sorting can be faster when k is large relative to the input. Loading includes the cross-source join and can dominate short sessions. None of these timings are speed guarantees.

`tracemalloc` measures Python allocations during queries, not total process memory. Timings include filtering but exclude ingestion unless explicitly labeled. Cached UI loads and fresh CLI invocations therefore have different latency. The benchmark reports environment and raw ranges so this distinction is inspectable.

### Large real-data experiment and resource failure

`scripts/scale_benchmark.py` runs the **same** `select_top_k` engine on 1,738,319 genuine unique IMDb title-rating rows (film, television, and other titles). Scores come from the source's weighted averages on a 10-point scale; they are never combined with MovieLens means or used as new app movie records. Input uniqueness is checked using a disk-backed SQLite primary key before timing; invalid schema/values are rejected. The raw external dataset is not distributed. Source URL, checksum, observed time, row counts, Python/platform, full result IDs, and process measurements are in `reports/scale_benchmark.json`.

Fresh standard-library-only worker subprocesses stream gzip TSV into the common engine. Measurements include parsing/key construction and report whole-process peak RSS; there is one observation per size/method, so they establish feasibility/resource behavior rather than stable latency. At full scale the recorded heap/sort results agreed, with roughly 19.625/329.938 MiB process peak RSS and 11.372/32.444 seconds respectively.

Under an explicit experimental **128 MiB total virtual-address-space cap**, the heap completed all rows and matched the uncapped full-sort oracle; the full sort raised MemoryError after about 484,452 entries. This demonstrates a checkable case where the choice affects whether the declared query budget is met. The cap is a stated deployment experiment, not a course requirement or proof that sorting fails on every machine. The uncapped baseline succeeded. See SCALE.md for raw observations and platform-specific reproduction (`resource.setrlimit` requires Unix).

The engine expects unique `(score, -id, id)` entries. Its callers validate domain records; it does not retain an O(N) deduplication set while ranking. The scale run validates uniqueness separately on disk. The shared engine uses O(N log(q+1)+q log(q+1)) score comparisons and O(q) workspace versus O(N log(N+1)) and O(N) for sort, excluding gzip decoder buffers and the process/runtime itself. A similar small-film benchmark is not evidence that the entire UI or MovieLens ingestion supports 1.7 million movies.

## Falsification line

**If either ranking method returns movie IDs in a different order from an independent exact-mean sort of all records eligible under the same genre, inclusive rating minimum, and longest-runtime budget, truncated to k with smaller IDs breaking ties, the ranking contract is broken.**

With a budget enabled, eligible means a known longest runtime <= that budget; unknown durations never qualify. Without a budget, runtime does not restrict eligibility. Run `python -m pytest -v tests/test_falsification.py` for a hand-checkable witness: Drama, count >=20, longest duration <=100, k=3 must produce `[90, 7, 30]`. Both ranking methods and both input orders are checked. The existing property tests independently generate and sort wider sets of records. This finite suite supplies counterexample checks, not a proof over every possible input.

Examples: excluding a movie exactly at the threshold, promoting a lower mean because its ID is smaller, retaining the first k seen instead of the best k, or using rounded means to decide a tie. These failures are directly testable.

## Evaluation evidence

`tests/test_catalog.py` includes hand-checked expected IDs, independent Fraction-based ordering under Hypothesis-generated inputs, all-equal tie cases under permutations, inclusive thresholds, input validation, immutable state, and close means that display identically. `tests/test_data.py` checks an out-of-order join, quoted titles, duplicate/orphan/invalid rows, unrated records, fatal schema cases, and the real snapshot. Tiny synthetic fixtures are test oracles only, not the project's real data.

`tests/test_cli.py` checks all CLI interactions and invalid-ID errors. `tests/test_app.py` uses Streamlit AppTest to enter a title, enable a time budget, filter a genre, produce an empty ranking, and handle a comparison with too few selections. `tests/test_runtimes.py` checks exact joins, seconds/hours/minutes conversion, multiple editions, missing/ambiguous/invalid data, provenance, and an independent time-filter property. `tests/test_ranking.py` checks a one-pass input stream and zero-k non-consumption.

`scripts/check_mutations.py` verifies assertion failures under five plausible mistakes: reversed ID tie-break, exclusive rating threshold, backwards heap replacement, using the shortest edition, and excluding a runtime exactly at the time budget. The shipped source remains correct; mutations run in isolated copies.

`tests/test_insights.py` independently checks filter partitions, unknown-vs-too-long outcomes, winner changes, shared time budgets, empty leader fields, and query validation. The Streamlit test also verifies that the displayed threshold explanation matches a 90-minute shortlist's constraints. The current suite contains 84 passing cases.

No timing thresholds are enforced in pytest because shared-host noise would make them fragile. Timings are evidence in a separate reproducible experiment.

Hypothesis tests use 100 deterministic examples each. Execution deadlines and the input-generation-speed health check are disabled to avoid shared-host scheduling failures, while all correctness assertions, generation validity checks, and other health checks remain active. Runtime performance is measured separately, not inferred from whether a property test generated inputs quickly.

## Non-guarantees

This is transparent aggregate ranking, not collaborative filtering, personalized prediction, causal evidence of quality, or a statistical confidence estimate. Increasing the count threshold changes eligibility and can remove niche films; it does not prove remaining means are unbiased. Runtime enrichment covers a selected subset and can reflect several editions; known catalog quantities do not guarantee a streaming cut's duration. The large experiment validates the shared ranking core, not a million-record UI or large-scale MovieLens ingestion. Genres can overlap. Missing metadata cannot be reconstructed. Titles may be inconsistent. Historical ratings cannot answer current release/availability questions. No LLM is part of the running product; AI-assisted development is documented in AI_LOG.md.
