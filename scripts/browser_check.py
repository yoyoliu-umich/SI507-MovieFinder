"""Optional real-browser smoke check; requires Playwright and Chromium.

Install with pip install playwright and python -m playwright install chromium.
This is separate from the ordinary pytest dependencies and test count.
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-path", help="Optional Chrome/headless-shell executable")
    parser.add_argument("--screenshots", type=Path, help="Optional directory for local review images")
    parser.add_argument("--port", type=int, default=8521)
    args = parser.parse_args()
    checks = {}
    url = f"http://127.0.0.1:{args.port}"
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        images = args.screenshots
        if images:
            images.mkdir(parents=True, exist_ok=True)
        with (folder / "server.log").open("w") as log:
            server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py",
                                       "--server.address", "127.0.0.1", "--server.port", str(args.port)],
                                      cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(100):
                    if server.poll() is not None:
                        raise RuntimeError("Streamlit exited before startup")
                    try:
                        with urllib.request.urlopen(url + "/_stcore/health", timeout=1) as response:
                            assert response.status == 200
                        break
                    except OSError:
                        time.sleep(0.2)
                else:
                    raise RuntimeError("Streamlit did not become ready")
                with sync_playwright() as p:
                    options = {"headless": True}
                    if args.browser_path:
                        options["executable_path"] = args.browser_path
                    browser = p.chromium.launch(**options)
                    page = browser.new_page(viewport={"width": 1440, "height": 1050})
                    page.goto(url, wait_until="domcontentloaded")
                    page.get_by_role("tab", name="Top movies", exact=True).wait_for(timeout=30000)
                    page.get_by_role("tab", name="Top movies", exact=True).click()
                    # Streamlit's visible label wraps a hidden native switch.
                    # Keyboard activation tests the actual accessible control.
                    toggle = page.get_by_role("switch", name="Fit my available time", exact=True)
                    toggle.press("Space")
                    assert toggle.is_checked()
                    budget = page.get_by_role("spinbutton", name="Time available (minutes)", exact=True)
                    budget.fill("90")
                    budget.press("Enter")
                    page.get_by_text("127", exact=True).wait_for()
                    page.get_by_text("1,168", exact=True).wait_for()
                    page.locator('[data-testid="stDataFrame"]').nth(1).wait_for()
                    page.wait_for_timeout(400)
                    assert page.locator('[data-testid="stException"]').count() == 0
                    checks["time_filter"] = "127 fit, 1168 too long, 2 unknown at all genres/minimum 20/90 minutes"
                    checks["desktop_horizontal_overflow"] = page.evaluate("document.documentElement.scrollWidth > innerWidth")
                    if images:
                        page.screenshot(path=str(images / "ranking_desktop.png"), full_page=True)
                    with page.expect_download() as event:
                        page.get_by_role("button", name="Save this shortlist as CSV", exact=True).click()
                    download = folder / "shortlist.csv"
                    event.value.save_as(download)
                    with download.open(encoding="utf-8", newline="") as source:
                        rows = list(csv.DictReader(source))
                    assert len(rows) == 5
                    assert all(float(row["Max runtime (min)"]) <= 90 and int(row["Ratings"]) >= 20 for row in rows)
                    checks["csv_export"] = "five known-runtime results satisfy the active constraints"
                    budget.fill("1")
                    budget.press("Enter")
                    page.get_by_text("No movies meet this threshold. Lower the minimum or choose another genre.", exact=True).wait_for()
                    assert page.locator('[data-testid="stException"]').count() == 0
                    checks["empty_time_filter"] = "helpful empty state; no exception"
                    budget.fill("90")
                    budget.press("Enter")
                    page.get_by_text("127", exact=True).wait_for()
                    page.get_by_role("tab", name="Search & details", exact=True).click()
                    search = page.get_by_role("textbox", name="Search titles", exact=True)
                    search.fill("Toy Story")
                    search.press("Enter")
                    page.get_by_role("heading", name="Toy Story (1995)", exact=True).wait_for()
                    if images:
                        page.screenshot(path=str(images / "search_desktop.png"), full_page=True)
                    checks["search_details"] = "Toy Story details rendered"
                    search.fill("zzzz_no_movie")
                    search.press("Enter")
                    page.get_by_text("No matching titles. Try a shorter part of the name.", exact=True).wait_for()
                    checks["unmatched_search"] = "helpful empty search state"
                    page.get_by_role("tab", name="Compare", exact=True).click()
                    page.get_by_role("heading", name="Put a few choices side by side", exact=True).wait_for()
                    assert page.locator('[data-testid="stException"]').count() == 0
                    if images:
                        page.screenshot(path=str(images / "compare_desktop.png"), full_page=True)
                    checks["comparison"] = "table and chart render without exception"
                    page.set_viewport_size({"width": 390, "height": 844})
                    page.wait_for_timeout(400)
                    checks["mobile_horizontal_overflow"] = page.evaluate("document.documentElement.scrollWidth > innerWidth")
                    if images:
                        page.screenshot(path=str(images / "compare_mobile.png"), full_page=True)
                    assert not checks["desktop_horizontal_overflow"]
                    assert not checks["mobile_horizontal_overflow"]
                    checks["browser_version"] = browser.version
                    browser.close()
            finally:
                server.terminate()
                server.wait(timeout=10)
    (ROOT / "reports/browser_check.json").write_text(json.dumps(checks, indent=2) + "\n")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
