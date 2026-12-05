"""Check five plausible mistakes in isolated copies; never edit the real source."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    mutations = [
        ("wrong_tie_direction", "models.py", "-movie.movie_id", "movie.movie_id",
         "test_rank_is_mean_not_sum_and_ties_use_smaller_id"),
        ("exclusive_threshold", "catalog.py", "m.rating_count >= min_ratings", "m.rating_count > min_ratings",
         "test_minimum_is_inclusive_and_applied_before_top_k"),
        ("backward_heap_replacement", "ranking.py", "entry > best[0]", "entry < best[0]",
         "test_heap_replaces_early_low_scores"),
        ("shortest_edition_used", "runtimes.py", "return self.variants_minutes[-1]", "return self.variants_minutes[0]",
         "tests/test_runtimes.py::test_longest_variant_and_unknown_excluded_before_top_k"),
        ("exclusive_runtime_boundary", "catalog.py", ".max_minutes <= max_minutes", ".max_minutes < max_minutes",
         "tests/test_runtimes.py::test_longest_variant_and_unknown_excluded_before_top_k"),
    ]
    results = []
    for name, filename, old, new, test in mutations:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            shutil.copytree(ROOT / "movie_finder", folder / "movie_finder", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "tests", folder / "tests", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy(ROOT / "pytest.ini", folder / "pytest.ini")
            target = folder / "movie_finder" / filename
            source = target.read_text()
            assert source.count(old) == 1
            target.write_text(source.replace(old, new))
            target_test = test if "::" in test else f"tests/test_catalog.py::{test}"
            execution = subprocess.run([sys.executable, "-m", "pytest", "-q", target_test,
                                        "tests/test_falsification.py"],
                                       cwd=folder, env=os.environ.copy(), capture_output=True, text=True)
            caught = execution.returncode == 1 and "AssertionError" in execution.stdout
            results.append({"mutation": name, "test": test, "caught_by_assertion": caught,
                            "exit_code": execution.returncode, "output": execution.stdout + execution.stderr})
    (ROOT / "reports/mutation_results.json").write_text(json.dumps(results, indent=2) + "\n")
    for item in results:
        print(item["mutation"], "CAUGHT" if item["caught_by_assertion"] else "NOT CAUGHT")
    return 0 if all(item["caught_by_assertion"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
