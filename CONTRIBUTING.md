# Contributing

The filter lists in this repo are **generated artifacts**. The single source of
truth is [`retailers.json`](retailers.json); the `.txt` files are produced by
[`scripts/build.py`](scripts/build.py) and validated by
[`scripts/check.py`](scripts/check.py). They are **not** committed to the repo
— GitHub Actions rebuilds them on every push to `main` and publishes them as
assets of the rolling [`latest` release](https://github.com/Lalaggi/dropship-filters/releases/latest).

## How to add a retailer

1. Open `retailers.json`.
2. Find (or add) the right group under `"search"` and add the domain, e.g.
   ```json
   { "name": "...", "domains": ["example.com", "example.co.uk"] }
   ```
3. If you know the retailer's ad/tracker or affiliate-redirect domains, add
   them to the matching `"ads"` / `"redirects"` group:
   ```json
   { "h": "ads.example.com" }
   { "h": "track.example.com", "mod": "third-party" }
   ```
   Use `"mod"` only for genuine ABP modifiers (`third-party`, `image`,
   `third-party,image`). Leave it out for plain `||domain^` rules.
4. **Do not** add a retailer's main shopping domain (e.g. `example.com`) to
   the ads/redirects lists with a bare rule — that would break direct
   navigation. DNS-level blocking already excludes bare retailer domains via
   the `pihole_exclude` list.
5. Regenerate and validate locally:
   ```sh
   python scripts/build.py
   python scripts/check.py
   # or: make build && make check
   ```
6. Commit **only** `retailers.json`. CI will rebuild and republish the lists
   automatically; the generated `.txt` files are git-ignored.

## How to add a new search engine

Add an entry under `"engines"` with the site domain and its result-card
selector (the element the result link lives inside):

```json
"example": { "domain": "example.com", "result": ".result-card" }
```

All search domains will automatically get rules for the new engine.

Additional engine keys:

- `"domain"` may be a string or a list of hostnames (e.g. regional TLDs, or the
  DDG Lite + HTML endpoints).
- `"extra"` — extra selectors combined into the `:upward(:is(...))` target.
- `"query_param"` — the search query parameter name for the live health check;
  defaults to `q` (Yandex uses `text`).

When you add an engine you MUST also:

1. Add it to `ENGINE_ORDER` in [`scripts/build.py`](scripts/build.py) — otherwise
   no rules are generated for it and the CI offline gate fails.
2. Add a fixture at `scripts/fixtures/<engine>.html` (see *Keeping engine
   selectors healthy* below).

## Validation rules

`scripts/check.py` enforces:

- No duplicate rules within a list.
- Network rules match ABP syntax; cosmetic rules match `site##...`.
- Every search `href*=` match is **protocol-anchored** (`://domain`) to avoid
  substring false positives (e.g. `dx.com` must not match `index.com`).
- No search domain is blocked as a bare network rule (that would break direct
  navigation); an exact-domain network rule requires a `$third-party` modifier.
- The Pi-hole list contains only bare hostnames and none of the
  `pihole_exclude` domains; the hosts file contains only `0.0.0.0 <host>` lines.
- Every ABP-format list carries a valid `! Checksum:` header.

The build also emits `stats.json` (version, date, per-list line counts, engine
and domain counts) for programmatic consumers.

CI runs `scripts/build.py` and `scripts/check.py` on every push/PR and fails if
the generated lists are invalid. The `latest` release is republished on push to
`main`.

## Evidence and confidence metadata (optional)

Rules and groups MAY include optional, documentation-only fields that record
*why* a domain is included. These are **ignored by the build** and are purely
for reviewers and downstream consumers:

- `"source"` — a URL or short citation backing the inclusion of the rule/group.
- `"confidence"` — one of `high`, `medium`, or `low` indicating how sure we are
  the domain belongs on the list.

Example:

```json
{
  "name": "ALIBABA.COM + TAOBAO/TMALL",
  "confidence": "high",
  "source": "https://www.alibabagroup.com/en-US/our-company",
  "domains": ["alibaba.com", "taobao.com"]
}
```

`scripts/validate_schema.py` is run in CI and is forward-compatible: any unknown
extra keys (like `"source"`, `"confidence"`, `"parent"`, `"category"`) are
allowed and will not cause validation to fail.

### Keeping engine selectors healthy

Search-engine result-card selectors live in the `engines` object of
[`retailers.json`](retailers.json). Every engine MUST have a matching fixture at
[`scripts/fixtures/<engine>.html`](scripts/fixtures) containing at least one
link-bearing result card (an element matching the engine's `result` selector that
contains a descendant `<a href="https://<retailer>">`). If the engine declares
`extra` selectors, the fixture must contain those too (e.g. DuckDuckGo's
`.web-result`).

When a search engine changes its DOM, update BOTH the selector in
`retailers.json` AND its fixture — CI runs
[`scripts/verify_selectors.py`](scripts/verify_selectors.py)
(`--offline --require-all --check-generated`) on every push/PR and fails if a
configured engine has no generated rules, a fixture is missing, or a generated
rule no longer matches its fixture. To capture a real SERP, save the page's
HTML into that fixture file so the check keeps exercising the actual markup.
