"""Abu Dhabi's bus routes and stops from OpenStreetMap: data/routes.json, for the map's Bus layer (routes.js).

Weekly (geocode.yml; one Overpass request). Abu Dhabi's Integrated Transport Centre (ITC) once published a GTFS
timetable feed (Mobility Database mdb-1329), but its download link on DMT's server is dead (403/HTML since 2022),
so the routes come from OpenStreetMap's bus route relations instead: fewer than the real network (OpenStreetMap maps
only part of it), but real lines with their stops. When ITC's feed is reachable again, routes.py can read it as it
reads Dubai's RTA feed (set RTA_GTFS_URL) and replace this.

Writes the same shape as routes.py:
  {"fetched", "source", "feed": {}, "bus": {"routes": [{"ref", "name", "line"}], "stops": [[lat, lng, name, name_ar, [ref]]]},
   "marine": {"routes": [], "stations": []}}
Not saved when the answer has fewer routes than MIN_ROUTES (a broken reply must not empty the layer).
Usage: python3 collector/ad_routes.py [--from-file overpass.json]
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
from routes import encode  # noqa: E402
from transit import BBOX, OVERPASS, simplify  # noqa: E402

SOURCE = "OpenStreetMap contributors (ODbL), via the Overpass API: bus route relations"
QUERY = """[out:json][timeout:180];
relation["route"="bus"]({bbox});
out geom;
"""
MIN_ROUTES = 8
TOL_M = 15


def fetch():
    q = QUERY.format(bbox=",".join(str(v) for v in BBOX))
    return net.get_json(OVERPASS, data=urllib.parse.urlencode({"data": q}).encode(), method="POST",
                        timeout=200, source="routes")


def chain(ways):
    """The route's ways (lists of (lat, lng)) end to end in member order, each flipped to continue the last."""
    line = []
    for w in ways:
        if len(w) < 2:
            continue
        if not line:
            line = list(w)
            continue
        end = line[-1]
        d0 = (w[0][0] - end[0]) ** 2 + (w[0][1] - end[1]) ** 2
        d1 = (w[-1][0] - end[0]) ** 2 + (w[-1][1] - end[1]) ** 2
        if len(line) == len(ways[0]) and min(d0, d1) > 0:  # the first way may run backwards
            s0 = min((w[0][0] - line[0][0]) ** 2 + (w[0][1] - line[0][1]) ** 2,
                     (w[-1][0] - line[0][0]) ** 2 + (w[-1][1] - line[0][1]) ** 2)
            if s0 < min(d0, d1):
                line.reverse()
                end = line[-1]
                d0 = (w[0][0] - end[0]) ** 2 + (w[0][1] - end[1]) ** 2
                d1 = (w[-1][0] - end[0]) ** 2 + (w[-1][1] - end[1]) ** 2
        seg = w if d0 <= d1 else w[::-1]
        line += seg[1:] if seg[0] == line[-1] else seg
    return line


def build(raw, today=None):
    routes, stops = {}, {}
    for el in (raw or {}).get("elements") or []:
        if el.get("type") != "relation":
            continue
        t = el.get("tags") or {}
        ref = (t.get("ref") or t.get("name") or "").strip()
        if not ref:
            continue
        name = (t.get("name:en") or t.get("name") or "").strip()
        if name == ref:
            name = (t.get("from", "") + (" - " if t.get("from") and t.get("to") else "") + t.get("to", "")).strip()
        ways = [[(p["lat"], p["lon"]) for p in m.get("geometry") or []]
                for m in el.get("members") or [] if m.get("type") == "way" and not m.get("role")]
        line = chain(ways)
        if len(line) < 2:
            continue
        key = ref.lower()
        # One line per route number: a route mapped both ways keeps its longer direction.
        if key not in routes or len(line) > routes[key][1]:
            routes[key] = ({"ref": ref, "name": name, "line": encode(simplify(line, TOL_M))}, len(line))
        for m in el.get("members") or []:
            if m.get("type") == "node" and (m.get("role") or "").startswith(("stop", "platform")) and "lat" in m:
                k = (round(m["lat"], 5), round(m["lon"], 5))
                stops.setdefault(k, set()).add(ref)
    order = lambda r: (len(r), r)
    out_routes = sorted((r for r, _ in routes.values()), key=lambda r: order(r["ref"]))
    # Stop names aren't in the route reply (only the stops' positions): a plain label in both languages.
    out_stops = sorted([[la, lo, "Bus stop", "موقف حافلات", sorted(refs, key=order)] for (la, lo), refs in stops.items()])
    return {"fetched": (today or date.today()).isoformat(), "source": SOURCE, "feed": {},
            "bus": {"routes": out_routes, "stops": out_stops}, "marine": {"routes": [], "stations": []}, "via": "osm"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-file")
    a = ap.parse_args(argv)
    if a.from_file:
        with open(a.from_file, encoding="utf-8") as f:
            raw = json.load(f)
    else:
        try:
            raw = fetch()
        except Exception as e:  # noqa: BLE001
            net.log(f"Overpass not reachable ({e}); keeping the current file", "routes")
            return 0
    out = build(raw)
    n = len(out["bus"]["routes"])
    if n < MIN_ROUTES:
        net.log(f"only {n} bus routes (at least {MIN_ROUTES}); keeping the current file", "routes")
        return 1
    with open(os.path.join(store.DATA, "routes.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    net.log(f"{n} bus routes, {len(out['bus']['stops'])} stops", "routes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
