# Ouedkniss: how the site behaves (from real runs)

Read this before you browse. Each point cost time to find out.

## Browser
- Use Claude in Chrome if it is connected. Otherwise use the built-in browser pane and tell the user in one line.
- **In the built-in pane, set the viewport to at least 1400×900 (`resize_window`) before you load a results page.** At the pane's default narrow width, the results grid never renders: you only see the category tiles and ads.
- Read the data with `javascript_tool` (`scripts/extract.js`). Don't call Ouedkniss's API (`api.ouedkniss.com/graphql`) with `fetch` from the page. The auto-mode classifier blocked that once as unauthorized access, so stay with reading what the page shows.
- A `javascript_tool` call times out after about 45 s. Each results page takes about 6 s to scroll and read, so do at most 5 pages per call. If a call times out, the script keeps running in the page: wait about 15 s, then read `window.okOrder.length` and `location.pathname` before you go on.
- Only read the site. Never sign in, never message anyone, never click "إتصال" (call) or "رسالة" (message).

## URLs
Results URL pattern: `https://www.ouedkniss.com/<category-slug>/<page>?<filters>`

Category slugs:

| Slug | What it is | Status |
|---|---|---|
| `immobilier-location` | all rentals | verified |
| `immobilier-location-local` | محل: shops, offices, plateaux | verified |
| `immobilier-location-autre` | آخر (other); few listings | verified |
| `immobilier-vente-…` | the same families, for sale | not verified |

- Other tiles are apartment (شقة), villa, land, building (عمارة), bungalow, warehouse/factory (مستودع - مصنع). **Their slugs are not verified.** Open `immobilier-location/1`, click the tile, and read the URL.
- **Ouedkniss has no "bureau" category.** Offices and plateaux are listed under "Local". A keyword search for `bureau` mostly matches agency names ("Bureau d'affaires …"), so don't use it to find offices.
- Keyword search (`keywords=...`) only matches the auto-generated titles ("كراء محل الجزائر حيدرة"), not the descriptions. It is almost useless for property features.

Filter parameters. The site writes these itself when you use its "تخصيص" (filters) panel:

| Parameter | Meaning |
|---|---|
| `regionIds=16` | wilaya code: Alger 16, Oran 31, Blida 9, Tipaza 42, Boumerdès 35, Constantine 25, Sétif 19, Annaba 23, Tizi Ouzou 15, Béjaïa 6 |
| `priceUnit=UNIT&priceRangeMin=100000` | minimum price in DA. Prices shown in "millions" are compared correctly too. |
| `priceRangeMax=...` | maximum price. Assumed by symmetry, not tested. If a URL parameter seems ignored, set it once in the panel and read the URL back. |
| `superficie=150-null` | surface range, min-max. Use `null` for an open end. |

Example (verified): `/immobilier-location-local/1?regionIds=16&priceUnit=UNIT&superficie=150-null&priceRangeMin=100000`

**The site's price and surface filters drop listings that have no price or no surface.** Say so in your final report. If the user also wants those listings, run a second pass without that filter.

## Pages and cards
- About 13–16 real listings per page. The page count is in `.v-pagination` (for example `1|2|3|4|5|...|22`).
- Listing cards are `.o-announ-card`. The ones with class `…-reel` at the top are sponsored, ignore the filters and come from other categories: skip them. `extract.js` already does.
- The card text holds:
  - the price (`.price`), for example "55 مليون" = 55 millions centimes = 550 000 DA, "200 000 دج" = DA, "2 500 دج/م²" = per m², "1.20 مليار" = milliards centimes;
  - the surface ("280 m²");
  - "commune, wilayaCode";
  - the relative age;
  - the seller or agency name.
- A listing opens with just its id: `https://www.ouedkniss.com/annonce-d<ID>`. Use that as the link.
- Phone numbers and the description are only on the listing page, not on the cards.
- Images: `https://cdn<N>.ouedkniss.com/<size>/medias/...jpg`. `extract.js` stores them compactly as `N|path`. `…/store/default.png` is a placeholder: drop it.

## Getting the data onto disk
The rows live in the page (`window.okAcc`). The pane cannot write files. Read the rows back with `okDump(from, to)` in chunks of about 130, then write them with the Write tool to `<scratchpad>/<key>.txt`, one call per chunk. For later chunks, append with Bash (`cat >> file <<'EOF'`). Copy the lines exactly as returned. This is the token-heavy step, so keep the line format compact and don't add fields.

A full page load (`navigate`) wipes `window.okAcc`. **Dump each category before you navigate to the next one.** Clicking "next" inside `okRun` is a soft navigation and keeps the data.

## Previewing the HTML
- In the built-in pane, a `file://` page outside the project opens as a static snapshot with no JavaScript, and it looks empty.
- To test the page, serve the scratchpad over HTTP. Add a `.claude/launch.json` configuration that runs `/bin/sh -c "cd <scratchpad> && exec python3 -m http.server <port> --bind 127.0.0.1"` with `"autoPort": false`, then use `preview_start`.
- Running `python -m http.server` with the Downloads folder as its directory fails with `PermissionError` (macOS privacy), so serve from the scratchpad.
- Remove the temporary `launch.json` when you are done.
