# Decisions (Abu Dhabi)

Why things are the way they are, one numbered pass per piece of work. The Dubai engine's own passes (1 to 105) are in
`dubai/DECISIONS.md`.

## Pass 1 (1 Dec 2026): Abu Dhabi on the current Dubai engine

- **Rebuilt from the current Dubai repo** (`jamalxcode/dubai_map` at "Docs: log the save request"). The earlier Abu
  Dhabi build (25–30 Nov) existed only as a preview artifact on an older engine (GSAP and Lenis, no Street, no time
  slider) and its collectors were lost; its data (79 areas, 116 hotels, 11 bus routes, lifestyle counts) was recovered
  from the preview and used as the starting point.
- **Districts are OpenStreetMap's `admin_level=8` boundaries** (`ad_districts.py`), about 95 with Arabic names, every
  one with an outline. The old list mixed suburbs and neighbourhoods (79 areas, 51 outlines).
- **No rent figures, none made up.** The page opens on Hotels when no area has a rent median, says why in one note, and
  drops the Yield view and "Guess the rent". Everything else (rent check, Rent view, history) is kept, ready for data.
- **Hotel prices from Xotelo** with Abu Dhabi's location key `g294013`; the list-size floor is 200 (Abu Dhabi lists
  about 470 places, Dubai over 2,600).
- **Buses from OpenStreetMap** (`ad_routes.py`) because ITC's GTFS feed is offline; no Boats button (no data).
- **No Metro or Tram** (Abu Dhabi has none): `transit.py` stays only for its shared helpers (`BBOX`, `simplify`).
- **Removed** Dubai's rent sources and their tests: Ejari via Dubai Pulse, DLD, Dubai Data, the cross-checks,
  Continental Club, Dubai Municipality points, DET hotel figures, and the transit, routes and hotel-history check
  workflows. They stay in the Dubai repo.
- **Fees in "Rent or buy"**: DMT's registration fee is 2% (Dubai's DLD is 4%).
- **Names**: Ejari → Tawtheeq, DLD → DMT (Department of Municipalities and Transport), RTA → ITC, Dubai → Abu Dhabi, in
  English and Arabic. Dubai's own source names (Dubai Data, Dubai Pulse) and the `Asia/Dubai` time zone (the same UAE
  time) are unchanged.
- **Repo and site**: `UNCDREW8/Abu-Dhabi-Map`, `https://uncdrew8.github.io/Abu-Dhabi-Map/`, the owner's existing repo (the notes said `abudhabi_map`; that repo was never made).

## Pass 2 (1 Dec 2026): more of the map, for free

- **The whole emirate**: districts now come from inside the emirate's own OpenStreetMap boundary (`AE-AZ`), about 240
  of them (Al Ain and Al Dhafra included), and every collector's box is the emirate. The map still opens on the city.
- **Xotelo's own places**: Xotelo lists about 400 Abu Dhabi city places with a map point, OpenStreetMap about 225, and
  only about 80 are in both. Xotelo's other hotel-type places become places of their own (`extra` in
  `hotel_prices.json`), priced like the rest. The map shows one only once it has a price: an unpriced one would be
  drawn as "not listed on booking sites", which it is not. Only hotel types count (hotels, resorts, inns, hotel
  apartments); rooms in shared flats and bed spaces that Xotelo files as "small hotels" are left out by name
  (`ROOM_LISTING`), since they would drag a district's typical hotel night down.
- **Three Xotelo lists** (city, Al Ain, UAE-wide for Al Dhafra), deduplicated and kept inside the district outlines.
- **Not used**: ADREC's interactive map (`gis.adres.ae`) shows rent and sale figures by district, but its data is not
  open data: reading it needs ADREC's permission, as Dubai's DLD service did. The way in stays the owner's
  data-access request. ITC's bus timetable feed is still offline.
- **ADREC's free market report** (H1 2026, read 1 Dec): official sale prices per m² for 15 districts and lease value for
  15, entered by hand in `data/adrec_report.csv`. The Sale price view opens on per sq ft (`SALE_PSF_ONLY`), and cards
  show the figures with a link to the report. Lease value is not turned into a rent per home: the report doesn't give
  one, and dividing by a guessed number of homes would be a made-up figure.
- **Nearby view**: every district labelled with its schools within 2 km, or the distance to the nearest beach, park or
  mall (lifestyle.json), switched in the key. Plain oxblood cards like counted hotels, since the blue scale is for prices.
- **Weight 1** for figures with no contracts behind them (Nearby, ADREC per m²): never drawn as thin, never zero.
