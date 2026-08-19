# dropship-filters

An adblock filter list that removes sketchy Chinese dropship retailers from
search results, blocks their ad networks and trackers, and stops affiliate
redirect chains — without blocking direct navigation to any of these sites.

Covers Temu, Shein, AliExpress, Wish, and a large constellation of associated
retailers including the Global Egrow network (Zaful, RoseGal, SammyDress,
DressLily, and more), the CHICV group (Noracora, JustFashionNow, StyleWe),
DHgate, Made-in-China, Banggood, LightInTheBox, and many others.

![license](https://img.shields.io/badge/license-CC--BY--SA--4.0-ff69b4)
![pipeline](https://gitlab.com/Lalaggi/dropship-filters/badges/main/pipeline.svg)

## Filter lists

There are eight generated files. Use `dropship_filters-full.txt` if you just
want everything, or pick individual sublists for more control.

| List | Description | Pi-hole safe? |
|------|-------------|:---:|
| `dropship_filters-full.txt` | Everything below combined | ⚠️ No (contains cosmetic rules) |
| `dropship_filters-ads.txt` | Ad networks & trackers only | ❌ No¹ |
| `dropship_filters-redirects.txt` | Affiliate & redirect link blocking | ❌ No¹ |
| `dropship_filters-search.txt` | Search result cosmetic hiding | ❌ No |
| `dropship_filters-pihole.txt` | Bare-domain DNS blocklist (subset of ads+redirects) | ✅ Yes |
| `dropship_filters-hosts.txt` | Same as pihole, as a `0.0.0.0` hosts file | ✅ Yes |

¹ The `ads` and `redirects` sublists contain ABP modifiers (`$third-party`,
`$image`) that DNS-level blockers silently ignore, so they are *not* fully
effective on Pi-hole/AdGuard Home. Use **`dropship_filters-pihole.txt`** for
DNS-level blocking — it contains only bare hostnames of ad/tracker/affiliate
domains and deliberately omits bare retailer domains so direct navigation
still works.

## Installation

### uBlock Origin

1. Open uBlock Origin's dashboard (click the uBO icon → open the settings cog)
2. Go to the **Filter lists** tab
3. Scroll to the bottom and expand **Custom**
4. Paste the raw URL of whichever list(s) you want into the text box
5. Click **Apply changes**

### AdGuard (browser extension)

1. Open AdGuard settings
2. Go to **Filters → Custom**
3. Click **Add custom filter**
4. Paste the raw URL and click **Next**, then **Save**

### AdGuard Home / Pi-hole (DNS-level)

Use **`dropship_filters-pihole.txt`** — a bare-domain blocklist that DNS-level
blockers understand. The `ads`/`redirects` sublists use ABP modifiers that DNS
blockers ignore, so they are not effective at this level.

In AdGuard Home go to **Filters → DNS blocklists → Add blocklist → Add a
custom list** and paste the raw URL.

In Pi-hole go to **Adlists**, paste the raw URL, and hit **Add**. Then run
**Tools → Update Gravity**.

## Raw URLs

The lists are built automatically and published as assets of the
[latest release](https://gitlab.com/Lalaggi/dropship-filters/-/releases/latest).
Use these stable download URLs (they always point to the newest build):

https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-full.txt
https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-ads.txt
https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-redirects.txt
https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-search.txt
https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-pihole.txt
https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-hosts.txt
https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-search-compat.txt
https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-full-compat.txt

A machine-readable `stats.json` (version, build date, per-list line counts,
engine/domain counts) is published alongside the lists.

### Which list should I use?

- **Default (modern uBO / AdGuard):** use the compact lists —
  `dropship_filters-full.txt` (everything) or `dropship_filters-search.txt`
  (search-result hiding only). These are smaller and faster.
- **Older / non-standard engines:** if your adblock engine silently fails to
  apply the compact rules — for example, older engines that don't support
  comma-joined hostnames or `:is()` inside `:upward()` — use
  `dropship_filters-full-compat.txt` or `dropship_filters-search-compat.txt`.
  They expand those rules into individually spelled-out, widely-supported
  equivalents at the cost of size.
- **Pi-hole / AdGuard Home (DNS-level):** keep using
  `dropship_filters-pihole.txt`. The other lists rely on cosmetic and
  ABP-modifier rules that DNS-level blockers ignore. If your tool prefers a
  classic hosts file, use `dropship_filters-hosts.txt` instead.

## One-click subscribe

| List | Subscribe |
|------|-----------|
| **Full** (everything) | [uBO / AdGuard](https://subscribe.adblockplus.org/?location=https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-full.txt&title=Dropship%20Filters) |
| **Search hiding** only | [uBO / AdGuard](https://subscribe.adblockplus.org/?location=https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-search.txt&title=Dropship%20Filters%20%E2%80%93%20Search) |
| **Ads & trackers** only | [uBO / AdGuard](https://subscribe.adblockplus.org/?location=https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-ads.txt&title=Dropship%20Filters%20%E2%80%93%20Ads) |
| **Redirects** only | [uBO / AdGuard](https://subscribe.adblockplus.org/?location=https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-redirects.txt&title=Dropship%20Filters%20%E2%80%93%20Redirects) |

> DNS-level blockers (Pi-hole / AdGuard Home) don't support one-click subscribe —
> add the `dropship_filters-pihole.txt` or `dropship_filters-hosts.txt` URL as
> a custom adlist/blocklist instead.

## What it blocks

**Search engines covered:** Google, DuckDuckGo, Bing, Qwant, Ecosia, Brave
Search, Startpage, Kagi, Yahoo, Yandex, Google Shopping, Mojeek, and the
DuckDuckGo Lite/HTML endpoints.

Google and Bing rules also cover their major regional TLDs (e.g.
`google.co.uk`, `google.de`, `bing.co.uk`, `bing.de`), and Yandex rules cover
its regional domains (`yandex.ru`, `yandex.by`, `yandex.kz`, `yandex.ua`).

The Google rules also hide the "Sponsored products" carousel cards that appear
on the main results page, and the dedicated `google_shopping` engine hides
product tiles on Google Shopping itself (`shopping.google.com`).

**Retailer groups covered:**

- **PDD Holdings** — Temu (temu.com, temu.co.uk), Pinduoduo (pinduoduo.com, yangkeduo.com)
- **Shein group** — Shein (shein.com, shein.co.uk, uk.shein.com), Romwe, SHEGLAM,
  Missguided, MOTF, Glowmode
- **Alibaba ecosystem** — AliExpress, Alibaba.com, Taobao, Tmall
  (alibaba.com, taobao.com, tmall.com, tmall.hk, world.taobao.com, world.tmall.com),
  plus Alibaba-owned Lazada, Trendyol, Daraz, Miravia
- **Wish** — Wish.com, ContextLogic
- **Joom** — Joom.com
- **Global Egrow** — Zaful, RoseGal, SammyDress, DressLily, RoseWholesale,
  NastyDress, TwinkleDeals, TrendsGal, plus long tail (Floryday, Oasap,
  EricDress, CNDirect, Jollyhers, AmiClubwear)
- **CHICV group** — Noracora, JustFashionNow, StyleWe, ChicMe, ChicNova, DressHead
- **B2B / wholesale** — DHgate, Made-in-China, GlobalSources, 1688, YiWuGo,
  TradeKey, ChinaBrands
- **Bridal / formalwear** — JJ's House, Ever-Pretty, Lalamira, VivianBridal
- **TikTok Shop** — tiktokshop.com, shop.tiktok.com (TikTok.com itself is *not* blocked)
- **Temu-adjacent** — Voghion
- **Home / furniture** — Homary, Belleze, Tribesigns, Costway
- **White-label / fulfillment** — CJ Dropshipping (cjdropshipping.com, cjpacket.com)
- **Fast fashion misc** — Rotita, ModLily, TbDress, FashionMia, RoseWe,
  TideBuy, Choies, JollyChic, Cider, Commense, Urbanic, PatPat, Cupshe, Halara
- **Electronics / gadget junk** — Banggood, GeekBuying, Tomtop,
  DealExtreme/DX, LightInTheBox, MiniInTheBox, GearBest, ChinaVasion,
  Cafago, FocalPrice, EverBuying, ChinaBuye

> Retails are defined in [`retailers.json`](retailers.json); the list files
> are generated from it (see [CONTRIBUTING.md](CONTRIBUTING.md)).

## What it does NOT do

- Block direct navigation to any of these sites. If you want to visit Temu,
  you still can — this only removes them from appearing in search results and
  stops their trackers from loading on other sites. (DNS-level/Pi-hole blocking
  is limited to ad/tracker/affiliate subdomains and deliberately omits bare
  retailer domains for this reason.)
- Block TikTok.com itself. Only TikTok *Shop* storefronts
  (`tiktokshop.com`, `shop.tiktok.com`) are hidden from search.
- Block shared SaaS storefronts (Shopify, BigCommerce, Shopline, etc.). Only
  retailer-network-owned root domains are listed.

## FAQ

**Does this block direct access to Temu / Shein / AliExpress?**
No, by design. Search-result hiding is purely cosmetic, and network blocking
only targets ad/tracker/affiliate subdomains (mostly `$third-party`). You can
always visit the sites directly.

**Why do I still see Temu in Google Shopping results?**
The "Sponsored products" carousel on the main results page and Google Shopping
tiles (`shopping.google.com`) are hidden by rules in
`dropship_filters-search.txt` / `dropship_filters-full.txt`. Make sure the list
is enabled, applied, and up to date — search engines change their DOM, so an
old snapshot of the list may miss recent markup.

**Do the DNS lists (pihole / hosts) contain retailer domains?**
No. They contain only ad, tracker, and affiliate subdomains; bare retailer
domains are deliberately omitted so direct navigation keeps working.

**Why does the list change so often?**
Search engines rotate their result-card markup and retailer networks spin up
new domains. The lists are rebuilt and republished automatically on every push
to `main`, so `latest` always points at the newest build.

**What about TikTok itself?**
TikTok.com is not blocked. Only TikTok Shop storefronts (`tiktokshop.com`,
`shop.tiktok.com`) are hidden from search, and TikTok's ad/analytics domains
(`ads.tiktok.com`, `analytics.tiktok.com`) are blocked strictly as
`$third-party` so TikTok's own pages are unaffected.

## Contributing

The `.txt` files are **generated** from [`retailers.json`](retailers.json) by
GitLab CI and published as release assets — they are no longer committed to
the repo, so do not edit them or commit them by hand. To add or change a
retailer:

1. Edit `retailers.json` (add the domain to the relevant `search` group, and
   any ad/redirect domains to the `ads`/`redirects` groups).
2. Run `python scripts/build.py` locally to preview the lists.
3. Run `python scripts/check.py` to validate them.
4. If you added a search engine or changed a selector, also run
   `python scripts/verify_selectors.py --offline --require-all --check-generated`
   (CI runs this as a gate).
5. Commit **only** `retailers.json`. CI rebuilds and republishes the lists
   automatically on push to `main`.

Found a broken selector after a search-engine DOM change? Open an issue or PR.
See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

## License

These lists are licensed under the Creative Commons Attribution-ShareAlike 4.0
International license (CC-BY-SA-4.0). See [LICENSE](LICENSE).
