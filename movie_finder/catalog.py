"""Catalog queries, genre index, and two equivalent top-k algorithms."""
from types import MappingProxyType
from .models import Movie, ranking_key
from .ranking import select_top_k
from .runtimes import RuntimeIndex


class MovieCatalog:
    """Own immutable Movies indexed by ID and genre.

    IDs are unique. Each genre posting contains exactly the IDs that carry
    that genre. Query results are new lists; callers cannot mutate indexes.
    """
    def __init__(self, movies, runtimes=None):
        by_id = {}
        genres = {}
        for movie in movies:
            if not isinstance(movie, Movie):
                raise TypeError("Catalog entries must be Movies")
            if movie.movie_id in by_id:
                raise ValueError("Duplicate movie ID")
            by_id[movie.movie_id] = movie
            for genre in movie.genres:
                genres.setdefault(genre, set()).add(movie.movie_id)
        self._movies = MappingProxyType(by_id)
        self._genres = MappingProxyType({g: frozenset(ids) for g, ids in genres.items()})
        self._runtimes = RuntimeIndex() if runtimes is None else runtimes
        if not isinstance(self._runtimes, RuntimeIndex):
            raise TypeError("runtimes must be a RuntimeIndex")
        if any(info.movie_id not in self._movies for info in self._runtimes.records):
            raise ValueError("Runtime refers to an unknown movie")

    def __len__(self):
        return len(self._movies)

    @property
    def movies(self):
        return tuple(self._movies.values())

    @property
    def genres(self):
        return tuple(sorted(self._genres))

    def get(self, movie_id):
        if type(movie_id) is not int or movie_id <= 0:
            raise ValueError("movie_id must be a positive integer")
        return self._movies[movie_id]

    def search(self, query):
        """Case-insensitive title substring; blank query returns no results."""
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        query = query.strip().casefold()
        if not query:
            return []
        return sorted((m for m in self._movies.values() if query in m.title.casefold()),
                      key=lambda m: m.movie_id)

    def runtime(self, movie_id):
        self.get(movie_id)
        return self._runtimes.get(movie_id)

    def runtime_summary(self):
        return self._runtimes.summary()

    def describe(self, movie):
        info = self.runtime(movie.movie_id)
        return {**movie.as_dict(),
                "runtime_minutes": float(info.max_minutes) if info else None,
                "runtime_variants": [float(v) for v in info.variants_minutes] if info else [],
                "runtime_source": info.source_url if info else None}

    def eligible(self, genre=None, min_ratings=20, max_minutes=None):
        """Stream qualifying movies; threshold is inclusive and at least 1."""
        if type(min_ratings) is not int or min_ratings < 1:
            raise ValueError("min_ratings must be a positive integer")
        if max_minutes is not None and (type(max_minutes) is not int or max_minutes < 1):
            raise ValueError("max_minutes must be a positive integer or None")
        if genre is None:
            candidates = self._movies.values()
        else:
            if not isinstance(genre, str):
                raise TypeError("genre must be a string or None")
            matches = [g for g in self._genres if g.casefold() == genre.strip().casefold()]
            if not matches:
                raise ValueError("Unknown genre")
            candidates = (self._movies[i] for i in self._genres[matches[0]])
        return (m for m in candidates if m.rating_count >= min_ratings
                and (max_minutes is None or (self._runtimes.get(m.movie_id) is not None
                     and self._runtimes.get(m.movie_id).max_minutes <= max_minutes)))

    def top_movies(self, genre=None, min_ratings=20, k=5, method="heap", max_minutes=None):
        """Return at most k movies, mean descending and movie ID ascending.

        Heap retains at most k candidates. Sort materializes all candidates.
        Both use exactly the same eligibility and ranking contracts.
        """
        if type(k) is not int or k < 0:
            raise ValueError("k must be a nonnegative integer")
        if method not in ("heap", "sort"):
            raise ValueError("method must be heap or sort")
        candidates = self.eligible(genre, min_ratings, max_minutes)
        entries = ((*ranking_key(movie), movie.movie_id) for movie in candidates)
        return [self._movies[i] for i in select_top_k(entries, k, method)]

    def compare(self, movie_ids):
        """Return 2-5 distinct known movies in the requested order."""
        if not isinstance(movie_ids, (list, tuple)):
            raise TypeError("movie_ids must be a list or tuple")
        if not 2 <= len(movie_ids) <= 5:
            raise ValueError("Select between 2 and 5 movies")
        movies = [self.get(i) for i in movie_ids]
        if len(set(movie_ids)) != len(movie_ids):
            raise ValueError("Choose distinct movie IDs")
        return movies

    def filter_summary(self, genre=None, min_ratings=20, max_minutes=None):
        """Partition rating-qualified candidates by the active time rule.

        Eligible + unknown-duration exclusions + over-budget exclusions
        equals the count before time filtering. Without a time constraint,
        no movie is excluded for its duration, including unknown durations.
        """
        self.eligible(genre, min_ratings, max_minutes)  # Validate the full query.
        counts = {"before_time_filter": 0, "eligible": 0,
                  "excluded_unknown_runtime": 0, "excluded_over_budget": 0}
        for movie in self.eligible(genre, min_ratings):
            counts["before_time_filter"] += 1
            info = self._runtimes.get(movie.movie_id)
            if max_minutes is not None and info is None:
                counts["excluded_unknown_runtime"] += 1
            elif max_minutes is not None and info.max_minutes > max_minutes:
                counts["excluded_over_budget"] += 1
            else:
                counts["eligible"] += 1
        return counts

    def threshold_comparison(self, genre=None, max_minutes=None):
        """Compare count thresholds 1/20/100 with identical genre/time rules.

        Every leader is drawn from the corresponding eligible pool. Empty
        pools have no leader; a missing average is None, never zero stars.
        """
        rows = []
        for minimum in (1, 20, 100):
            count = sum(1 for _ in self.eligible(genre, minimum, max_minutes))
            top = self.top_movies(genre, minimum, 1, max_minutes=max_minutes)
            leader = top[0] if top else None
            rows.append({"minimum_ratings": minimum, "eligible_movies": count,
                         "leader_id": leader.movie_id if leader else None,
                         "leader_title": leader.title if leader else None,
                         "leader_average": float(leader.average_rating) if leader else None,
                         "leader_rating_count": leader.rating_count if leader else None})
        return rows

    def summary(self):
        rated = [m for m in self._movies.values() if m.rating_count]
        return {"movies": len(self), "rated_movies": len(rated),
                "unrated_movies": len(self) - len(rated),
                "ratings": sum(m.rating_count for m in rated),
                "genres": len(self._genres)}
