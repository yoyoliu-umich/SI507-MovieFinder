# Suggested four-minute demo

This is a preparation outline, not a recording or a substitute for the separate Final Deliverables instructions. The newer notice asks for a repository and a 3–5 minute video; peer evaluation is not required according to the instructor update relayed by the student.

## Before recording

Follow README.md to fetch the pinned data and launch Streamlit. Keep the terminal, the app, SPEC.md, and reports/SCALE.md ready. Use actual outputs from your own run. Do not imply the app hosts 1.7 million movies: that figure belongs to a separate, shared-engine stress experiment.

## 0:00–0:25 — Problem and data

Explain the user question: finding a well-rated film that fits the time available. MovieLens supplies titles and historical ratings; independent Wikidata durations make the time filter possible. Show that ratings and rating counts are separate.

## 0:25–1:35 — Use the product

- Search for Toy Story and open its details, including the linked duration source.
- Open Top movies with all genres and minimum 20 ratings. Enable 90 minutes.
- Show the partition: 127 fit, 1,168 are too long, and 2 have unknown durations.
- Compare two movies and show the average, rating count, and running time. Export a shortlist if useful.

These figures are for the bundled snapshot/default filters; use the actual displayed values if you intentionally refresh the dataset.

## 1:35–2:20 — Explain an insight

Show the rating-minimum table with the time limit off: at minimum 1, the first-ranked film is Lamerica, supported by 2 ratings; at minimum 100, it is The Shawshank Redemption, supported by 317 ratings. Explain that the eligibility rule changes what users see. This does not prove which film is objectively better.

Turn the 90-minute limit back on. Both the shortlist and explanation update together. Explain why minima 1 and 20 have the same eligible count here: duration enrichment was collected only for films with at least 20 ratings. Missing data is not a zero-minute film.

## 2:20–3:10 — Defend the algorithm

Explain how the min-heap retains only the best k candidates, with the worst retained candidate at its root. A full-sort baseline returns exactly the same ordered IDs. Smaller movie IDs break exact-mean ties.

Use SCALE.md to show a resource-budget result: the same ranking engine completed a genuine 1,738,319-title corpus with the heap under an explicit 128 MiB address-space cap, while full sorting failed. Uncapped sorting succeeded. This is a stated experimental budget, not an instructor-imposed limit or a claim that sorting always fails.

## 3:10–4:00 — Demonstrate trust and limitations

Show a meaningful test or describe the caught shortest-edition mistake: a film with 90/120-minute variants must not qualify for a 100-minute budget under the conservative longest-edition rule. The tests catch that error. The current full suite has 75 cases; show your own test output rather than quoting a count as proof by itself.

Close with limits: historical sample, aggregate rather than personalized ranking, partial runtime coverage, and no guarantee about a streaming service's particular cut. Mention AI assistance is recorded in AI_LOG.md. Your explanation should demonstrate that you understand and reviewed the choices.
