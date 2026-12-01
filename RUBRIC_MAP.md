# Evidence map for the SI 507 rubric

Target: A. This is a planning/evidence map, not an instructor grade or a claim that every tier is guaranteed.

| Category | Inspectable evidence | Limits to explain in the demo |
|---|---|---|
| Source and Structure | Independent MovieLens/Wikidata sources joined through exact external IDs; runtime units and ambiguous identities handled; Movie/Catalog/RuntimeInfo/RuntimeIndex with separate parsing, algorithms, interface | Runtime acquisition deliberately covers 1,297 supported films; it is not complete catalog coverage |
| Contract and Spec | SPEC.md states fields, validation, inclusivity, tie rules, unknown durations, variants, complexity, alternatives, resource budget, and a falsifiable ordered-ID claim | Catalog metadata is not a guarantee about a particular streaming edition; score and metadata dates differ |
| Eval Quality | 75 passing pytest cases; independent ordering/filtering properties; real snapshot/provenance checks; actual UI interactions; five plausible mutants caught by assertions | Actual Chromium interaction/download checks and assistant screenshot inspection completed; timing checks remain separate experiments |
| Complexity and Scale | Four MovieLens subset sizes; three k values; 7-run medians; 1,738,319 genuine unique title rows through the same ranking engine; actual capped sort failure while heap matches uncapped oracle | Large stress corpus contains TV/other titles and only validates the shared ranking core; single-run large timings are not stable latency estimates |
| User and Insight | Search/details, ranking/time budget/export, comparison; counts exposed beside means; same-filter threshold comparison; explicit time-filter exclusion counts | Aggregate rankings are not personalized recommendations or confidence estimates; longest-edition policy can exclude a watchable short cut |

Reproduce ordinary checks with `python -m pytest -q` and `python scripts/check_mutations.py`. See reports for all performance evidence. The instructor decides whether the evidence merits Strong/Exceptional. The latest supplied notice asks for the repository and a 3–5 minute video; the user reports peer evaluation was canceled. DEMO_GUIDE.md provides a suggested outline, but the video and course submission still require the student's actual participation. Any separate Final Deliverables document should be checked before submission.
