"""Abu Dhabi's districts and their outlines, from OpenStreetMap: data/districts.json and data/outlines.json.

Weekly (geocode.yml, with the other OpenStreetMap jobs; one Overpass request). The whole emirate's official districts are
mapped in OpenStreetMap as administrative boundaries at admin_level 8 (Al Khalidiyah, Al Reem Island, Khalifa City,
Yas Island…), with their Arabic names. Each becomes an area on the map: its name, Arabic name, a reference point
inside it and its size, and a simplified outline (about 40 m) for the shading. This is Abu Dhabi's version of Dubai's
Dubai Municipality communities (dm_communities.py): there is no open download of DMT's district file.

Not saved when the answer is much smaller than the last one (a broken Overpass reply must not empty the map).
Usage: python3 collector/ad_districts.py [--from-file overpass.json] [--save-raw raw.json]
"""
import argparse
import json
import os
import sys
import urllib.parse
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402
import store  # noqa: E402
from dm_communities import ring_area_centroid, point_in_polygon, simplify  # noqa: E402
from transit import BBOX, OVERPASS  # noqa: E402

SOURCE = "OpenStreetMap contributors (ODbL), via the Overpass API"
QUERY = """[out:json][timeout:240];
area["ISO3166-2"="AE-AZ"]["admin_level"="4"]->.emirate;
relation(area.emirate)["boundary"="administrative"]["admin_level"="8"];
out geom;
"""
MIN_DISTRICTS = 150  # the emirate has about 240 (85 in the city, 60 around Al Ain, 67 in Al Dhafra)
KM2 = 111.32 * 111.32  # square degrees to km² before the latitude correction


def fetch():
    q = QUERY.format(bbox=",".join(str(v) for v in BBOX))
    return net.get_json(OVERPASS, data=urllib.parse.urlencode({"data": q}).encode(), method="POST",
                        timeout=260, source="districts")


def join_ways(ways):
    """Join a relation's outer ways (lists of (lng, lat)) into closed rings, end to end, flipping as needed."""
    left = [list(w) for w in ways if len(w) >= 2]
    rings = []
    while left:
        ring = left.pop(0)
        grew = True
        while ring[0] != ring[-1] and grew:
            grew = False
            for i, w in enumerate(left):
                if w[0] == ring[-1]:
                    ring += w[1:]
                elif w[-1] == ring[-1]:
                    ring += w[-2::-1]
                elif w[-1] == ring[0]:
                    ring = w[:-1] + ring
                elif w[0] == ring[0]:
                    ring = w[:0:-1] + ring
                else:
                    continue
                left.pop(i)
                grew = True
                break
        if ring[0] == ring[-1] and len(ring) >= 4:
            rings.append(ring[:-1])
    return rings


# Districts OpenStreetMap names only in Arabic: their usual English names (area names are English; links are made from them).
ENGLISH = {"جزيرة مروح": "Marawah Island"}


def name_of(tags, osm_id=None):
    """English name; an Arabic-only name gets its known English one, else the OSM id beside it (so its link is not empty)."""
    name = (tags.get("name:en") or tags.get("int_name") or tags.get("name") or "").strip()
    if name and not any("a" <= c.lower() <= "z" for c in name):
        name = ENGLISH.get(name) or f"{name} ({osm_id})"
    return name


def name_ar_of(tags):
    ar = (tags.get("name:ar") or "").strip()
    name = (tags.get("name") or "").strip()
    return ar or (name if name and not any("a" <= c.lower() <= "z" for c in name) else "")


def build(raw, today=None):
    """Overpass relations -> (districts, outlines). Districts: [{label, name_ar, lat, lng, km2, osm}]."""
    districts, outlines, seen = [], [], set()
    for el in (raw or {}).get("elements") or []:
        if el.get("type") != "relation":
            continue
        t = el.get("tags") or {}
        label = name_of(t, el.get("id"))
        if not label:
            continue
        ways = [[(p["lon"], p["lat"]) for p in m.get("geometry") or []]
                for m in el.get("members") or [] if m.get("type") == "way" and m.get("role") in ("outer", "")]
        rings = join_ways(ways)
        if not rings:
            continue
        if label in seen:  # two districts share a name (Rabdan): keep them apart
            label = f"{label} ({el['id']})"
        seen.add(label)
        lng, lat = point_in_polygon(rings)
        if not (BBOX[0] <= lat <= BBOX[2] and BBOX[1] <= lng <= BBOX[3]):
            continue  # its reference point outside the emirate's box: a mapping error, not a district
        area = sum(abs(ring_area_centroid(r)[0]) for r in rings) * KM2 * abs(__import__("math").cos(lat * 3.14159265 / 180))
        districts.append({"label": label, "name_ar": name_ar_of(t), "lat": round(lat, 5),
                          "lng": round(lng, 5), "km2": round(area, 2), "osm": el["id"]})
        rs = [[[round(x, 4), round(y, 4)] for x, y in simplify(r)] for r in rings]
        rs = [r for r in rs if len(r) >= 3]
        if rs:
            outlines.append({"label": label, "rings": rs})
    districts.sort(key=lambda d: d["label"])
    outlines.sort(key=lambda o: o["label"])
    fetched = (today or date.today()).isoformat()
    return ({"fetched": fetched, "source": SOURCE, "districts": districts},
            {"fetched": fetched, "source": SOURCE, "areas": outlines})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-file", help="an Overpass JSON response saved earlier (tests, offline runs)")
    ap.add_argument("--save-raw", help="also save the Overpass response here")
    a = ap.parse_args(argv)
    if a.from_file:
        with open(a.from_file, encoding="utf-8") as f:
            raw = json.load(f)
    else:
        try:
            raw = fetch()
        except Exception as e:  # noqa: BLE001
            net.log(f"Overpass not reachable ({e}); keeping the current files", "districts")
            return 0
    if a.save_raw:
        with open(a.save_raw, "w", encoding="utf-8") as f:
            json.dump(raw, f)
    districts, outlines = build(raw)
    n = len(districts["districts"])
    if n < MIN_DISTRICTS:
        net.log(f"only {n} districts (expected {MIN_DISTRICTS}+); keeping the current files", "districts")
        return 1
    for name, obj in (("districts.json", districts), ("outlines.json", outlines)):
        with open(os.path.join(store.DATA, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    net.log(f"{n} districts, {len(outlines['areas'])} outlines", "districts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
