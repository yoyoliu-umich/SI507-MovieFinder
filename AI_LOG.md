# AI assistance log

## 2026-12-01 — Topic selection and project build

**User request and direction.** The user supplied their earlier three-topic pre-proposal and the SI 507 capstone specification. After discussing scope, the user said the instructor allowed all three topics and selected the second: Movie Finder and Ranking Tool. The original proposal specified average-rating ranking, a minimum rating count, movie-ID tie-breaking, and a sorting/min-heap comparison.

**Assistance requested.** ChatGPT was asked to help develop that selected project. The assistant implemented the loader, Movie/Catalog classes, both top-k paths, CLI, Streamlit interface, tests, benchmark scripts, data restoration script, and documentation. The assistant retrieved the real MovieLens archive from GroupLens, preserving the README/license and recording checksums.

**Kept from the user's design.** MovieLens small, title/genre exploration, top-k by average rating, minimum support threshold, movie-ID tie-breaking, and comparison of complete sorting with a bounded min-heap.

**Assistant choices and changes.** The assistant expanded the interaction scope to three modes: search/details, filtered ranking, and movie comparison. It used immutable Movie records and integer half-star totals with Fraction means to make ties precise. It chose to reject ambiguous duplicate metadata IDs and retain the first valid rating per user/movie pair, reporting rejected rows. These policies are explicitly documented and are choices the user should review and understand.

**Verification performed by the assistant.** The actual downloaded tables were parsed and counted. Tests checked hand-calculated outputs, independent ranking oracles, edge cases, Streamlit interactions, CLI output, and real-data results. Three injected mistakes were tested in temporary copies. A benchmark used only genuine movie subsets and recorded timings, allocation measurements, and ingestion costs. Source files were kept separate from interface code.

**Changes after checks.** An initial Hypothesis strategy using unique generated ID lists hit an input-generation health check in this environment. The assistant simplified the strategy to use enumerated unique IDs and valid generated rating totals, preserving the ordering claim without suppressing the health check. The test suite was rerun. Benchmark results showed sorting can be faster when k is large relative to the input, so the spec and report explicitly retain that limitation. A local Streamlit launch needed development mode disabled in this environment; the app itself also passed AppTest checks.

**Review status.** This entry records assistant work and the user's visible choices. It does not claim that the user has independently reviewed every implementation decision, rerun the tests, completed the course milestones, received approval of a formal proposal, or completed the defense. The user should add a dated entry after any further AI session and update what they kept or changed after reviewing the project.

## 2026-12-01 — Follow-up improvement after rubric review

**Request.** The user asked whether the first package met the instructor's requirements, then authorized further improvements. The review identified source diversity and meaningful scale evidence as weak areas; no grade was promised.

**Kept and extended.** Kept the original MovieLens mean/ID ranking and three interactions. Added an independently sourced Wikidata duration snapshot with a real product use: fitting a movie into an available time budget. Used exact MovieLens IMDb links and Wikidata P345/P2047 statements, preserved raw query responses/times/checksums, converted supported units exactly, retained multiple editions, and used the longest duration for the inclusive filter. One ambiguous identity and one missing duration were left unknown. The runtime scope is the original 1,297 films with >=20 ratings, not the whole catalog.

**Implementation and evidence.** Refactored both ranking paths into one streaming select_top_k function used by the app and large experiment. Acquired an additional genuine IMDb title-rating input only for the local scale experiment; it is not bundled, joined into MovieLens ratings, or claimed to contain films exclusively. Validated all 1,738,319 IDs for uniqueness on disk before timing. Uncapped outputs agreed; under an actual 128 MiB address-space cap, heap completed and matched the oracle while full sort raised MemoryError. Reports distinguish whole-process RSS from the small benchmark's tracemalloc measurements and single observations from medians.

**Testing changes.** Added duration-unit/identity/missing-data tests, a time-filter property, one-pass engine checks, a real UI time-budget interaction, and two more injected errors. Final result: 67 passing tests and five caught mutations. A shared-host Hypothesis input-generation timing health check failed despite ordinary bounded input generation. Instead of treating scheduler speed as correctness, configured deterministic 100-example tests, disabled that specific health check and execution deadlines, and kept all correctness assertions and other health checks. Performance remains evaluated separately. The first build's entry above describes its earlier strategy; this entry records the subsequent change.

**Interface verification limit.** Streamlit AppTest and server health checks passed. A downloaded Chrome binary could not start because this execution environment disallowed a required socket. No browser screenshot or manual visual review was claimed; this is documented as still pending.

**Review status.** All acquisition, code, and measurements in this entry were performed by the assistant. The user chose the topic and requested improvements, but has not been represented as personally validating all code, independently running the benchmark, submitting milestones, or completing the defense. Documentation and the Chinese guide were updated to explain the choices and limitations.

## 2026-12-01 — Combined check-in and repository publication

The user supplied the newer combined proposal/check-in notice, asked for a PDF, and explicitly authorized a public GitHub repository. The assistant created yoyoliu-umich/SI507-MovieFinder and prepared publication of the existing project. GitHub file uploads failed even after the user enabled the browser's file-URL permission, so the assistant used the standard web file editor instead. The GitHub setup uses a checksum-verified MovieLens download plus an encoded, compressed copy of the exact Wikidata response; it does not depend on a fresh Wikidata query or include the private IMDb benchmark input. Source data digests remain unchanged. The user said they had not yet read or still had questions about Final Deliverables, so the check-in uses the allowed questions statement rather than claiming they had read it. Nothing in this session claims Canvas submission or video completion.

## 2026-12-01 — Same-query explanations and real browser verification

**Request.** The user asked for continued improvements aimed at a strong final project. No grade was promised.

**Changes kept.** Preserved the exact mean/ID ranking, data snapshots, and heap/sort experiment. Corrected the threshold explanation to apply the active genre and time budget. Added domain-level eligibility/exclusion counts and fixed-threshold comparison rows, including explicit empty leader values. The interface now shows unknown versus over-budget exclusions separately. Updated the Chinese guide to reflect the newer repository/video notice and the user's report that peer evaluation was canceled. Added a suggested four-minute demo outline; it is not a recorded video.

**Checks.** Added eight focused regression cases and a same-query AppTest assertion. The complete suite passed: 75 tests in 13.93 seconds. A newly obtained Chrome headless shell successfully launched despite the earlier full-Chrome socket failure. The optional browser smoke script exercised actual controls, downloaded and checked CSV rows, handled empty states, and checked desktop/mobile overflow. The assistant inspected captured desktop and mobile screenshots. Reports preserve the actual 90-minute counts and browser version. This does not claim that the user independently ran checks, recorded a video, read Final Deliverables, or submitted the project.

## 2026-12-04 — Final-deliverables review and reproducibility improvements

**Request.** The user asked for continued capstone improvements toward 95+, a review of the actual project, and an estimated score. The assistant cloned the public repository and read its implementation alongside the full rubric and the newly supplied Final Deliverables PDF. Numerical estimates are informal judgments, not instructor grades or guaranteed outcomes.

**Kept.** The three application modes, domain classes, exact mean/ID ordering, historical datasets, runtime scope and longest-edition rule, and existing performance evidence remain. No new dataset or recommendation algorithm was introduced. Earlier benchmark and browser reports remain dated historical observations; they were not regenerated in this session.

**Changed and why.** Added a hand-calculated combined falsification test covering genre/count/time eligibility, unknown runtimes, multiple editions, close means, exact boundaries, and tie order. Both algorithms and two input orders are checked. The mutation runner now exercises that test alongside each targeted regression. Setup now reuses verified local files without a network call and accepts the original local ZIP under identical checksum checks; all source bytes validate before any write. Added setup regression tests for offline reuse and preservation on archive/member/runtime validation failures. Added a clean-checkout CI configuration for Python 3.11 and 3.12. Rewrote the recording guide to match the four required sections, explicitly read the falsification line, show the corresponding test and run it, then name a limitation. Shortened the falsification sentence without changing its ordering/filtering contract.

**Checks actually performed.** Installed exact requirements into a fresh Python 3.12.16 virtual environment after cloning. The original 75 tests passed. The revised suite passed all 84 cases. All five injected errors were caught; the new combined witness itself failed on every mutant (one or more input orders). A separate source-only directory restored the verified real data, passed all 84 tests, and started Streamlit with HTTP 200 at health and root endpoints. AppTest exercised the interface during pytest. No new real-browser screenshot inspection, Python 3.11 run, hosted GitHub Actions run, large benchmark rerun, student review, recording, or Canvas submission is claimed.

**Delivery status.** Changes are prepared locally with a downloadable source package. GitHub CLI has no authenticated account in this environment, so no remote commit or hosted CI result is claimed. The student still needs to review the implementation and record their own explanation.

## 2026-12-04 — Authorized GitHub synchronization and checklist

**Request.** The user explicitly asked to synchronize the validated revision to GitHub and update the checklist.

**Changes.** Added SUBMISSION_CHECKLIST.md linked from README.md, covering the seven repository requirements, actual 84-test/mutation/clean-copy checks, hosted CI status, required four-part video, truthful student review, and separate Canvas submissions. No video or Canvas step is marked complete. The GitHub connector rejected writes with HTTP 403, so the assistant used the existing signed-in GitHub web editor to publish the reviewed source and documentation, preserving main history and repository permissions. A subsequent git fetch confirmed all 14 changed files matched the reviewed local bytes. Code revision `43cfcf2` passed hosted verification on Python 3.11 and 3.12: dependency installation, source-data recovery, pytest and mutation checks all succeeded ([run](https://github.com/yoyoliu-umich/SI507-MovieFinder/actions/runs/47457035898)). The final follow-up changes only record this outcome in documentation and mark the hosted-check item complete; student review, video and Canvas submission remain pending.

## Future entry template

- Date:
- What I asked the model to do:
- What I kept:
- What I changed and why:
- What I checked:
