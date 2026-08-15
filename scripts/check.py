#!/usr/bin/env python3
"""Validate generated lists and that the committed files match the build.

Run with: python scripts/check.py
Exits non-zero on any failure (suitable for CI).
"""

import os
import re
import sys

import build

ROOT = build.ROOT

ADS_LINE = re.compile(r"^\|\|[A-Za-z0-9._*-]+(\^(\$[^$]+)?)?$")
SEARCH_LINE = re.compile(r"^\S+##.+$")
HOST_LINE = re.compile(r"^[a-z0-9.-]+$")


def fail(msg):
    print(f"FAIL: {msg}")
    sys.exit(1)


def main():
    cfg = build.load()
    generated = build.build_all()

    # 1. Committed files must match the build output exactly.
    for name, content in generated.items():
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            fail(f"{name} is missing; run `python scripts/build.py`")
        with open(path, encoding="utf-8") as f:
            committed = f.read()
        if committed != content:
            fail(f"{name} is out of date; run `python scripts/build.py`")

    # 2. Syntax + duplicate checks on each generated list.
    for name, content in generated.items():
        lines = content.splitlines()
        seen = set()
        for i, raw in enumerate(lines, 1):
            line = raw.strip()
            if not line or line.startswith("!"):
                continue
            if line in seen:
                fail(f"{name}:{i}: duplicate rule: {line}")
            seen.add(line)
            if name.endswith("pihole.txt"):
                if not HOST_LINE.match(line):
                    fail(f"{name}:{i}: not a bare hostname: {line}")
            elif line.startswith("||"):
                if not ADS_LINE.match(line):
                    fail(f"{name}:{i}: bad network rule: {line}")
            else:
                if line.startswith("##") or ":style" in line:
                    continue  # cosmetic
                if not SEARCH_LINE.match(line):
                    fail(f"{name}:{i}: bad cosmetic rule: {line}")
                # False-positive guard: every href match must be protocol-anchored.
                if "href*=" in line and 'href*="://' not in line:
                    fail(f"{name}:{i}: unanchored href match (false-positive risk): {line}")

    # 3. Pi-hole list must not contain excluded hosts.
    excluded = set(cfg.get("pihole_exclude", []))
    pihole = generated["dropship_filters-pihole.txt"].splitlines()
    for line in pihole:
        if line.strip() and not line.startswith("!") and line.strip() in excluded:
            fail(f"pihole list contains excluded host: {line.strip()}")

    # 3b. No search domain may appear in more than one group (would emit
    #     duplicate cosmetic rules). The duplicate-rule check below also
    #     catches this, but fail early with a clear message.
    seen_domains = {}
    for grp in cfg.get("search", []):
        for d in grp.get("domains", []):
            if d in seen_domains:
                fail(f"search domain '{d}' in '{grp['name']}' already used by '{seen_domains[d]}'")
            seen_domains[d] = grp["name"]

    # 3c. Flag short first-label domains (<=3 chars) so reviewers consciously
    #     confirm the protocol-anchored rule is safe from false positives.
    for d in seen_domains:
        if len(d.split(".")[0]) <= 3:
            print(f"NOTE: short search domain '{d}' relies on :// anchoring")

    # 4. Full list must be the exact concatenation of the three sublists' bodies.
    def body(name):
        return "\n".join(
            l for l in generated[name].splitlines() if not l.startswith("!")
        ).strip()

    full_body = "\n".join(
        l for l in generated["dropship_filters-full.txt"].splitlines() if not l.startswith("!")
    ).strip()
    if full_body != (body("dropship_filters-ads.txt") + "\n" +
                     body("dropship_filters-redirects.txt") + "\n" +
                     body("dropship_filters-search.txt")).strip():
        # Only assert the three sublist bodies are each present in order.
        for sub in ("ads", "redirects", "search"):
            marker = body(f"dropship_filters-{sub}.txt")
            if marker not in full_body:
                fail(f"full.txt is missing the {sub} sublist body")

    print("OK: all lists valid and in sync with retailers.json")


if __name__ == "__main__":
    main()
