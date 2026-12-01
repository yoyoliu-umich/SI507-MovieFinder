# Validation record

Date: December 1, 2026. Checks were performed by the assistant in the build environment, not claimed as independent student review.

| Check | Observed result |
|---|---|
| `python -m pytest -q` | 67 passed in 14.73 seconds on the improved code/test revision |
| Streamlit AppTest | Three tabs rendered; actual 90-minute budget interaction, title entry/details, genre filtering, empty ranked results, insufficient comparison selections, and unmatched searches passed |
| Running Streamlit server | Health endpoint returned HTTP 200 `ok`; root page returned HTTP 200 HTML; test process shut down cleanly |
| CLI tests | Search, rank, details, compare, summary, and invalid-ID handling passed |
| Real data ingestion | 9,742 movies; 100,836 accepted ratings; 18 unrated movies; zero rejected rows in this snapshot |
| Independent aggregation | Every loaded movie's count and half-star sum matched a separate calculation from raw CSV |
| Snapshot checksums | MovieLens source-file SHA-256 checks, now including links.csv, matched |
| Independent Wikidata join | 1,297 requested movies; 1,295 usable durations; 101 with multiple variants; one ambiguous entity and one missing duration excluded |
| Runtime contracts | Exact ID joins, unit conversion, inclusive time budgets, longest-edition rule, missing values, malformed values, and ambiguous identities checked |
| Additional provenance | links.csv and raw Wikidata binding hashes match runtime_manifest.json |
| Real-data ranking comparison | Heap and sort agreed for all known genres and the all-genre default query |
| Property tests | Generated threshold/k/score cases matched an independent exact-order oracle; input permutations preserved tie order |
| Mutation: reversed ID tie-break | Caught by assertion in `test_rank_is_mean_not_sum_and_ties_use_smaller_id` |
| Mutation: exclusive count threshold | Caught by assertion in `test_minimum_is_inclusive_and_applied_before_top_k` |
| Mutation: backwards heap replacement | Caught by assertion in `test_heap_replaces_early_low_scores` |
| Mutation: shortest edition used | Caught by assertion in `test_longest_variant_and_unknown_excluded_before_top_k` |
| Mutation: exclusive runtime boundary | Caught by assertion in `test_longest_variant_and_unknown_excluded_before_top_k` |
| Benchmark | 24 algorithm/size/k cells; 7 runs each, separate allocation measurement; additional ingestion and repeated-query experiment |
| Large genuine-data stress run | 1,738,319 unique IMDb title-rating rows; independent subprocesses, same shared ranking engine; all uncapped heap/sort outputs agree |
| Explicit 128 MiB address-space budget | Heap completed full input and matched uncapped sort; capped sort raised MemoryError |

Mutation failure output is retained in `mutation_results.json`. The source was never modified by those checks; each mutation ran in an isolated temporary copy. Performance results and methodology are in `BENCHMARK.md`, `benchmark.csv`, and `benchmark.json`. Tested package versions are in `environment.json`.

The local Streamlit server launched successfully with development mode disabled. Streamlit's actual Python interaction tree was tested with AppTest. The improved build obtained a Chrome binary, but browser launch was blocked by the execution environment's socket restriction. Therefore browser screenshot/visual review remains incomplete; no successful visual inspection is claimed. Core interface interaction checks and server health checks passed.

Generated correctness tests use 100 deterministic examples each. Hypothesis's input-generation-speed health check and execution deadline are disabled because shared-host scheduling caused spurious timing failures; all result assertions and other health checks remain enabled. Runtime evidence comes from the separate measured benchmarks.

The large experiment's raw IMDb input is not shipped. Its documentation URL, source digest, row count, observation date, process memory, outputs, and timing results are retained in scale_benchmark.json. The app itself uses offline MovieLens/Wikidata snapshots.

The measured timings are machine-specific. No assignment grade, deployment, GitHub upload, formal-proposal approval, peer-audit completion, or course submission is claimed by this record.
