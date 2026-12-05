# Four-minute recording plan

The supplied Final Deliverables notice replaces the written defense with a **3–5 minute screen recording**. Cover the following four parts **in this order**. Record your own run and explain the choices yourself. This file is preparation, not a completed video.

Before recording, follow README.md in a fresh folder. Open the app, SPEC.md, `tests/test_falsification.py`, and `reports/SCALE.md`. Enlarge text and silence notifications. Keep a terminal in the project root with the virtual environment activated.

## 0:00–1:35 — The system running: all three modes

Start with `python -m streamlit run app.py` and open the printed local URL.

Suggested wording:

> My project helps people find and compare movies using historical MovieLens ratings and Wikidata running times. First, I can search for a title. Here is Toy Story, its rating count, and the source for its running time.

Search **Toy Story**, open details, then visit **Top movies**. Keep all genres and minimum 20; enable a **90-minute** budget. Show the resulting shortlist and the exclusions.

> The time filter uses the longest recorded edition. Unknown running times are excluded. In this saved snapshot, 127 movies fit, 1,168 are too long, and two have unknown running times among the films meeting the rating minimum.

Turn the time limit off and briefly point at the threshold comparison.

> Raising the minimum number of ratings changes who can rank first. It is an eligibility rule, not proof that the remaining scores are unbiased.

Open **Compare**, showing the default Toy Story and Star Wars selections.

> Here I can compare the same fields side by side. Average scores and rating counts are separate, so a high average with few votes is visible.

Use actual displayed counts if data was intentionally refreshed.

## 1:35–2:30 — DS&A choice, alternative, and a differing case

Show the two paths in `movie_finder/ranking.py` and the recorded result table in `reports/SCALE.md`.

> I chose a bounded min-heap for top-k results. Its root is the worst result I am keeping. A better candidate replaces that root, so I retain at most k entries. The alternative sorts every eligible record. Both must return the same IDs in the same order: exact average first, then smaller ID.
>
> For small k, the heap uses O(k) ranking space, compared with O(n) for sorting. In the recorded experiment with about 1.7 million real IMDb title records and a 128 MiB address-space cap, the heap finished but sorting ran out of memory. Uncapped sorting did finish. This experiment tests the shared ranking engine; the app itself contains 9,742 MovieLens movies.

Do not claim the heap always wins on speed. Sorting can be faster when k is large. Do not rerun the long download during the recording.

## 2:30–3:35 — Read the falsification line, show its test, run it

Open **SPEC.md → Falsification line** and **read its bold sentence aloud**. Then open `tests/test_falsification.py`.

> This example has a hand-calculated answer. With Drama, at least 20 ratings, at most 100 minutes, and k equal to three, the correct IDs are 90, 7, and 30. ID 90 is exactly on both boundaries. ID 7 has a slightly higher exact score even though it displays the same as ID 30. A film with 90- and 120-minute editions must be excluded, and unknown running times cannot qualify.

Run this visibly and wait for the result:

```sh
python -m pytest -v tests/test_falsification.py
```

> These four cases check both algorithms in both input orders. The wider suite adds generated independent-oracle tests. The mutation script also checks whether plausible mistakes break this example.

Do not substitute a screenshot or merely describe a test: the notice explicitly asks you to show and run it.

## 3:35–4:00 — One limitation

> Running-time enrichment covers only movies with at least 20 ratings in this snapshot. Lowering that threshold cannot reveal unknown runtimes, so a time-filtered list is not a complete list of all short films. Ratings are historical and aggregate, not personalized recommendations or current streaming availability. AI helped build the project, and the work and checks are recorded in AI_LOG.md.

Stop between three and five minutes. Rehearse at your natural speaking speed; this is an outline, so shorten transitions if needed.

## Submit

Canvas needs **two things**: your repository link and the video file or accessible video link. Check video playback, readable screen text, clear audio, and link access. Final deadline: December 13, 11:59 PM; the supplied notice accepts work without late penalty through December 20, 11:59 PM. The combined check-in PDF is a separate December 8 submission.
