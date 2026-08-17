"""Selector-health monitor for dropship-filters.

Two modes:
  --offline : check fixtures in scripts/fixtures/<engine>.html against the
              result / extra selectors declared in retailers.json. Pure stdlib.
  --live    : best-effort headless-chromium check using Playwright (optional).

Exit code is 0 unless --live was requested AND a confirmed "broken" was found,
so the offline gating smoke test can never fail the main CI and the weekly live
job can be kept non-blocking while still being able to file an issue.
"""

import argparse
import json
import sys
from html.parser import HTMLParser
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
RETAILERS_PATH = REPO_ROOT / "retailers.json"
FIXTURES_DIR = SCRIPT_DIR / "fixtures"
REPORT_PATH = REPO_ROOT / "selector-health.json"

SAMPLE_QUERY = "temu shop"


class _Element:
    __slots__ = ("tag", "attrs", "contains_link")

    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = dict(attrs)
        self.contains_link = False


class _SelectorFinder(HTMLParser):
    """Collect every element and flag the ones that contain an out-link."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []      # currently-open elements (for nesting)
        self.elements = []   # every element seen

    def handle_starttag(self, tag, attrs):
        el = _Element(tag, attrs)
        if tag == "a":
            href = dict(attrs).get("href", "")
            if "://" in href:
                el.contains_link = True
                for ancestor in self.stack:
                    ancestor.contains_link = True
        self.stack.append(el)
        self.elements.append(el)

    def handle_startendtag(self, tag, attrs):
        el = _Element(tag, attrs)
        if tag == "a":
            href = dict(attrs).get("href", "")
            if "://" in href:
                el.contains_link = True
        self.elements.append(el)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break


def _matches_selector(el, selector):
    s = selector.strip()
    if not s:
        return False
    if s.startswith("."):
        cls = s[1:]
        return cls in (el.attrs.get("class", "") or "").split()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1]
        if "=" in inner:
            name, _, val = inner.partition("=")
            val = val.strip().strip("\"'")
            return el.attrs.get(name) == val
        return inner in el.attrs
    return el.tag == s.lower()


def _first_domain(domain):
    if isinstance(domain, list):
        return domain[0] if domain else None
    return domain


def _status_for_engine_offline(engine, spec):
    fixture = FIXTURES_DIR / f"{engine}.html"
    if not fixture.exists():
        return {
            "engine": engine,
            "mode": "offline",
            "status": "skipped",
            "matched_count": None,
            "detail": "no fixture",
        }

    parser = _SelectorFinder()
    parser.feed(fixture.read_text(encoding="utf-8", errors="replace"))

    result = spec.get("result", "")
    result_cards = [
        el for el in parser.elements
        if _matches_selector(el, result) and el.contains_link
    ]
    matched_count = len(result_cards)

    extra = spec.get("extra", []) or []
    missing_extra = [
        sel for sel in extra
        if not any(_matches_selector(el, sel) for el in parser.elements)
    ]

    if matched_count > 0 and not missing_extra:
        status = "ok"
        detail = "result card(s) with links found; extras present"
    else:
        status = "broken"
        if matched_count == 0:
            detail = f"result selector '{result}' matched 0 link-bearing cards"
        else:
            detail = f"missing extra selectors: {missing_extra}"

    return {
        "engine": engine,
        "mode": "offline",
        "status": status,
        "matched_count": matched_count,
        "detail": detail,
    }


def _status_for_engine_live(engine, spec):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {
            "engine": engine,
            "mode": "live",
            "status": "skipped",
            "matched_count": None,
            "detail": "playwright not installed",
        }

    domain = _first_domain(spec.get("domain"))
    if not domain:
        return {
            "engine": engine,
            "mode": "live",
            "status": "skipped",
            "matched_count": None,
            "detail": "no domain configured",
        }

    result = spec.get("result", "")
    url = f"https://{domain}/search?q={SAMPLE_QUERY}"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
            except Exception as nav_err:
                browser.close()
                return {
                    "engine": engine,
                    "mode": "live",
                    "status": "unknown",
                    "matched_count": None,
                    "detail": f"navigation failed/blocked: {nav_err}",
                }
            try:
                count = page.locator(result).count()
            except Exception as loc_err:
                browser.close()
                return {
                    "engine": engine,
                    "mode": "live",
                    "status": "unknown",
                    "matched_count": None,
                    "detail": f"selector eval failed: {loc_err}",
                }
            browser.close()
    except Exception as err:
        return {
            "engine": engine,
            "mode": "live",
            "status": "unknown",
            "matched_count": None,
            "detail": f"playwright error: {err}",
        }

    if count == 0:
        status = "broken"
        detail = "primary result selector matched 0 elements"
    else:
        status = "ok"
        detail = "result selector matched elements"

    return {
        "engine": engine,
        "mode": "live",
        "status": status,
        "matched_count": count,
        "detail": detail,
        "url": url,
    }


def _load_engines(only=None):
    data = json.loads(RETAILERS_PATH.read_text(encoding="utf-8"))
    engines = data.get("engines", {})
    if only:
        engines = {k: v for k, v in engines.items() if k == only}
    return engines


def _print_table(rows):
    header = ("ENGINE", "MODE", "STATUS", "MATCHED", "DETAIL")
    widths = [max(len(header[0]), *(len(str(r["engine"])) for r in rows)),
              max(len(header[1]), *(len(str(r["mode"])) for r in rows)),
              max(len(header[2]), *(len(str(r["status"])) for r in rows)),
              max(len(header[3]), *(len(str(r["matched_count"])) for r in rows)),
              max(len(header[4]), *(len(str(r["detail"])) for r in rows))]
    line = "  ".join(h.ljust(w) for h, w in zip(header, widths))
    print(line)
    print("-" * len(line))
    for r in rows:
        print("  ".join(str(x).ljust(w) for x, w in zip(
            (r["engine"], r["mode"], r["status"], r["matched_count"], r["detail"]),
            widths)))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Selector-health monitor")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--offline", action="store_true",
                       help="check fixtures against selectors (no network)")
    group.add_argument("--live", action="store_true",
                       help="best-effort live headless check via Playwright")
    parser.add_argument("--engine", help="limit to a single engine")
    args = parser.parse_args(argv)

    engines = _load_engines(only=args.engine)
    mode = "offline" if args.offline else "live"

    rows = []
    for engine, spec in engines.items():
        if args.offline:
            rows.append(_status_for_engine_offline(engine, spec))
        else:
            rows.append(_status_for_engine_live(engine, spec))

    _print_table(rows)

    report = {
        "mode": mode,
        "query": SAMPLE_QUERY,
        "engines": rows,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nWrote report to {REPORT_PATH}")

    any_broken = any(r["status"] == "broken" for r in rows)
    if args.live and any_broken:
        print("\nLive check found broken selectors (exit 1).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
