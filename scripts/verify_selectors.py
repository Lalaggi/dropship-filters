#!/usr/bin/env python3
"""Selector-health monitor for dropship-filters.

Two modes:
  --offline : check fixtures in scripts/fixtures/<engine>.html against the
              result / extra selectors declared in retailers.json. Pure stdlib.
              With --require-all a missing fixture is a FAILURE (a real gate).
              With --check-generated the generated compact cosmetic rules are
              cross-checked against each engine's fixture.
  --live    : best-effort headless-chromium check using Playwright (optional).

Exit code is 0 unless the offline gate (--require-all / --check-generated) or
--live found a confirmed "broken", so the weekly live job can be kept
non-blocking while still being able to file an issue.
"""

import argparse
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote_plus

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
RETAILERS_PATH = REPO_ROOT / "retailers.json"
FIXTURES_DIR = SCRIPT_DIR / "fixtures"
REPORT_PATH = REPO_ROOT / "selector-health.json"

SAMPLE_QUERY = "temu shop"


class _Element:
    __slots__ = ("tag", "attrs", "contains_link", "links")

    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = dict(attrs)
        self.contains_link = False
        self.links = []  # descendant hrefs containing ://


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
                el.links.append(href)
                for ancestor in self.stack:
                    ancestor.contains_link = True
                    ancestor.links.append(href)
        self.stack.append(el)
        self.elements.append(el)

    def handle_startendtag(self, tag, attrs):
        el = _Element(tag, attrs)
        if tag == "a":
            href = dict(attrs).get("href", "")
            if "://" in href:
                el.contains_link = True
                el.links.append(href)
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


def _matches_any(el, selectors):
    return any(_matches_selector(el, s) for s in selectors)


def _engine_domains_list(spec):
    d = spec.get("domain")
    if isinstance(d, list):
        return d
    return [d]


def _first_domain(domain):
    if isinstance(domain, list):
        return domain[0] if domain else None
    return domain


def _split_is(selector):
    s = selector.strip()
    if s.startswith(":is(") and s.endswith(")"):
        inner = s[len(":is("):-1]
        return [part.strip() for part in inner.split(",") if part.strip()]
    return [s]


def _all_retailer_domains():
    data = json.loads(RETAILERS_PATH.read_text(encoding="utf-8"))
    domains = set()
    for grp in data.get("search", []):
        for d in grp.get("domains", []):
            domains.add(d)
    return domains


def _status_for_engine_offline(engine, spec, require_all=False):
    fixture = FIXTURES_DIR / f"{engine}.html"
    if not fixture.exists():
        if require_all:
            return {
                "engine": engine,
                "mode": "offline",
                "status": "broken",
                "matched_count": None,
                "detail": "missing fixture",
            }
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
    query_param = spec.get("query_param", "q")
    url = f"https://{domain}/search?{query_param}={quote_plus(SAMPLE_QUERY)}"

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


def _get_generated_search():
    """Return the generated search-list content, or None on any failure."""
    try:
        if str(SCRIPT_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPT_DIR))
        from build import build_all
    except Exception:
        return None
    try:
        files = build_all()
    except Exception:
        return None
    return files.get("dropship_filters-search.txt", "")


def _parse_search_rules(content):
    rules = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("!") or "##" not in line:
            continue
        hosts, _, body = line.partition("##")
        rules.append((hosts, body))
    return rules


def _rules_for_engine(rules, spec):
    first = _engine_domains_list(spec)[0]
    return [(h, b) for (h, b) in rules if first in [x.strip() for x in h.split(",")]]


def _extract_upward_selector(body):
    idx = body.find(":upward(")
    if idx == -1:
        return None
    start = idx + len(":upward(")
    depth = 1
    i = start
    while i < len(body) and depth > 0:
        if body[i] == "(":
            depth += 1
        elif body[i] == ")":
            depth -= 1
        i += 1
    return body[start:i - 1]


def _check_generated(engine, spec, fixture_text, rules):
    domains = _engine_domains_list(spec)
    eng_rules = _rules_for_engine(rules, spec)
    if not eng_rules:
        return "broken", "engine not present in generated rules (configured engine must generate rules)"

    hostset = set()
    for h, _b in eng_rules:
        hostset.update(x.strip() for x in h.split(","))
    missing = [d for d in domains if d not in hostset]
    if missing:
        return "broken", f"engine domain(s) missing from generated rule hostnames: {missing}"

    x = _extract_upward_selector(eng_rules[0][1])
    if x is None:
        return "broken", "could not parse :upward(selector) from generated rule"
    inner_sels = _split_is(x)

    parser = _SelectorFinder()
    parser.feed(fixture_text)
    retailer_domains = _all_retailer_domains()

    found = False
    for el in parser.elements:
        if not _matches_any(el, inner_sels):
            continue
        for href in el.links:
            # Match either bare or www-prefixed merchant hrefs (the generator
            # emits both branches for single-label domains).
            if any(
                f"://{rd}" in href or f"://www.{rd}" in href
                for rd in retailer_domains
            ):
                found = True
                break
        if found:
            break

    if not found:
        return "broken", (
            f"no link-bearing card matching '{x}' with a retailer href in fixture"
        )
    return "ok", "generated rule hides a fixture card"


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
    parser.add_argument("--require-all", action="store_true",
                       help="treat a missing fixture as a FAILURE (offline gate)")
    parser.add_argument("--check-generated", action="store_true",
                       help="cross-check generated compact rules against fixtures")
    parser.add_argument("--engine", help="limit to a single engine")
    args = parser.parse_args(argv)

    engines = _load_engines()
    if args.engine:
        engines = _load_engines(only=args.engine)
    mode = "offline" if args.offline else "live"

    rows = []
    for engine, spec in engines.items():
        if args.offline:
            rows.append(_status_for_engine_offline(engine, spec,
                                                   require_all=args.require_all))
        else:
            rows.append(_status_for_engine_live(engine, spec))

    if args.offline and args.check_generated:
        search_content = _get_generated_search()
        if search_content is None:
            for r in rows:
                if r["status"] == "skipped":
                    continue
                r["status"] = "broken"
                r["detail"] = "generated rule fetch/generation failed"
        else:
            rules = _parse_search_rules(search_content)
            for r in rows:
                if r["status"] == "skipped":
                    continue
                engine = r["engine"]
                spec = engines[engine]
                fixture = FIXTURES_DIR / f"{engine}.html"
                try:
                    text = fixture.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                st, detail = _check_generated(engine, spec, text, rules)
                if st == "broken":
                    r["status"] = "broken"
                    r["detail"] = detail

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
    if args.offline and (args.require_all or args.check_generated) and any_broken:
        print("\nOffline gate found broken selectors (exit 1).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
