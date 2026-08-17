#!/usr/bin/env python3
"""Generate all dropship-filters lists from retailers.json.

Outputs (into the repo root):
  dropship_filters-ads.txt
  dropship_filters-redirects.txt
  dropship_filters-search.txt
  dropship_filters-full.txt        (exact concat of the three above)
  dropship_filters-pihole.txt      (bare hostnames only, DNS-safe)

The committed .txt files are generated artifacts: edit retailers.json and
re-run `python scripts/build.py` instead of editing the lists by hand.
"""

import base64
import datetime
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "retailers.json")
VERSION_FILE = os.path.join(ROOT, "VERSION")

ENGINE_ORDER = ["google", "duckduckgo", "bing", "qwant", "ecosia", "brave", "startpage", "kagi", "yahoo", "yandex", "google_shopping", "mojeek", "duckduckgo_lite"]


def load():
    with open(SRC, encoding="utf-8") as f:
        return json.load(f)


def version():
    try:
        with open(VERSION_FILE, encoding="utf-8") as f:
            return f.read().strip() or "1.0.0"
    except FileNotFoundError:
        return "1.0.0"


def today():
    return datetime.date.today().isoformat()


def abp_checksum(content):
    """Compute the Adblock Plus subscription checksum: base64 of the first
    12 bytes of the MD5 over the content with the checksum line removed."""
    body = re.sub(r"(?m)^! Checksum:.*\n?", "", content, count=1)
    raw = hashlib.md5(body.encode("utf-8")).digest()[:12]
    return base64.b64encode(raw).decode("ascii")


def with_checksum(content):
    """Insert an ABP checksum line directly after the Title header."""
    lines = content.splitlines()
    if not lines or not lines[0].startswith("! Title:"):
        return content
    lines.insert(1, f"! Checksum: {abp_checksum(content)}")
    return "\n".join(lines) + "\n"


def banner(title):
    bar = "!" + "=" * 24
    return f"{bar}\n! {title}\n{bar}\n"


def ads_line(r):
    if r.get("mod"):
        return f"||{r['h']}^${r['mod']}"
    return f"||{r['h']}^"


def section(entries, body_fn):
    lines = []
    for grp in entries:
        lines.append(f"! {grp['name']}")
        for r in grp["rules"]:
            lines.append(body_fn(r))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def search_section(groups, engines, expanded=False):
    out = []
    for grp in groups:
        out.append(f"! {grp['name']}")
        for domain in grp["domains"]:
            out.extend(search_lines(engines, domain, expanded=expanded))
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def _expanded():
    val = os.environ.get("DROPSHIP_EXPANDED", "")
    return val.lower() in ("1", "true", "yes", "on") if val else False


def _engine_domains(e):
    doms = e["domain"]
    if isinstance(doms, str):
        doms = [doms]
    return doms


def search_lines(engines, domain, expanded=False):
    out = []
    for ekey in ENGINE_ORDER:
        e = engines[ekey]
        doms = _engine_domains(e)
        # Combine the result selector with any extras into a single :is(...)
        # so a multi-selector engine stays as one rule.
        sels = [e["result"]] + list(e.get("extra", []))
        combined = ":is(" + ",".join(sels) + ")" if len(sels) > 1 else sels[0]
        hosts = ",".join(doms)

        if expanded:
            # Old verbose behavior: one rule per engine-domain.
            for dom in doms:
                out.append(f'{dom}##a[href*="://{domain}"]:upward({combined})')
                if domain.count(".") == 1 and not domain.startswith("www."):
                    out.append(f'{dom}##a[href*="://www.{domain}"]:upward({combined})')
            continue

        # Compact behavior: all engine domains joined into one cosmetic rule.
        if domain.count(".") == 1 and not domain.startswith("www."):
            out.append(
                f'{hosts}##a[href*="://{domain}"]:upward({combined}),'
                f'a[href*="://www.{domain}"]:upward({combined})'
            )
        else:
            out.append(f'{hosts}##a[href*="://{domain}"]:upward({combined})')
    return out


def build_all():
    cfg = load()
    meta = cfg["meta"]
    ver = version()
    date = today()

    ads_body = section(cfg["ads"], ads_line)
    redirects_body = section(cfg["redirects"], ads_line)
    search_body = search_section(cfg["search"], cfg["engines"], expanded=False)
    search_body_compat = search_section(cfg["search"], cfg["engines"], expanded=True)

    # Ad networks & trackers (sublist)
    ads_txt = (
        f"! Title: Dropship Filters \u2013 Ads & Trackers\n"
        f"! Description: Blocks ad networks, trackers, and push notification domains\n"
        f"!   operated by or associated with sketchy Chinese retailers.\n"
        f"!   No cosmetic rules \u2014 safe for use on Pi-hole, AdGuard Home, router-level blockers.\n"
        f"! Version: {ver}\n"
        f"! Last modified: {date}\n"
        f"! Expires: {meta['expires']}\n"
        f"! Homepage: {meta['homepage']}\n"
        f"! License: {meta['license']}\n"
        f"\n"
        f"{ads_body}"
    )

    redirects_txt = (
        f"! Title: Dropship Filters \u2013 Redirects & Affiliates\n"
        f"! Description: Blocks affiliate bounce links and redirect tracking domains\n"
        f"!   for sketchy Chinese retailers. Prevents silent redirects from other\n"
        f"!   sites into these retailers. Does NOT block direct navigation.\n"
        f"! Version: {ver}\n"
        f"! Last modified: {date}\n"
        f"! Expires: {meta['expires']}\n"
        f"! Homepage: {meta['homepage']}\n"
        f"! License: {meta['license']}\n"
        f"\n"
        f"{redirects_body}"
    )

    search_txt = (
        f"! Title: Dropship Filters \u2013 Search Results\n"
        f"! Description: Hides search result cards for sketchy Chinese retailers\n"
        f"!   across Google, DuckDuckGo, Bing, Qwant, Ecosia, Brave Search,\n"
        f"!   Startpage, Kagi, Yahoo, Yandex, Google Shopping, Mojeek, and the\n"
        f"!   DuckDuckGo Lite/HTML endpoints. Purely cosmetic \u2014 no network blocking.\n"
        f"! Version: {ver}\n"
        f"! Last modified: {date}\n"
        f"! Expires: {meta['expires']}\n"
        f"! Homepage: {meta['homepage']}\n"
        f"! License: {meta['license']}\n"
        f"\n"
        f"{search_body}"
    )

    full_txt = (
        f"! Title: Dropship Filters\n"
        f"! Description: {meta['description']}\n"
        f"!   Sublists:\n"
        f"!     dropship_filters-ads.txt       \u2014 ad networks & trackers (Pi-hole safe)\n"
        f"!     dropship_filters-redirects.txt \u2014 affiliate & redirect link blocking\n"
        f"!     dropship_filters-search.txt    \u2014 search result cosmetic hiding\n"
        f"!     dropship_filters-search-compat.txt \u2014 search result hiding (expanded compat)\n"
        f"!     dropship_filters-pihole.txt    \u2014 DNS-only bare-domain blocklist\n"
        f"!     dropship_filters-hosts.txt     \u2014 0.0.0.0 hosts-file variant\n"
        f"! Version: {ver}\n"
        f"! Last modified: {date}\n"
        f"! Expires: {meta['expires']}\n"
        f"! Homepage: {meta['homepage']}\n"
        f"! License: {meta['license']}\n"
        f"\n"
        f"{banner('ADS & TRACKERS')}\n"
        f"{ads_body}\n"
        f"{banner('REDIRECTS & AFFILIATES')}\n"
        f"{redirects_body}\n"
        f"{banner('SEARCH RESULTS (COSMETIC)')}\n"
        f"{search_body}"
    )

    search_compat_txt = (
        f"! Title: Dropship Filters \u2013 Search Results (Compat / expanded)\n"
        f"! Description: Expanded one-rule-per-host form for maximum compatibility\n"
        f"!   with older or non-uBO/AdGuard engines. Prefer dropship_filters-search.txt\n"
        f"!   if your engine supports comma-joined hostnames and :is().\n"
        f"! Version: {ver}\n"
        f"! Last modified: {date}\n"
        f"! Expires: {meta['expires']}\n"
        f"! Homepage: {meta['homepage']}\n"
        f"! License: {meta['license']}\n"
        f"\n"
        f"{search_body_compat}"
    )

    full_compat_txt = (
        f"! Title: Dropship Filters (Compat / expanded)\n"
        f"! Description: {meta['description']}\n"
        f"!   Expanded one-rule-per-host variant for maximum compatibility with\n"
        f"!   older or non-uBO/AdGuard engines. The search section uses\n"
        f"!   dropship_filters-search-compat.txt (prefer dropship_filters-full.txt\n"
        f"!   and dropship_filters-search.txt if your engine supports comma-joined\n"
        f"!   hostnames and :is()).\n"
        f"!   Sublists:\n"
        f"!     dropship_filters-ads.txt       \u2014 ad networks & trackers (Pi-hole safe)\n"
        f"!     dropship_filters-redirects.txt \u2014 affiliate & redirect link blocking\n"
        f"!     dropship_filters-search-compat.txt \u2014 search result hiding (expanded compat)\n"
        f"!     dropship_filters-pihole.txt    \u2014 DNS-only bare-domain blocklist\n"
        f"!     dropship_filters-hosts.txt     \u2014 0.0.0.0 hosts-file variant\n"
        f"! Version: {ver}\n"
        f"! Last modified: {date}\n"
        f"! Expires: {meta['expires']}\n"
        f"! Homepage: {meta['homepage']}\n"
        f"! License: {meta['license']}\n"
        f"\n"
        f"{banner('ADS & TRACKERS')}\n"
        f"{ads_body}\n"
        f"{banner('REDIRECTS & AFFILIATES')}\n"
        f"{redirects_body}\n"
        f"{banner('SEARCH RESULTS (COSMETIC)')}\n"
        f"{search_body_compat}"
    )

    # DNS-only list: bare hostnames from ads + redirects, minus excluded hosts.
    excluded = set(cfg.get("pihole_exclude", []))
    hosts = set()
    for grp in cfg["ads"] + cfg["redirects"]:
        for r in grp["rules"]:
            h = r["h"]
            if h in excluded:
                continue
            hosts.add(h)
    pihole_body = "\n".join(sorted(hosts)) + "\n"

    pihole_txt = (
        f"! Title: Dropship Filters \u2013 Pi-hole / DNS blocklist\n"
        f"! Description: Bare-domain blocklist of ad, tracker, and affiliate\n"
        f"!   redirect domains for sketchy Chinese retailers. Safe for Pi-hole,\n"
        f"!   AdGuard Home, and other DNS-level blockers. Does NOT contain\n"
        f"!   cosmetic rules or third-party-only image blocks, and deliberately\n"
        f"!   omits bare retailer domains so direct navigation still works.\n"
        f"! Version: {ver}\n"
        f"! Last modified: {date}\n"
        f"! Expires: {meta['expires']}\n"
        f"! Homepage: {meta['homepage']}\n"
        f"! License: {meta['license']}\n"
        f"\n"
        f"{pihole_body}"
    )

    # Hosts-format variant of the same bare hosts, as a classic /etc/hosts file.
    hosts_body = "".join(f"0.0.0.0 {h}\n" for h in sorted(hosts))
    hosts_txt = (
        f"# Title: Dropship Filters \u2013 Hosts file\n"
        f"# Description: Same ad/tracker/affiliate domains as the Pi-hole list,\n"
        f"#   formatted as a classic hosts file (0.0.0.0). DNS-level only; direct\n"
        f"#   navigation to retailers is never blocked.\n"
        f"# Version: {ver}\n"
        f"# Last modified: {date}\n"
        f"# Homepage: {meta['homepage']}\n"
        f"# License: {meta['license']}\n"
        f"\n"
        f"{hosts_body}"
    )

    return {
        "dropship_filters-ads.txt": with_checksum(ads_txt),
        "dropship_filters-redirects.txt": with_checksum(redirects_txt),
        "dropship_filters-search.txt": with_checksum(search_txt),
        "dropship_filters-search-compat.txt": with_checksum(search_compat_txt),
        "dropship_filters-full.txt": with_checksum(full_txt),
        "dropship_filters-full-compat.txt": with_checksum(full_compat_txt),
        "dropship_filters-pihole.txt": pihole_txt,
        "dropship_filters-hosts.txt": hosts_txt,
    }


def write_all():
    files = build_all()
    for name, content in files.items():
        with open(os.path.join(ROOT, name), "w", encoding="utf-8") as f:
            f.write(content)
    stats = {
        "version": version(),
        "date": today(),
        "lists": {name: len(content.splitlines()) for name, content in files.items()},
        "search_engines": len(load()["engines"]),
        "search_domains": sum(len(g["domains"]) for g in load()["search"]),
        "ads_rules": sum(len(g["rules"]) for g in load()["ads"]),
        "redirect_rules": sum(len(g["rules"]) for g in load()["redirects"]),
    }
    with open(os.path.join(ROOT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
        f.write("\n")
    return files


if __name__ == "__main__":
    out = write_all()
    for name in out:
        print(f"wrote {name} ({len(out[name].splitlines())} lines)")
