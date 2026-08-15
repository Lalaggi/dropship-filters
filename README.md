# dropship-filters

An adblock filter list that removes sketchy Chinese dropship retailers from
search results, blocks their ad networks and trackers, and stops affiliate
redirect chains — without blocking direct navigation to any of these sites.

Covers Temu, Shein, AliExpress, Wish, and a large constellation of associated
retailers including the Global Egrow network (Zaful, RoseGal, SammyDress,
DressLily, and more), the CHICV group (Noracora, JustFashionNow, StyleWe),
DHgate, Made-in-China, Banggood, LightInTheBox, and many others.

## Filter lists

There are four lists. Use `dropship_filters-full.txt` if you just want
everything, or pick individual sublists for more control.

| List | Description | Pi-hole safe? |
|------|-------------|:---:|
| `dropship_filters-full.txt` | Everything below combined | ⚠️ No (contains cosmetic rules) |
| `dropship_filters-ads.txt` | Ad networks & trackers only | ✅ Yes |
| `dropship_filters-redirects.txt` | Affiliate & redirect link blocking | ✅ Yes |
| `dropship_filters-search.txt` | Search result cosmetic hiding | ❌ No |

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

Use only `dropship_filters-ads.txt` or `dropship_filters-redirects.txt` —
the full list and search list contain cosmetic rules that DNS-level blockers
do not understand and will choke on.

In AdGuard Home go to **Filters → DNS blocklists → Add blocklist → Add a
custom list** and paste the raw URL.

In Pi-hole go to **Adlists**, paste the raw URL, and hit **Add**. Then run
**Tools → Update Gravity**.

## Raw URLs

https://raw.githubusercontent.com/Lalaggi/dropship-filters/main/dropship_filters-full.txt
https://raw.githubusercontent.com/Lalaggi/dropship-filters/main/dropship_filters-ads.txt
https://raw.githubusercontent.com/Lalaggi/dropship-filters/main/dropship_filters-redirects.txt
https://raw.githubusercontent.com/Lalaggi/dropship-filters/main/dropship_filters-search.txt

## What it blocks

**Search engines covered:** Google, DuckDuckGo, Bing, Qwant, Ecosia, Brave
Search, Startpage, Kagi.

**Retailer groups covered:**

- **PDD Holdings** — Temu
- **Shein group** — Shein, Romwe
- **Alibaba ecosystem** — AliExpress (ads/trackers/search; Alibaba.com itself
  is ads/trackers only)
- **Wish** — Wish.com, ContextLogic
- **Global Egrow** — Zaful, RoseGal, SammyDress, DressLily, RoseWholesale,
  NastyDress, TwinkleDeals, TrendsGal
- **CHICV group** — Noracora, JustFashionNow, StyleWe
- **B2B / wholesale** — DHgate, Made-in-China, GlobalSources, 1688, YiWuGo
- **Fast fashion misc** — Rotita, ModLily, TbDress, FashionMia, RoseWe,
  TideBuy, Choies, JollyChic, Cider, Commense, Urbanic, PatPat, Cupshe, Halara
- **Electronics / gadget junk** — Banggood, GeekBuying, Tomtop,
  DealExtreme/DX, LightInTheBox, MiniInTheBox

## What it does NOT do

- Block direct navigation to any of these sites. If you want to visit Temu,
  you still can — this only removes them from appearing in search results and
  stops their trackers from loading on other sites.
- Block Alibaba.com from search results, as it has legitimate B2B use cases.
  Its ad/tracker domains are still blocked.

## Contributing

Found a retailer that should be added, or a broken selector after a search
engine DOM update? Open an issue or send a PR.

## License

These lists are licensed under the Creative Commons Attribution-ShareAlike 4.0
International license (CC-BY-SA-4.0). See [LICENSE](LICENSE).
