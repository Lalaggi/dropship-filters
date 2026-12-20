# Prompt: Expand dropship-filters to more dropshipping groups

You are helping improve an adblock filter list. Here is everything you need to know.

## What this project is

`dropship-filters` is a set of uBlock Origin / AdGuard / Pi-hole filter lists
that remove sketchy Chinese cross-border dropshipping retailers from search
results, block their ad/tracker networks, and block affiliate redirect chains.
It does **not** block direct navigation to these sites — you can still visit
them; they just stop appearing in search results and their trackers stop
loading elsewhere.

The lists target these groups today:
- Mega marketplaces: Temu, Shein (+Romwe, SHEGLAM), AliExpress, Wish, Joom
- B2B/wholesale: DHgate, Made-in-China, GlobalSources, 1688, YiWuGo, TradeKey, ChinaBrands
- Fast fashion: Zaful/RoseGal/etc. (Global Egrow), Noracora/StyleWe (CHICV),
  Rotita, ModLily, TbDress, Cider, Halara, Commense, PatPat, Cupshe, and others
- Electronics/gadget: Banggood, GeekBuying, Tomtop, DealExtreme/DX,
  LightInTheBox, MiniInTheBox, GearBest, ChinaVasion

## How the lists are structured (IMPORTANT)

The `.txt` files are **generated** from a single source of truth,
[`retailers.json`](../retailers.json). Never hand-edit the `.txt` files.

`retailers.json` has four keys you'll work with:
- `"ads"` — ad/tracker domains, grouped. Each rule is `{"h": "ads.example.com"}`
  or `{"h": "track.example.com", "mod": "third-party"}`.
- `"redirects"` — affiliate/redirect tracking domains, grouped.
- `"search"` — groups with `"domains": ["example.com", "example.co.uk"]`.
  Each domain gets cosmetic rules that hide it from Google, DuckDuckGo, Bing,
  Qwant, Ecosia, Brave, Startpage, and Kagi.
- `"pihole_exclude"` — bare retailer/CDN domains that must NOT appear in the
  DNS-level list (so direct navigation keeps working).

Search rules are emitted as `engine##a[href*="://DOMAIN"]:upward(<selector>)`,
always **protocol-anchored** (`://`) to avoid substring false positives —
e.g. `dx.com` must never match `index.com`. Search engines are configured once
under `"engines"` (site domain + result-card selector), so adding an engine
covers every domain automatically.

To add a retailer you update `retailers.json` and run:
```sh
python scripts/build.py && python scripts/check.py
```

## What I want from you

I want to **expand the project to cover more dropshipping / cross-border
retailer groups** beyond the ones listed above — including but not limited to:
other PDD Holdings or Alibaba-owned properties, additional Shein-group brands,
TikTok Shop and its seller/affiliate ecosystem, Temu-adjacent marketplaces,
print-on-demand and white-label networks, and any other high-volume
"ship-from-China" storefronts that clutter search results.

Please:
1. **Propose a list of additional retailer groups/brands** worth adding, with
   the main domain(s) for each and a one-line rationale (why it belongs).
2. For each, indicate which of these apply:
   - search-result hiding (almost always yes)
   - known ad/tracker domains you can name (give the actual domains)
   - known affiliate/redirect domains you can name
   If you don't know the ad/tracker domains, say so — do NOT invent them; the
   project only ships domains we're confident about.
3. Flag any **false-positive risks** (short domains, shared CDNs, SaaS
   storefronts like Shopify where the domain is the merchant's, not a retailer
   network) and how to handle them.
4. Suggest any **structural improvements** to keep the list maintainable as it
   grows (e.g. additional engines, a clearer grouping scheme, or a way to mark
   confidence per entry).

Return your answer as a concrete, actionable list I can turn into
`retailers.json` edits — organized by group, with domains separated from
ad/tracker/redirect domains.
