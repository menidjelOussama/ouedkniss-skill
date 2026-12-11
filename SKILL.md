---
name: ouedkniss
description: Searches Ouedkniss.com (the Algerian classifieds site) for real-estate listings that match the user's criteria, collects them, cleans the prices and surfaces, and delivers one self-contained HTML page with photos, filters, sorting, follow-up checkboxes (contacté, a répondu, favori, visité, écarté), notes and CSV export. Use this skill whenever the user says "ouedkniss", "wedkniss", "ويد كنيس", "واد كنيس", "webknees" or similar, or asks to find, list or compare locaux, bureaux, appartements, villas, terrains or hangars à louer / à vendre in Algeria (Alger, Oran, Blida…) with a budget or surface, even if they don't name the site or ask for HTML.
---

# Ouedkniss: listing search → tracking page

The user (who runs a training business in Algeria) wants to say "ouedkniss", answer a few questions, and get an HTML file they can filter and use to track who they contacted. Your job: ask, search, clean, deliver.

Bundled files (paths relative to this skill's folder):
- `references/site-notes.md`: how the site behaves (URLs, filter parameters, viewport trap, timeouts). **Read it before you open the browser.**
- `scripts/extract.js`: page-side extractor (`okRun`, `okDump`).
- `scripts/build.py`: turns the extracted lines into the final HTML (`assets/template.html`).

## 1. Ask for the criteria first

Before any browsing, ask in one `AskUserQuestion` round (up to 4 questions). Skip anything the user already said. Ask about:
- **Transaction and type:** location or vente; local commercial / bureau, appartement, villa, terrain, hangar…
- **Wilaya(s), and communes if they care.**
- **Price:**
  - Min and/or max, and the period (per month for rentals).
  - Prices in Algeria are often spoken in **millions de centimes**: "10 ملايين" = 100 000 DA. State the DA figure back so the unit can't be misread.
  - Check "au moins" against "au maximum": the user once said "at least" for what sounded like a budget, so confirm which one they mean.
- **Surface** min and/or max.

If something is still unclear after that (for example "bureaux" when the site has no such category), say how you'll handle it in one line rather than asking again. Name the output file `recherche-<type>-<wilaya>.html` inside the current project folder, in a `recherche-ouedkniss/` subfolder, unless the user names a place.

Then start right away. The user expects you to work through the search without checking in at every page.

## 2. Collect

1. **Set up the browser** as in `references/site-notes.md`. In the built-in pane, set the viewport to at least 1400×900 first.
2. **Build the results URL** from the slug and filter parameters there:
   - Use the site's own price and surface filters, so you page through dozens of pages rather than hundreds.
   - If you are unsure of a slug or parameter, set it once through the site's "تخصيص" panel and read the URL back.
3. **Load the extractor.** Read `scripts/extract.js` and run its whole text once with the javascript tool.
4. **Collect page by page.** Call `await window.okRun('<Type label>', 5)` repeatedly until it returns `done: true`. Give a one-line progress update now and then (for example "page 12/22, 150 annonces").
5. **Dump to disk before moving on.**
   - Dump the rows with `window.okDump(from, to)` in chunks of about 130.
   - Write them to `<scratchpad>/<key>.txt`: Write for the first chunk, `cat >> … <<'EOF'` for the rest.
   - Copy the lines exactly.
   - Do this before you navigate to another category: a full navigation wipes the in-page data.
6. **Repeat for each extra category.** `okDump` emits `TYPE=` lines, so several types can share one file.

Why page-side extraction and manual dumping: the browser can't write files, and calling the site's API directly was blocked as unauthorized. Reading what the page shows is the accepted path.

## 3. Build

```bash
python3 -I <skill>/scripts/build.py <scratchpad>/<key>.txt <project>/recherche-ouedkniss/<file>.html \
  --title "Locaux à louer – Alger" --key locaux-alger --type "Local / bureau" \
  --min-price 100000 --min-surface 150 \
  --criteria "Wilaya : Alger (16)" --criteria "Loyer ≥ 100 000 DA/mois" --criteria "Surface ≥ 150 m²"
```

What the script does:
- **Prices:** normalizes them to DA ("55M" → 550 000; per m² × surface; milliards).
- **Criteria:** applies min/max, and removes duplicates.
- **Flags "À vérifier"** instead of dropping a listing when:
  - the price is odd, per m², very high or missing;
  - the surface is missing.
- **Communes:** maps Arabic names to French where it knows them.
- **Output:** embeds everything in the template.
  - It prints `lues / gardées / à vérifier`.
  - It also writes `<key>.json` next to the input, so the page can be rebuilt without browsing again.

`--key` names the browser storage for the checkboxes and notes. Reuse the same key when you refresh a search, so the user's ticks and notes survive.

## 4. Check, then report

- **Check the page:**
  - Serve it over HTTP in the preview (see site-notes: `file://` shows a dead snapshot).
  - Check that cards and images appear and that a filter works.
  - Tick a box, reload, and confirm the tick persisted. Then clear that test state with `localStorage.removeItem('ouedkniss-suivi-<key>')`.
- **Spot-check one listing** on `annonce-d<ID>`: price, surface and commune should match.
- **Clean up:**
  - Stop the preview server and remove any temporary `launch.json`.
  - Reset the viewport.
  - Close the tabs you opened.
- **Report** in the user's language. If they wrote in Arabic or Darija, answer in French or English. Be brief and serious, and include:
  - a link to the file and the number of listings;
  - what is flagged "À vérifier" and why;
  - the limits:
    - listings without a price or surface are dropped by the site filter;
    - phone numbers are only on each listing page;
    - photos are loaded from Ouedkniss;
    - any category substitution (for example, bureaux are listed under Local).

## Scope

The template is built for property listings (price, surface, price/m²). For cars or other categories, collect the same way, but tell the user that the surface and price/m² columns won't apply. Adapt `build.py` only if they want that category often.
