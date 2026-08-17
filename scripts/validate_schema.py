#!/usr/bin/env python3
"""Structural validation of retailers.json (pure stdlib, no third-party deps).

This validates the single source of truth for the filter lists. It is
forward-compatible: unknown extra keys anywhere are allowed, so adding
documentation-only fields like "source" / "confidence" will not break it.

Run it directly (it resolves the repo root from its own path):

    python scripts/validate_schema.py

Exits non-zero with a clear message on the first failure.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "retailers.json")

META_REQUIRED = ["title", "description", "homepage", "license", "expires"]
ALLOWED_MOD_TOKENS = {
    "third-party",
    "image",
    "script",
    "stylesheet",
    "subdocument",
    "xmlhttprequest",
    "popup",
    "domain",
}


class SchemaError(Exception):
    pass


def fail(msg):
    raise SchemaError(msg)


def is_nonempty_str(v):
    return isinstance(v, str) and v.strip() != ""


def is_list_of_nonempty_strs(v):
    return isinstance(v, list) and all(is_nonempty_str(x) for x in v)


def require_obj(v, path):
    if not isinstance(v, dict):
        fail(f"{path}: expected an object, got {type(v).__name__}")


def validate_meta(data):
    meta = data.get("meta")
    path = "meta"
    if "meta" not in data:
        fail(f"{path}: missing required key")
    require_obj(meta, path)
    for key in META_REQUIRED:
        if key not in meta:
            fail(f"{path}.{key}: missing required key")
        if not isinstance(meta[key], str):
            fail(f"{path}.{key}: expected a string")
    for key, val in meta.items():
        if key not in META_REQUIRED and not isinstance(val, str):
            fail(f"{path}.{key}: expected a string")


def validate_pihole_exclude(data):
    path = "pihole_exclude"
    val = data.get(path, [])
    if "pihole_exclude" not in data:
        fail(f"{path}: missing required key")
    if not is_list_of_nonempty_strs(val):
        fail(f"{path}: expected a list of non-empty strings")
    for h in val:
        if h.strip() != h:
            fail(f"{path}: host '{h}' has surrounding whitespace")


def validate_engines(data):
    path = "engines"
    if "engines" not in data:
        fail(f"{path}: missing required key")
    engines = data["engines"]
    require_obj(engines, path)
    for name, eng in engines.items():
        ep = f"{path}.{name}"
        require_obj(eng, ep)
        if "result" not in eng:
            fail(f"{ep}.result: missing required key")
        if not isinstance(eng["result"], str) or eng["result"].strip() == "":
            fail(f"{ep}.result: expected a non-empty string")
        if "domain" not in eng:
            fail(f"{ep}.domain: missing required key")
        dom = eng["domain"]
        if not (is_nonempty_str(dom) or is_list_of_nonempty_strs(dom)):
            fail(f"{ep}.domain: expected a non-empty string or a non-empty list of non-empty strings")
        if "extra" in eng:
            extra = eng["extra"]
            if not isinstance(extra, list) or not all(isinstance(x, str) for x in extra):
                fail(f"{ep}.extra: expected a list of strings")


def validate_mod(mod, rule_path):
    if not isinstance(mod, str) or mod.strip() == "":
        fail(f"{rule_path}.mod: must be a non-empty string")
    for tok in mod.split(","):
        tok = tok.strip()
        if tok not in ALLOWED_MOD_TOKENS:
            fail(f"{rule_path}.mod: '{tok}' is not an allowed ABP modifier token")


def validate_rule_group(group, top, idx):
    gp = f"{top}[{idx}]"
    if not isinstance(group, dict):
        fail(f"{gp}: expected an object")
    if "name" not in group:
        fail(f"{gp}.name: missing required key")
    if not isinstance(group["name"], str):
        fail(f"{gp}.name: expected a string")
    if "rules" not in group:
        fail(f"{gp}.rules: missing required key")
    rules = group["rules"]
    if not isinstance(rules, list):
        fail(f"{gp}.rules: expected a list")
    for ri, rule in enumerate(rules):
        rp = f"{gp}.rules[{ri}]"
        if not isinstance(rule, dict):
            fail(f"{rp}: expected an object")
        if "h" not in rule:
            fail(f"{rp}.h: missing required key")
        if not isinstance(rule["h"], str) or rule["h"].strip() == "":
            fail(f"{rp}.h: expected a non-empty string")
        if "mod" in rule:
            validate_mod(rule["mod"], rp)


def validate_search(data):
    path = "search"
    if "search" not in data:
        fail(f"{path}: missing required key")
    search = data["search"]
    if not isinstance(search, list):
        fail(f"{path}: expected a list")
    seen = {}
    for idx, group in enumerate(search):
        gp = f"{path}[{idx}]"
        if not isinstance(group, dict):
            fail(f"{gp}: expected an object")
        if "name" not in group:
            fail(f"{gp}.name: missing required key")
        if not isinstance(group["name"], str):
            fail(f"{gp}.name: expected a string")
        if "domains" not in group:
            fail(f"{gp}.domains: missing required key")
        doms = group["domains"]
        if not is_list_of_nonempty_strs(doms):
            fail(f"{gp}.domains: expected a list of non-empty strings")
        for d in doms:
            if d.strip() != d:
                fail(f"{gp}.domains: domain '{d}' has surrounding whitespace")
            if d in seen:
                fail(f"search domain '{d}' in '{group['name']}' already used by '{seen[d]}'")
            seen[d] = group["name"]


def main():
    if not os.path.exists(SRC):
        fail(f"retailers.json not found at {SRC}")
    with open(SRC, encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            fail(f"retailers.json is not valid JSON: {e}")
    if not isinstance(data, dict):
        fail("top level: expected an object")

    validate_meta(data)
    validate_pihole_exclude(data)
    validate_engines(data)

    for top in ("ads", "redirects"):
        if top not in data:
            fail(f"{top}: missing required key")
        groups = data[top]
        if not isinstance(groups, list):
            fail(f"{top}: expected a list")
        for idx, group in enumerate(groups):
            validate_rule_group(group, top, idx)

    validate_search(data)

    print("OK: retailers.json valid")


if __name__ == "__main__":
    try:
        main()
    except SchemaError as e:
        print(f"FAIL: {e}")
        sys.exit(1)
