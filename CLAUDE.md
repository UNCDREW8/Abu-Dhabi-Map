# CLAUDE.md

Guidance for Claude Code sessions in this repository.

## Overview

Abu Dhabi Real Estate Atlas (https://uncdrew8.github.io/Abu-Dhabi-Map/, repo `UNCDREW8/Abu-Dhabi-Map`) maps Abu Dhabi district by district: what a night costs in its hotels and holiday homes, its buses and what is near each district, and, once Tawtheeq rent contracts are open data, what tenants actually pay. It is a copy of the Dubai Real Estate Atlas engine (`jamalxcode/dubai_map`, 1 Dec 2026) in its own, separate repo. Python collectors run in GitHub Actions and publish small JSON files; the site is a static page (no build step) in English and Arabic.

Read before changing behaviour:
- `docs/DATA_PIPELINE.md`: how a pull fetches, builds, checks, saves and deploys the data, and where rent figures will plug in.
- `docs/API_KEYS.md`: every outside service and key, and why there is no rent source yet.
- `docs/DECISIONS.md`: why things are the way they are (numbered passes); add a pass for each piece of work.
- `docs/CONVERSATION.md`: the owner's requests, in order, and the open items.
- `docs/dubai/`: the Dubai engine's own rules and history (`BUSINESS_RULES.md`, `INTERFACE_RULES.md`, `LESSONS_LEARNED.md`, `DESIGN_GOALS.md`). The page and its rules are the same here; the data sources are not.

## Commands

```sh
scripts/data-branch.sh load                      # copy the published data (data branch) into ./data first
python3 -m unittest discover -s tests            # collectors, build, freshness rules, share pages, data checks
node --test tests/*.test.mjs                     # page wiring, rent-check logic, label placement, translations
node tests/ui-check.mjs                          # Chromium + axe: needs `npm i --no-save playwright axe-core` and loaded data
python3 collector/ad_districts.py                # districts and outlines (OpenStreetMap; OVERPASS_URL for a mirror)
python3 collector/ad_build.py                    # rebuild the page files from data/districts.json
python3 -m http.server 8080                      # view locally
```

Standard-library Python only (3.12 in CI). Node 22 for tests.

## Layout

- `collector/`: `ad_districts.py` (districts and outlines: OpenStreetMap `admin_level=8` inside the emirate, about 240, weekly), `ad_build.py` (the page's area files; rent empty until a source exists), `ad_routes.py` (bus routes and stops from OpenStreetMap, weekly; ITC's GTFS feed is offline), `hotels.py` (places to stay from OpenStreetMap, weekly), `hotel_prices.py` and `holiday_homes.py` (nightly prices from Xotelo, free, no key: the city, Al Ain and UAE lists, kept inside the districts; Xotelo-only hotels become places of their own, shown once priced), `serp_stays.py` (Google Hotels via SerpApi, optional key), `stay_history.py` (a daily snapshot of each district's price a night, never deleted), `fx.py` (exchange rates), `lifestyle.py` (what's near each district); shared `net.py`, `state.py`, `store.py`, `output.py`, `history.py`, `transit.py` (the search box `BBOX`, the whole emirate, `OVERPASS` and `simplify`; its Metro reader is unused: Abu Dhabi has no metro), `routes.py` (GTFS reader, kept for when ITC's feed returns), `dm_communities.py` (geometry helpers).
- `scripts/`, `status/`, `assets/`, `index.html`: as in the Dubai engine (see `docs/dubai/` and the comments in each file). `data/adrec_report.csv` is hand-kept (ADREC's half-yearly report: sale price per m², lease value by district; see docs/DATA_PIPELINE.md). The page has a Nearby view (`metric=near`, `NEARK`) on lifestyle.json for every district. `atlas.js` sets `window.NO_RENT` when no area has a rent median: the map opens on Hotels, a note says why, Yield and "Guess the rent" are hidden.
- Workflows: `daily-ejari.yml` (the daily pull; the name is kept from Dubai: fx, `ad_build.py`, then the `stays` job prices hotels and holiday homes), `geocode.yml` (weekly OpenStreetMap refresh), `hotels-check.yml`, `pages.yml` (deploy), `tests.yml`, `freshness.yml` (every 6 h; no data-age alarm while there are no contracts), `branches.yml`.

## Rules that bite

- **Generated data lives on the `data` branch**, never on `main`. Load it to run anything; the save step only adds and updates files.
- **Never publish a smaller catalog** than the last (30% guard in `output.py`); keep that safety.
- **Pushing to `main` deploys** the live site (and runs Tests). Work on a branch, run all three test suites, then merge.
- **Someone else may edit `index.html` in parallel**: fetch `origin/main` before editing and merge, don't overwrite.
- Asset links carry `?v=__BUILD__`; deploy replaces it. Keep the placeholder on new asset links.
- **Every visible string goes through `T()`** (`assets/app/i18n.js`) with an Arabic entry; fixed markup text gets a `data-t` key. `tests/i18n.test.mjs` fails on a missing key. Area names stay in English (Tawtheeq names, what search matches); home types are stored in English and shown with `T.unit()`.
- CSS uses logical properties (`margin-inline-end`, `inset-inline-start`, `text-align:start`) so Arabic mirrors; the map container stays left to right.
- The base map is MapLibre vector tiles (OpenFreeMap) under Leaflet, loaded after the data; `NAME_FIELD` in `atlas.js` sets the language of its names. The classic OSM raster is the fallback; keep both paths working. Tests serve a local stub style, never the real service.
- Area breakdowns link out to Google (Maps URLs, no key) and show Wikimedia Commons photos with author and licence. Never copy or embed images from Google Images; tests stub Commons.
- At 1100 px and up the map fills the window and the side panel floats over it, slightly see-through (panel.css): anything that asks what is on screen uses the open part (`viewBounds`, `visCenter`, `framePad`, `coverX` in atlas.js), and new map overlays sit beside the panel (`--paneW`).
- At 860 px and below an area's breakdown is a bottom sheet: the Leaflet pop-up stays open but hidden (CSS) and its content is moved into `.areaSheet`; code that reads pop-up content must also work there (`.leaflet-popup-content` class is kept on the sheet body). Test narrow screens at 320 and 344 px.
- Each build keeps a snapshot of every area's medians per publication (`collector/history.py`, `data/history/`), never deleted: it is the only rent history we have. The same goes for hotel and holiday home prices (`collector/stay_history.py`, `data/stay_history.json`, one entry a day). Jumps over 40% are marked unconfirmed, never hidden. Areas named "Industrial" or "Military" are `staff` (left out of comparisons).
- Figures from fewer than 10 contracts are marked thin (`THIN` in atlas.js), never hidden from the map. District outlines come from `data/outlines.json` (`ad_districts.py`); the map must work without them.
- When a change adds a data field or file, run a rebuild ("Place unplaced areas", or the daily pull) right after merging, then rerun Tests: CI tests the live data branch.
- Label rules go in `labels.js` (no DOM) with a test in `tests/labels.test.mjs`; no two labels may overlap, and no label may sit on a map control: one with nowhere to go is merged or hidden (`hidden: true`, not drawn); a group of more than 8 areas shows its busiest area's own figure (`lead`), never a many-area average.
- Colours: the "golden note" palette (oxblood, ivory, gold leaf, espresso, warm gray) for text and surfaces, the six-step blue scale (`--b1`…`--b6`) for prices only, and every price label (single or group) takes its colour only from that scale; each label's price shows in its frame: a thick border in its band's blue and a light tint of it, with plain espresso figures (the owner's choice, 20 Nov; no coloured badge behind the number), the card half see-through (24 Nov; 72% in dark mode, full strength on hover or when open), dashed for thin figures, a stacked frame for groups; price labels stay light cards in dark mode too, so frames match the key. The Hotels view counts places until hotel prices exist: then its frames are oxblood and its outlines gold leaf; with prices (`hotel_prices.json`) it is a price view on the blue scale like any other; the Holiday homes view is always a price view, its dots espresso ringed in gold leaf. Hotel dots stay gold leaf (`#C9A227`, never the Tram's `#B8901F`). Warm gray and gold leaf are too light for small text on ivory; use `--muted` and `--gold-ink`.
- The price key runs from the 5th to the 95th percentile of what is shown (`scaleFor`); extremes keep the end colours; the legend writes a value at each step edge.
- One control per job: the page language switch, the **Home** picker (`#home`, backed by hidden `#unit` and `TYPE`), the map's view bar (backed by hidden `#metric`), the rent check as the area search (it has no home field: it reads `#home`, sets it with `window.setMapHome`, and re-checks on the `atlas:home` event); `#search` above the table filters the table only. Don't add a second control for the same thing; the one exception, approved by the owner on 20 Nov, is the map's budget slider (fun.js), which mirrors the Max box both ways, so they never disagree. One "Near" picker (`#walk`: places nearby; Metro and Tram walks only where a city has them); the exact Min/Max boxes sit folded under the budget heading.
- Label boxes are measured from a hidden label (`labelBox`); keep new label styles inside `.rl` so the measurement stays right.
- Keep the GoatCounter snippet in `index.html` (endpoint `https://salacompany.goatcounter.com/count`, shared with Flattery). Count features only, nothing personal (`countUse` in atlas.js, `count` in companion.js: feature names and at most the choice made).
- **The status page's "Needs you" lists every unresolved problem a person can fix, with what to do** (`needs()` in `assets/app/status.js`). When you add a check, source or failure the robot can't resolve by itself, add it there (and to the browser check). Things the site works without (SerpApi or Google keys, a booking partner, old branches) go in the folded "Optional extras" list (`extra()`), never in "Needs you" (the owner's request, 30 Nov).
- Don't guess coordinates: districts and places come from OpenStreetMap results that pass the checks.
- **No rent figure is ever made up.** Until an open source (or DMT/ADREC permission) exists the rent layer stays empty and the page says so (`NO_RENT`). No VPN, no CAPTCHA workarounds, no listing portals.
- **This is its own repo, separate from the Dubai one** (`jamalxcode/dubai_map`): never push, branch or open pull requests there for Abu Dhabi work. Engine improvements are copied across by hand.
- Secrets only in GitHub Secrets. Keep the owner's name, email and support case details out of the repo; write "the owner".
- Shown times are Kuwait time.
- Branch deletion is not allowed from sessions; list stale branches in `docs/CONVERSATION.md` for the owner.
