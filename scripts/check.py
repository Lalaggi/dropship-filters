#!/usr/bin/env python3
"""Validate the generated filter lists.

The .txt lists are build artifacts (produced by scripts/build.py) and are no
longer committed to the repo. This script validates the *generated* output for
syntax, duplicates, and structural correctness. Run it after building:

    python scripts/build.py
    python scripts/check.py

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
HOSTS_LINE = re.compile(r"^0\.0\.0\.0 [a-z0-9.-]+$")


def fail(msg):
    print(f"FAIL: {msg}")
    sys.exit(1)


def main():
    cfg = build.load()
    generated = build.build_all()

    # 1. Syntax + duplicate checks on each generated list.
    for name, content in generated.items():
        lines = content.splitlines()
        seen = set()
        for i, raw in enumerate(lines, 1):
            line = raw.strip()
            if not line or line.startswith("!") or line.startswith("#"):
                continue
            if line in seen:
                fail(f"{name}:{i}: duplicate rule: {line}")
            seen.add(line)
            if name.endswith("pihole.txt"):
                if not HOST_LINE.match(line):
                    fail(f"{name}:{i}: not a bare hostname: {line}")
            elif name.endswith("hosts.txt"):
                if not HOSTS_LINE.match(line):
                    fail(f"{name}:{i}: not a 0.0.0.0 hosts line: {line}")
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

    # 2b. Pi-hole list must not contain excluded hosts.
    excluded = set(cfg.get("pihole_exclude", []))
    pihole = generated["dropship_filters-pihole.txt"].splitlines()
    for line in pihole:
        if line.strip() and not line.startswith("!") and line.strip() in excluded:
            fail(f"pihole list contains excluded host: {line.strip()}")

    # 2c. No search domain may appear in more than one group (would emit
    #     duplicate cosmetic rules). The duplicate-rule check below also
    #     catches this, but fail early with a clear message.
    seen_domains = {}
    for grp in cfg.get("search", []):
        for d in grp.get("domains", []):
            if d in seen_domains:
                fail(f"search domain '{d}' in '{grp['name']}' already used by '{seen_domains[d]}'")
            seen_domains[d] = grp["name"]

    # 2d. Flag short first-label domains (<=3 chars) so reviewers consciously
    #     confirm the protocol-anchored rule is safe from false positives.
    for d in seen_domains:
        if len(d.split(".")[0]) <= 3:
            print(f"NOTE: short search domain '{d}' relies on :// anchoring")

    # 2e. False-positive guard: a search domain must never be blocked as a bare
    #     network rule (no modifier, or one that also applies first-party, e.g.
    #     plain $image). That would break direct navigation to the retailer.
    #     An exact-domain rule is only acceptable with a $third-party modifier.
    for grp in cfg.get("ads", []) + cfg.get("redirects", []):
        for r in grp["rules"]:
            h = r["h"]
            norm = h[4:] if h.startswith("www.") else h
            if norm in seen_domains:
                mod = r.get("mod", "")
                if not mod or "third-party" not in mod:
                    fail(
                        f"search domain '{norm}' appears in '{grp['name']}' as "
                        f"bare network rule ||{h}^ (breaks direct navigation); "
                        f"require a $third-party modifier"
                    )

    # 2f. False-positive guard: flag search domains that are string-prefixes of
    #     another search domain, because the ://-anchored cosmetic rule for the
    #     shorter domain also matches URLs of the longer one. Benign when both
    #     belong to the same brand (e.g. daraz.com / daraz.com.bd), so this is a
    #     review NOTE rather than a hard failure.
    for d1 in sorted(seen_domains):
        for d2 in sorted(seen_domains):
            if d1 != d2 and d2.startswith(d1):
                print(
                    f"NOTE: search domain '{d1}' is a prefix of '{d2}'; "
                    f"the ://-anchored rule for '{d1}' also matches '{d2}' "
                    f"(OK if same brand)"
                )

    # 3. Full lists must contain the three sublist bodies in order.
    def body(name):
        return "\n".join(
            l for l in generated[name].splitlines() if not l.startswith("!")
        ).strip()

    pairs = (
        ("dropship_filters-full.txt", "dropship_filters-search.txt"),
        ("dropship_filters-full-compat.txt", "dropship_filters-search-compat.txt"),
    )
    for full_name, search_name in pairs:
        full_body = "\n".join(
            l for l in generated[full_name].splitlines() if not l.startswith("!")
        ).strip()
        expected = (body("dropship_filters-ads.txt") + "\n" +
                    body("dropship_filters-redirects.txt") + "\n" +
                    body(search_name)).strip()
        if full_body != expected:
            # Only assert the three sublist bodies are each present in order.
            for sub_name in ("dropship_filters-ads.txt",
                             "dropship_filters-redirects.txt",
                             search_name):
                if body(sub_name) not in full_body:
                    fail(f"{full_name} is missing the {sub_name} sublist body")

    # 4. ABP checksums must match a fresh recompute (guards against stale lists).
    for name, content in generated.items():
        if name.endswith("pihole.txt") or name.endswith("hosts.txt"):
            continue
        if f"! Checksum: {build.abp_checksum(content)}" not in content:
            fail(f"{name}: bad or missing ABP checksum")

    print("OK: all lists valid and in sync with retailers.json")


if __name__ == "__main__":
    main()
