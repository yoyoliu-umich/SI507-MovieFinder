# Wikidata duration snapshot

Structured data source: Wikidata Query Service, https://query.wikidata.org/sparql.

- Duration property: https://www.wikidata.org/wiki/Property:P2047
- IMDb identifier property: https://www.wikidata.org/wiki/Property:P345
- Structured-data license: CC0, https://www.wikidata.org/wiki/Wikidata:Licensing
- Reproduction code: `scripts/fetch_runtimes.py`
- Raw bindings, exact queries, and retrieval times: `wikidata_runtime.json`
- File digests and join provenance: `runtime_manifest.json`

Selection: the 1,297 films with at least 20 accepted MovieLens ratings in the bundled snapshot. IDs come from GroupLens links.csv; external titles are never fuzzy-matched. Queries use Wikidata's best-ranked P2047 statements and include amount plus unit. Supported units are minute (Q7727), hour (Q25235), and second (Q11574).

There are 1,295 unambiguous usable enrichments, including 101 movies with multiple positive durations. One queried ID has multiple entities and one lacks a usable duration; neither is guessed. Full-catalog coverage is not claimed. The longest retained duration is used for time-budget eligibility; no particular theatrical/director's/streaming cut is inferred.

This file documents attribution and provenance; it does not imply that Wikidata or GroupLens endorses this project. Runtime source links are displayed in the movie detail interface.
