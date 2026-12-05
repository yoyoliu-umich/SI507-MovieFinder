# Validation record

Date: December 1, 2026. Checks were performed by the assistant in the build environment, not claimed as independent student review.

| Check | Observed result |
|---|---|
| `python -m pytest -q` | 75 passed in 13.93 seconds on the follow-up code/test revision |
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

The local Streamlit server launched successfully with development mode disabled. In addition to AppTest, the optional `scripts/browser_check.py` ran against Chrome headless shell 158.0.8127.88. It exercised the visible time-budget control, CSV download, empty time/search states, search/details, and comparison table/chart. At all genres, minimum 20, and 90 minutes, the interface reported 127 eligible, 1,168 over budget, and two unknown out of 1,297 candidates. The downloaded five-row CSV respected the active constraints. Desktop and mobile checks found no page-level horizontal overflow. The assistant inspected captured desktop ranking/search/comparison and mobile comparison screenshots; this is not a claim that the student reviewed the interface on their own device. Machine-readable observations are in `browser_check.json`.

Eight additional regression cases cover same-budget threshold insights, threshold-dependent leaders, empty leaders, exclusion-count partitions, unknown runtime behavior, and invalid parameters. The AppTest time-budget case also checks the insight table against the domain result.
Generated correctness tests use 100 deterministic examples each. Hypothesis's input-generation-speed health check and execution deadline are disabled because shared-host scheduling caused spurious timing failures; all result assertions and other health checks remain enabled. Runtime evidence comes from the separate measured benchmarks.

The large experiment's raw IMDb input is not shipped. Its documentation URL, source digest, row count, observation date, process memory, outputs, and timing results are retained in scale_benchmark.json. The app itself uses offline MovieLens/Wikidata snapshots.

The measured timings are machine-specific. No assignment grade, deployment, formal-proposal approval, course submission, or completed video is claimed by this record. The public repository is published separately; the user reports that peer evaluation was canceled.

## December 4, 2026 follow-up verification

The assistant cloned the public repository into a new directory and installed requirements in a fresh Python 3.12.16 virtual environment. Original baseline: **75 passed in 10.52 seconds**. Revised suite: **84 passed in 11.45 seconds**. A separate source-only copy then fetched verified data and passed **84 tests in 11.22 seconds**, including Streamlit AppTest interactions. That clean copy also launched Streamlit: health HTTP 200 with `ok`, root HTTP 200 with HTML; the process was stopped after checking.

Added four combined falsification cases (two methods × two input orders) and five setup cases. Setup checks include a local original ZIP, offline reuse, and unchanged existing data under archive/member/runtime checksum failures. The revised mutation runner caught all five existing mutants. The combined witness independently failed on all five mutant implementations: four cases each for reversed ties, exclusive count, shortest edition, and exclusive runtime, and two for backwards heap replacement.

The demo command `python -m pytest -v tests/test_falsification.py` passed all four cases. `git diff --check` passed. GitHub Actions configuration covers Python 3.11 and 3.12, but hosted execution and a local 3.11 run are not claimed. The earlier benchmarks and Chromium observations above remain December 1 evidence. No video has been recorded by this verification.

### Published revision verification

All 14 changed files in GitHub main revision `43cfcf2` were fetched and matched the reviewed local bytes. [GitHub Actions run 47457035898](https://github.com/yoyoliu-umich/SI507-MovieFinder/actions/runs/47457035898) completed successfully on **Python 3.11 and 3.12**, including dependency installation, verified source restoration, pytest and all five mutation checks. Subsequent checklist/log/evidence-map edits only document the verified result; they do not change tested code. No student video or Canvas submission is claimed.
