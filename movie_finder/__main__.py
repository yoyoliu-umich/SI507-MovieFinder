"""Portable JSON CLI: python -m movie_finder --help."""
import argparse
import json
from pathlib import Path
from .data import load_catalog


def main(argv=None):
    parser = argparse.ArgumentParser(description="Search and rank a local MovieLens collection")
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search", help="Case-insensitive title substring")
    search.add_argument("query")
    rank = commands.add_parser("rank", help="Top k by average rating")
    rank.add_argument("--genre")
    rank.add_argument("--min-ratings", type=int, default=20)
    rank.add_argument("--k", type=int, default=5)
    rank.add_argument("--method", choices=["heap", "sort"], default="heap")
    rank.add_argument("--max-minutes", type=int)
    detail = commands.add_parser("detail")
    detail.add_argument("movie_id", type=int)
    compare = commands.add_parser("compare")
    compare.add_argument("movie_ids", nargs="+", type=int)
    commands.add_parser("summary")
    args = parser.parse_args(argv)
    try:
        catalog, report = load_catalog(args.data)
        if args.command == "search":
            result = [catalog.describe(m) for m in catalog.search(args.query)]
        elif args.command == "rank":
            result = [catalog.describe(m) for m in catalog.top_movies(args.genre, args.min_ratings, args.k, args.method, args.max_minutes)]
        elif args.command == "detail":
            result = catalog.describe(catalog.get(args.movie_id))
        elif args.command == "compare":
            result = [catalog.describe(m) for m in catalog.compare(args.movie_ids)]
        else:
            result = {**catalog.summary(), "ingestion": report.as_dict(), "runtime_coverage": catalog.runtime_summary()}
    except (ValueError, KeyError, OSError, UnicodeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
