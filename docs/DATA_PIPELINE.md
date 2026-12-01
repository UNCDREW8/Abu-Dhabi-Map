# Data pipeline (Abu Dhabi)

How the robot fetches, builds, checks, saves and deploys the data. Keep this in step with the workflows and collectors.

## Where things live

- **`main`**: the code. Pushing to `main` deploys the site.
- **`data` branch**: every generated file (`scripts/data-branch.sh load` copies it into `./data`; `save` commits back).

## The daily pull (`.github/workflows/daily-ejari.yml`, three times a day)

The file name is kept from the Dubai engine because other files link to it.

1. `collector/fx.py`: exchange rates for the currency switch (ECB via Frankfurter, no key).
2. `collector/ad_build.py`: one area per district from `data/districts.json`, written as `areas.json`, `latest.json`,
   `meta.json`, `changes.json` and `status.json`. **Rent and sale figures are empty**: Tawtheeq contracts are not open
   data, and figures are never made up. It refuses to publish 30% fewer areas than the last build.
3. `tests/test_data.py` checks the files; `scripts/run_log.py` logs the run; the data branch is saved; the site deploys
   if anything changed.
4. The `stays` job prices places to stay and deploys again:
   - `collector/hotel_prices.py`: Xotelo (TripAdvisor's booking rates), free, no key. Once a day it reads three lists,
     Abu Dhabi city (`g294013`), Al Ain (`g298061`) and the UAE (`g294012`, the only one with Al Dhafra's places), and keeps
     the places inside the emirate's district outlines. Places that match one of OpenStreetMap's are priced as that place;
     Xotelo's other hotel-type places become places of their own (`extra`), shown on the map once they have a price.
   - `collector/holiday_homes.py`: the same list's holiday homes and serviced apartments.
   - `collector/serp_stays.py`: Google Hotels through SerpApi, only with `SERPAPI_KEY` (optional).
   - `collector/stay_history.py`: one snapshot a day of each district's median price a night, never deleted.

## The weekly refresh (`.github/workflows/geocode.yml`, Sundays)

All from OpenStreetMap through the Overpass API. Each step keeps its current file if Overpass fails or the answer
looks broken.

| Collector | Writes | Notes |
|---|---|---|
| `ad_districts.py` | `districts.json`, `outlines.json` | The emirate's districts are OSM boundaries at `admin_level=8` inside the emirate's own boundary (`ISO3166-2=AE-AZ`): about 240 (85 in the city, 60 around Al Ain, 67 in Al Dhafra), with Arabic names. At least 150, or nothing is saved. |
| `ad_routes.py` | `routes.json` | Bus route relations and their stops. ITC's own GTFS feed (Mobility Database `mdb-1329`) is offline (403), so OSM it is: fewer routes than the real network. |
| `hotels.py` | `hotels.json` | Hotels, hotel apartments, hostels, guest houses inside a district outline. At least 80. |
| `lifestyle.py` | `lifestyle.json` | Nearest beach, golf course, park and mall, and schools within 2 km, per district. |

The search box for all of them is `BBOX` in `collector/transit.py`: the whole emirate (22.60–24.95 N, 51.50–56.05 E).
The box also touches Dubai and Oman, so places are kept only inside a district outline.

Overpass is often busy (502/504). Set `OVERPASS_URL` to a mirror (for example `https://overpass.private.coffee/api/interpreter`)
to run a collector by hand.

## ADREC's market report (by hand, twice a year)

ADREC publishes a free market report every half year (adrec.gov.ae → Market reports). Its district maps give the
average and highest sale price per m² for apartments and villas (about 15 districts) and the yearly lease value per
district (about 15). These are copied by hand into `data/adrec_report.csv` (hand-kept, on `main`), and
`ad_build.py` puts them on the map: the Sale price view (per sq ft: apartments, else villas) and a box in each
district's card. The report gives no rent per home, so none is shown. When a new report comes out, update the
CSV and `ADREC` (report name and date) in `ad_build.py`.

## When rent figures become available

The page already handles them: put medians into each area's `by_unit` (and `median`, `n`) in `ad_build.py`, and the
Rent view, the rent check, Yield (with sale prices), the history and the area pages light up as in Dubai. The
"No rent figures for Abu Dhabi yet" note disappears by itself (`NO_RENT` in `atlas.js`).
