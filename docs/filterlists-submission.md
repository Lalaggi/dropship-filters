# FilterLists Submission — Dropship Filters

This document is a ready-to-paste entry for
[collinbarrett/FilterLists](https://github.com/collinbarrett/FilterLists). It
follows the repository's EF Core seed-data format under
`services/Directory/data/` (and the matching migration under
`services/Directory/FilterLists.Directory.Infrastructure.Migrations/Migrations/`).

## Summary

Add **Dropship Filters**, an adblock/hosts list that removes sketchy Chinese
dropship retailers from search results, blocks their ad networks and trackers,
and stops affiliate redirect chains without blocking direct navigation.

## Entry details

- **Name:** Dropship Filters
- **Description:** An adblock filter list that removes sketchy Chinese dropship
  retailers (Temu, Shein, AliExpress, Wish, and a large constellation of
  associated networks) from search results, blocks their ad networks and
  trackers, and stops affiliate redirect chains — without blocking direct
  navigation to these sites.
- **Maintainer:** Lalaggi
- **Homepage / policy URL:** https://gitlab.com/Lalaggi/dropship-filters
- **Issues URL:** https://gitlab.com/Lalaggi/dropship-filters/-/issues
- **License:** CC-BY-SA-4.0 (`LicenseId` = 8, "CC BY-SA 4.0")
- **Syntaxes:** Adblock Plus (`SyntaxId` = 3), uBlock Origin Static
  (`SyntaxId` = 4), AdGuard (`SyntaxId` = 6), Hosts (localhost IPv4,
  `SyntaxId` = 1 — used by the Pi-hole bare-domain variant)
- **Language:** English (`LanguageId` = 37)
- **Tags:** dropshipping, tracker, affiliate, china
- **Platforms / software:** uBlock Origin, AdGuard (browser + Home), Adblock
  Plus, Pi-hole, Chrome, Firefox, Safari, Edge

## List URLs (7)

All are stable "latest release" download URLs. The two `-compat` variants are
expanded, maximum-compatibility forms published by the next release rebuild.

1. Full (compact):
   `https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-full.txt`
2. Ads:
   `https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-ads.txt`
3. Redirects:
   `https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-redirects.txt`
4. Search (compact):
   `https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-search.txt`
5. Pi-hole (hosts-style bare domains):
   `https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-pihole.txt`
6. Search (compat):
   `https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-search-compat.txt`
7. Full (compat):
   `https://gitlab.com/Lalaggi/dropship-filters/-/packages/generic/dropship-filters/latest/dropship_filters-full-compat.txt`

## Seed-data edits (per file)

### `FilterList.json`
```json
{
  "description": "An adblock filter list that removes sketchy Chinese dropship retailers (Temu, Shein, AliExpress, Wish, and a large constellation of associated networks) from search results, blocks their ad networks and trackers, and stops affiliate redirect chains — without blocking direct navigation to these sites.",
  "homeUrl": "https://gitlab.com/Lalaggi/dropship-filters",
  "id": 2861,
  "issuesUrl": "https://gitlab.com/Lalaggi/dropship-filters/-/issues",
  "licenseId": 8,
  "name": "Dropship Filters"
}
```

### `Maintainer.json`
```json
{
  "id": 217,
  "name": "Lalaggi",
  "url": "https://gitlab.com/Lalaggi"
}
```

### `Tag.json` (new controlled-vocabulary tags)
```json
{ "description": "Blocks or hides dropshipping retailers and their storefronts", "id": 42, "name": "dropshipping" }
{ "description": "Blocks trackers and other privacy-invasive resources from these retailers", "id": 43, "name": "tracker" }
{ "description": "Blocks affiliate and redirect link chains", "id": 44, "name": "affiliate" }
{ "description": "Targets Chinese-origin e-commerce and dropshipping retailers", "id": 45, "name": "china" }
```

### `FilterListViewUrl.json` (7 URLs, `filterListId` = 2861)
| Id | Primariness | Url |
|----|-------------|-----|
| 3268 | 1 | .../dropship_filters-full.txt |
| 3269 | 2 | .../dropship_filters-ads.txt |
| 3270 | 3 | .../dropship_filters-redirects.txt |
| 3271 | 4 | .../dropship_filters-search.txt |
| 3272 | 5 | .../dropship_filters-pihole.txt |
| 3273 | 6 | .../dropship_filters-search-compat.txt |
| 3274 | 7 | .../dropship_filters-full-compat.txt |

### Junction rows
- `FilterListMaintainer.json`: `{ "filterListId": 2861, "maintainerId": 217 }`
- `FilterListSyntax.json`: `{ "filterListId": 2861, "syntaxId": 3 }`,
  `{ "filterListId": 2861, "syntaxId": 4 }`,
  `{ "filterListId": 2861, "syntaxId": 6 }`,
  `{ "filterListId": 2861, "syntaxId": 1 }`
- `FilterListTag.json`: `{ "filterListId": 2861, "tagId": 42 }`,
  `{ "filterListId": 2861, "tagId": 43 }`,
  `{ "filterListId": 2861, "tagId": 44 }`,
  `{ "filterListId": 2861, "tagId": 45 }`
- `FilterListLanguage.json`: `{ "filterListId": 2861, "languageId": 37 }`

## PR description template

```
Title: Add Dropship Filters

Body:

Adds the **Dropship Filters** list to the directory.

- Name: Dropship Filters
- Maintainer: Lalaggi
- License: CC-BY-SA-4.0
- Homepage: https://gitlab.com/Lalaggi/dropship-filters
- Syntaxes: Adblock Plus, uBlock Origin Static, AdGuard, Hosts (Pi-hole)
- Tags: dropshipping, tracker, affiliate, china
- 7 release "latest/download" URLs (full, ads, redirects, search, pihole,
  search-compat, full-compat) are included as view URLs.

The two `-compat` variants are expanded maximum-compatibility forms published
by the next release rebuild. The Pi-hole URL is a hosts-style bare-domain
blocklist.

Note: this PR adds the JSON seed data and the `Up`/`Down` migration. The
`.Designer.cs` / model snapshot could not be regenerated in the submission
environment (no `dotnet`); please run
`dotnet ef migrations add AddDropshipFilters -p FilterLists.Directory.Infrastructure.Migrations -s FilterLists.Directory.Api`
to finalize, or let CI handle it.
```
