"""One streaming top-k engine shared by the app and the scale experiment."""
import heapq


def select_top_k(entries, k, method="heap"):
    """Return IDs from unique (score, negative_id, id) entries, best first.

    Preconditions: IDs are unique and score keys are comparable exact numbers.
    Heap retains at most k entries; sort materializes every entry. Neither
    needs a complete input list, so gzip/CSV readers can stream into this API.
    """
    if type(k) is not int or k < 0:
        raise ValueError("k must be a nonnegative integer")
    if method not in ("heap", "sort"):
        raise ValueError("method must be heap or sort")
    if k == 0:
        return []
    if method == "sort":
        return [entry[2] for entry in sorted(entries, reverse=True)[:k]]
    best = []
    for entry in entries:
        if len(best) < k:
            heapq.heappush(best, entry)
        elif entry > best[0]:
            heapq.heapreplace(best, entry)
    return [entry[2] for entry in sorted(best, reverse=True)]
