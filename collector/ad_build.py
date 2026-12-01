"""Build the page's area files for Abu Dhabi: data/areas.json, latest.json, meta.json, changes.json, status.json.

Abu Dhabi's version of build.py. Every district from ad_districts.py (data/districts.json) becomes an area on the
map at its reference point. Rent and sale figures stay empty: Tawtheeq contracts are not published as open data,
and figures are never made up. When an open source arrives, its medians go into each area's `by_unit` here and the
page shows them on the same blue scale as Dubai's (see docs/DATA_PIPELINE.md).

Never publishes fewer areas than the last build by more than 30% (output.shrink_problem).
Usage: python3 collector/ad_build.py
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import output  # noqa: E402
import store  # noqa: E402

SOURCES = [
    {"name": "Tawtheeq rent contracts (Department of Municipalities and Transport)", "state": "off",
     "status": "off (not published as open data; a data-access request is the way in)", "last_ok_at": None},
    {"name": "ADREC rental index", "state": "off", "status": "off (needs an access token)", "last_ok_at": None},
    {"name": "OpenStreetMap districts and outlines", "state": "ok", "status": "in use", "last_ok_at": None},
    {"name": "ADREC market report H1 2026 (sale price per m², lease value by district)", "state": "ok", "status": "in use",
     "last_ok_at": None},
]


# ADREC's free half-yearly market report (adrec.gov.ae, "Market reports"): official figures from registered sales and
# Tawtheeq leases, read off its district maps by hand into data/adrec_report.csv (hand-kept, on main). Average sale
# price per m² (and the highest) for apartments and villas, and the total yearly lease value per district. Not rent per
# home: the report doesn't give one, and none is made up from it. Update the file when ADREC publishes the next report.
ADREC_FILE = os.path.join(store.DATA, "adrec_report.csv")
ADREC = {"report": "Abu Dhabi Real Estate Market Report H1 2026", "through": "2026-06-30",
         "url": "https://adrec.gov.ae/en/market_reports"}
SQFT_PER_SQM = 10.7639


def adrec_rows(path=ADREC_FILE):
    """{district label: {apt_sale, apt_max, villa_sale, villa_max (AED per m²), apt_lease, villa_lease (AED bn)}}."""
    try:
        with open(path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except OSError:
        return {}
    num = lambda v, k: round(float(v) * k) if v not in (None, "") else None
    out = {}
    for r in rows:
        x = {"apt_sale": num(r["apt_sale_k_sqm"], 1000), "apt_max": num(r["apt_sale_max_k_sqm"], 1000),
             "villa_sale": num(r["villa_sale_k_sqm"], 1000), "villa_max": num(r["villa_sale_max_k_sqm"], 1000),
             "apt_lease": float(r["apt_lease_bn"]) if r["apt_lease_bn"] else None,
             "villa_lease": float(r["villa_lease_bn"]) if r["villa_lease_bn"] else None}
        out[r["district"]] = {k: v for k, v in x.items() if v is not None}
    return out


def load(name, default=None):
    try:
        with open(os.path.join(store.DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def build(districts, now=None, adrec=None):
    now = now or datetime.now(timezone.utc)
    today = now.date().isoformat()
    report = adrec_rows() if adrec is None else adrec
    areas = []
    for d in districts:
        a = output.area(label=d["label"], lat=d["lat"], lng=d["lng"], dld_areas=[d["label"]], n=0, source="osm",
                        staff=("industrial" in d["label"].lower() or "military" in d["label"].lower()))
        x = report.get(d["label"])
        if x:
            a["adrec"] = {**x, **ADREC}
            per_sqm = x.get("apt_sale") or x.get("villa_sale")  # the map's one figure: apartments, else villas
            if per_sqm:
                a["sale_psf"] = round(per_sqm / SQFT_PER_SQM)
                a["source"], a["through"] = "adrec", ADREC["through"]
        areas.append(a)
    stamp = now.isoformat(timespec="seconds")
    src = [dict(s) for s in SOURCES]
    src[2]["last_ok_at"] = stamp
    meta = {"mode": "aggregate", "generated_at": stamp, "backup": None, "contracts_last_12m": 0, "mapped_last_12m": 0,
            "n_areas": len(areas), "newest_start_date": None, "data_through": None, "unmatched_areas": [],
            "sources": src, "property_types": [{"key": "homes", "label": "Homes (flats, studios, villas)", "n": 0}],
            "source": "Districts: OpenStreetMap contributors (ODbL). No rent figures: Tawtheeq is not open data."}
    return {
        "areas.json": {"generated_at": stamp, "from": None, "to": today, "type": "homes", "areas": areas},
        "latest.json": {"generated_at": stamp, "mode": "aggregate", "rows": []},
        "meta.json": meta,
        "changes.json": {"generated_at": stamp, "through": None, "previous": None, "moved": [], "unconfirmed": [],
                         "new_areas": [], "gone_areas": [], "up": 0, "down": 0},
        "status.json": {"generated_at": stamp, "through": None, "backup": None,
                        "totals": {"contracts": 0, "areas": len(areas), "figures": 0, "areas_on_map": len(areas),
                                   "contracts_on_map": 0},
                        "sources": {}, "left_out": {"no_median": [], "staff_areas": sum(a["staff"] for a in areas)},
                        "pending": {"unplaced": [], "unconfirmed": [], "sources_differ": 0}},
    }


def main():
    d = load("districts.json")
    if not d or not d.get("districts"):
        print("no data/districts.json: run collector/ad_districts.py first", file=sys.stderr)
        return 1
    files = build(d["districts"])
    problem = output.shrink_problem(load("meta.json"), files["meta.json"])
    if problem:
        print(f"not published: {problem}", file=sys.stderr)
        return 1
    for name, obj in files.items():
        with open(os.path.join(store.DATA, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(files['areas.json']['areas'])} areas written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
