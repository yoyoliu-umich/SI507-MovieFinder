# SI 507 final submission checklist

Weichen Liu · Section 005 · Target: A / 95+ (a goal, not a guaranteed grade).

Updated December 4, 2026. Checked against the supplied Final Deliverables notice and the original rubric. Completed technical checks below were performed by the assistant; student review and recording are separate.

## Repository requirements

- [x] Root `SPEC.md`: purpose/inputs/outputs, per-source data contracts, DS&A alternative and complexity, checkable falsification line.
- [x] Root `AI_LOG.md`: dated assistance sessions, retained/changed choices and verification; no claim of independent student review.
- [x] Meaningful domain classes and invariant docstrings; parsing, catalog, algorithm, and interface separated into modules.
- [x] Real MovieLens and independent Wikidata data, ID join, unit conversion, source credits and checksums.
- [x] Source data or restoration code: pinned verified download, archived runtime snapshot, local original ZIP support, offline reuse after setup.
- [x] Root `README.md`: exact environment/install, data, test, CLI and Streamlit commands.
- [x] Three working exploration modes: search/details, filtered top-k ranking, movie comparison.
- [x] Ranking uses the specified bounded heap; full-sort baseline is callable and compared.
- [x] Pytest covers core features, exact ordering, boundaries, unknown runtimes, loader errors, CLI and Streamlit interactions.

## Evidence beyond the minimum

- [x] Existing independent exact-arithmetic oracle and generated properties retained.
- [x] New combined falsification witness: `[90, 7, 30]`, both methods and both input orders.
- [x] All **84 tests pass** after changes; a clean source-only copy also passes all 84.
- [x] Five plausible mutant implementations caught; the combined witness catches each mutant itself.
- [x] Clean-directory data restoration succeeds; Streamlit health and root endpoints return HTTP 200.
- [x] Same-query threshold insight and unknown/over-budget counts are visible in the interface.
- [x] Existing dated scale/benchmark reports remain included, with limits explained. No new large-scale timing run is claimed.
- [x] CI configuration prepared for clean GitHub checkouts on Python 3.11 and 3.12.
- [x] Hosted GitHub Actions passed on Python **3.11 and 3.12** for code revision `43cfcf2`: dependency installation, verified data recovery, pytest and all five mutation checks. [Verified run](https://github.com/yoyoliu-umich/SI507-MovieFinder/actions/runs/47457035898). Follow-up checklist/log edits only update documentation.
- [x] Reviewed code, tests, specifications, guide, reports and this checklist are synchronized to GitHub `main`.

## Student review and video — still to complete

- [ ] Run the downloaded/cloned project on your own computer using README.md.
- [ ] Review the data assumptions, class invariants, exact-score ordering, heap root/replacement logic, and AI_LOG.md. Be able to explain retained choices yourself.
- [ ] Record a screen video **3–5 minutes** long, following `DEMO_GUIDE.md` in this required order:
  1. Start the interface and show all three exploration modes.
  2. Explain the chosen DS&A and alternative; show an input or scale where behavior/performance differs and why.
  3. Read the falsification line from SPEC.md, show its test, and **run** `python -m pytest -v tests/test_falsification.py` on screen.
  4. Explain one limitation, such as selective runtime coverage or historical aggregate ratings.
- [ ] Check readable on-screen text, clear audio, actual test output, and accurate claims about the separate IMDb scale experiment.
- [ ] Verify the finished video plays and its link is accessible to the instructor if submitting a link.

## Canvas submissions — not submitted by these technical checks

- [ ] Combined Proposal & Check-in: one PDF by **December 8, 11:59 PM**. Include topic, linked data sources, algorithm, grade target, repo link, one running output, and an allowed confirmation statement. Keep the confirmation truthful.
- [ ] Final: submit **repository link plus video file/link** by **December 13, 11:59 PM**; the supplied notice accepts work through **December 20, 11:59 PM** without a late penalty.
- [ ] Check Canvas confirms the intended uploads/links. Peer audit and the old written defense are replaced/canceled under the updated notice; the video remains required.

Repository: https://github.com/yoyoliu-umich/SI507-MovieFinder
