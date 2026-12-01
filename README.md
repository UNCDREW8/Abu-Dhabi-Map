# 🗺️ Abu Dhabi Real Estate Atlas

> **Abu Dhabi, district by district.** What a night costs in its hotels and holiday homes today, its buses and what is
> near each district, and, once Tawtheeq rent contracts are published, what tenants *actually pay*.

**👉 [uncdrew8.github.io/Abu-Dhabi-Map](https://uncdrew8.github.io/Abu-Dhabi-Map/)** · [بالعربية](https://uncdrew8.github.io/Abu-Dhabi-Map/?lang=ar)

The sister site of the [Dubai Real Estate Atlas](https://jamalxcode.github.io/dubai_map/), built on the same engine
in its own repository. Free, no ads, no account, no cookies: one static page, a few small data files, and a robot that
refreshes them every day.

---

## ✨ What it does

- **Every district on the map**: Abu Dhabi's official districts (Al Khalidiyah, Al Reem Island, Yas Island, Khalifa
  City, Mohammed Bin Zayed City…), each with its outline, in English and Arabic.
- **Hotels and holiday homes**: the typical price a night in each district, on the blue price scale, with every place
  as a dot: its price, the nights it was checked for, its Tripadvisor rating and links to book.
- **Buses**: bus routes and their stops; tap a stop for its buses.
- **Nearby**: every district labelled with its schools within 2 km, or how far the nearest beach, park or mall is.
- **Sale prices**: ADREC's official average sale price per m² in 15 districts, and in each district's card the rent its tenants pay in a year.
- **Peaks, 3D, Street, Over time**: the Dubai engine's ways to look at the city, on Abu Dhabi's prices.
- **English or Arabic**, right to left, light and dark, keyboard-friendly, from 320 px phones to wide screens.

### 🏠 Rents: not yet, and never made up

Abu Dhabi has no open per-district rent data: **Tawtheeq** contracts (Department of Municipalities and Transport) are
not published, ADREC's rental index needs a token, and SCAD publishes only a city-wide index. So the rent layer is
empty and the page says so. The rent check, the Rent view, yields and the rent history are all wired in and light up
the day a real source arrives.

---

## 🧭 Where the numbers come from

| Source | What it gives | Status |
|---|---|---|
| **[OpenStreetMap](https://www.openstreetmap.org/copyright)** (ODbL) | 236 districts across the emirate and their outlines, hotels, bus routes and stops, beaches, parks, malls, schools | ✅ Weekly |
| **[Xotelo](https://xotelo.com/)** (booking sites' rates on TripAdvisor) | Nightly prices for hotels and holiday homes, free, no key | ✅ Daily |
| **[Google Hotels via SerpApi](https://serpapi.com/)** (free plan) | Prices where Xotelo has none, and vacation rentals | ⏳ With a free key |
| **[ADREC market report](https://adrec.gov.ae/en/market_reports)** (H1 2026) | Official sale price per m² (15 districts) and yearly lease value (15 districts) | ✅ By hand, twice a year |
| **Tawtheeq** (DMT) | Every rent contract | ⛔ Not open data |
| **ADREC rental index** | Rent by area | ⛔ Token needed |

---

## 🛠️ Run it yourself

```sh
scripts/data-branch.sh load          # fetch the published data into ./data
python3 collector/ad_build.py        # rebuild the page files from the districts
python3 -m http.server 8080          # open http://localhost:8080
```

```sh
python3 -m unittest discover -s tests      # collectors, build, freshness rules, data checks
node --test tests/*.test.mjs               # page logic, label placement, translations
```

How a pull works: **[docs/DATA_PIPELINE.md](docs/DATA_PIPELINE.md)**. Keys and services:
**[docs/API_KEYS.md](docs/API_KEYS.md)**. Why things are the way they are: **[docs/DECISIONS.md](docs/DECISIONS.md)**.
The engine's own rules and history, from Dubai: **[docs/dubai/](docs/dubai/)**.
