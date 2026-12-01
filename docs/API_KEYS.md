# Outside services and keys (Abu Dhabi)

| Service | What for | Key | Cost |
|---|---|---|---|
| OpenStreetMap (Overpass API) | Districts, outlines, buses, hotels, what's nearby | none | free (ODbL; credit shown on the map) |
| OpenFreeMap | The base map's vector tiles | none | free |
| Xotelo | Hotel and holiday home prices a night | none | free |
| Frankfurter (ECB) | Exchange rates for the currency switch | none | free |
| SerpApi (Google Hotels) | Extra prices and vacation rentals | `SERPAPI_KEY` secret, optional | free plan, 250 searches a month (the robot uses at most 240) |
| Google Maps Embed | Street View photos in cards | `GOOGLE_MAPS_EMBED_KEY` secret, optional | free tier; see the Dubai guide in `dubai/API_KEYS.md` |
| GoatCounter | Feature counts, nothing personal | none | free (shared dashboard) |

Keys go only in the repository's GitHub Secrets (Settings → Secrets and variables → Actions), never in the code.

## Rent data: no key exists yet

- **Tawtheeq** (the rent contract registry of the Department of Municipalities and Transport) is not published as open data.
- **ADREC's rental index** needs an access token.
- **SCAD** publishes only a city- or region-wide index, not AED by district.
- **bayanat.ae / data.abudhabi** have no per-district rent dataset.

The way in is a data-access request to ADREC/DMT. When access comes with a key, add it here and as a secret.
