#!/usr/bin/env python3
"""Tidy retailers.json: lowercase hosts/domains, sort lists and groups.

Pure stdlib. Reads retailers.json from the repo root (resolved from this
script's path), normalizes host/domain strings, sorts the `domains`,
`pihole_exclude`, and engine-domain lists, sorts groups by `name`, and writes
the file back with a 2-space indent and a trailing newline. No data is dropped.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "retailers.json")


def sort_key_group(g):
    return (g.get("name") or "").lower()


def normalize(data):
    data["pihole_exclude"] = sorted(
        h.lower().strip() for h in data.get("pihole_exclude", [])
    )

    for eng in data.get("engines", {}).values():
        dom = eng.get("domain")
        if isinstance(dom, list):
            eng["domain"] = sorted(d.lower().strip() for d in dom)
        elif isinstance(dom, str):
            eng["domain"] = dom.lower().strip()

    for top in ("ads", "redirects", "search"):
        groups = data.get(top, [])
        for grp in groups:
            if "rules" in grp:
                for rule in grp["rules"]:
                    if "h" in rule and isinstance(rule["h"], str):
                        rule["h"] = rule["h"].lower().strip()
            if "domains" in grp and isinstance(grp["domains"], list):
                grp["domains"] = sorted(
                    d.lower().strip() for d in grp["domains"]
                )
        data[top] = sorted(groups, key=sort_key_group)

    return data


def main():
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    data = normalize(data)
    with open(SRC, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("OK: retailers.json normalized")


if __name__ == "__main__":
    main()
