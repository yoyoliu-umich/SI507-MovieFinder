# AI assistance log

I chose the Movie Finder project and proposed the initial ranking rules and the comparison between full sorting and a min-heap. I set the scope and requested revisions. I used ChatGPT to help implement and test the project and prepare documentation. The test results below are from assistant-run checks.

## December 1, 2026: Topic selection and initial build

- **Asked:** Help choose among my three proposal topics and build the Movie Finder and Ranking Tool I selected. ChatGPT implemented the loader, domain classes, ranking methods, CLI, Streamlit interface, tests, and benchmarks.
- **Kept:** MovieLens, average rating, a minimum rating count, smaller-ID tie breaking, and the full-sort versus min-heap comparison.
- **Changed and why:** Added search, ranking, and comparison as separate modes. Used exact means for reliable ties and documented how invalid and duplicate rows are handled. Tested known results and edge cases, adjusted the generated fixtures, and recorded when sorting was faster.

## December 1, 2026: Rubric follow-up and scale

- **Asked:** Strengthen the data sources, time filter, and performance evidence.
- **Kept:** The original ranking rules and exploration modes.
- **Changed and why:** Joined a separate Wikidata snapshot through IMDb IDs so users could filter by available time. Used the longest known edition and excluded unknown durations when filtering. Compared both algorithms on a separate IMDb stress corpus; with a 128 MiB address-space cap, the heap finished and full sorting did not. Expanded data and ranking checks: 67 tests passed and five deliberately broken variants were detected.

## December 1, 2026: Check-in and reproducible setup

- **Asked:** Help prepare the check-in PDF and make the project easier to run from a fresh clone.
- **Kept:** The selected topic, data, and ranking design.
- **Changed and why:** Added checksum-verified data restoration so the project could run from a fresh clone. Kept the IMDb stress input outside the repository. Used the allowed check-in wording about questions, rather than saying I had already read the final instructions.

## December 1, 2026: Interface explanations and browser checks

- **Asked:** Improve the final interface and how it explains results.
- **Kept:** The ranking rules, snapshots, and benchmark design.
- **Changed and why:** Made the threshold comparison use the same filters as the results, and showed unknown and over-budget counts separately so exclusions were clear. Added regression tests and a demo outline. The assistant reported 75 passing tests and checked the actual interface, CSV export, empty results, and mobile layout in Chromium.

## December 4, 2026: Final review and reproducibility

- **Asked:** Review the project against the final instructions and improve verification.
- **Kept:** The app, datasets, ranking behavior, and earlier benchmark evidence.
- **Changed and why:** Added a hand-checkable falsification case for both methods and input orders; improved verified offline data reuse and setup tests; and revised the demo guide to cover the required live test. A fresh setup passed all 84 tests, caught the five deliberately broken variants, and launched Streamlit.

## December 4, 2026: Submission checklist and verification

- **Asked:** Update the submission checklist and verify the revised repository.
- **Kept:** The reviewed code, tests, and reports.
- **Changed and why:** Added a submission checklist so repository checks and Canvas deliverables were easy to distinguish. Verified the synced files and confirmed [GitHub Actions passed on Python 3.11 and 3.12](https://github.com/yoyoliu-umich/SI507-MovieFinder/actions/runs/47457035898).
