"""Sanity checks on the data files actually committed, so a bad source update can't silently break the map."""
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
# The Abu Dhabi emirate (collector/transit.py BBOX); a point outside it is a mistake.
LAT, LNG = (22.60, 24.95), (51.50, 56.05)


def in_abu_dhabi(lat, lng):
    return LAT[0] <= lat <= LAT[1] and LNG[0] <= lng <= LNG[1]


def need(name):
    """The published data lives on the data branch: load it with scripts/data-branch.sh load.
    Locally a missing file skips these checks; in CI (where it is always loaded) it fails."""
    if not os.path.exists(os.path.join(DATA, name)):
        msg = f"data/{name} missing: run scripts/data-branch.sh load first"
        if os.environ.get("CI"):
            raise AssertionError(msg)
        raise unittest.SkipTest(msg)


def load(name):
    need(name)
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


class PublishedDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta, cls.areas = load("meta.json"), load("areas.json")["areas"]
        cls.latest = load("latest.json")

    def test_meta_is_complete(self):
        self.assertIn(self.meta["mode"], ("aggregate", "contracts"))
        for k in ("generated_at", "contracts_last_12m", "mapped_last_12m", "source", "sources", "n_areas"):
            self.assertIn(k, self.meta)
        self.assertLessEqual(self.meta["mapped_last_12m"], self.meta["contracts_last_12m"])
        self.assertEqual(self.meta["n_areas"], len(self.areas))
        if self.meta["contracts_last_12m"]:  # once rent figures exist, the page needs their date for the stale warning
            through = self.meta.get("data_through") or self.meta.get("newest_start_date")
            self.assertRegex(through or "", r"^\d{4}-\d{2}-\d{2}$")

    def test_counts_add_up(self):
        self.assertEqual(sum(a["n"] for a in self.areas), self.meta["contracts_last_12m"])
        self.assertEqual(sum(a["n"] for a in self.areas if a["lat"] is not None), self.meta["mapped_last_12m"])

    def test_every_district_is_sane(self):
        labels = [a["label"] for a in self.areas]
        self.assertEqual(len(labels), len(set(labels)), "duplicate district labels")
        self.assertGreaterEqual(len(labels), 150, "the emirate has about 240 districts")
        for a in self.areas:
            with self.subTest(a["label"]):
                self.assertIsNotNone(a["lat"], "every district has a reference point")
                self.assertTrue(in_abu_dhabi(a["lat"], a["lng"]), f"point {a['lat']},{a['lng']} is outside Abu Dhabi")
                # No rent without contracts: a median always comes with the contracts behind it, never on its own.
                if a["median"] is not None:
                    self.assertGreater(a["n"], 0)
                    self.assertTrue(5_000 <= a["median"] <= 5_000_000, f"median rent {a['median']} looks wrong")
                for u in a["by_unit"]:
                    if u["median"] is not None:
                        self.assertGreater(u["median"], 0)

    def test_table_rows_match_districts(self):
        known = {a["label"] for a in self.areas}
        for r in self.latest["rows"][:5000]:
            self.assertIn(r["c"], known)
            self.assertGreater(r["a"], 0)

    def test_outlines_belong_to_districts(self):
        if not os.path.exists(os.path.join(DATA, "outlines.json")):
            return  # the map works without outlines
        known = {a["label"] for a in self.areas}
        for o in load("outlines.json")["areas"]:
            with self.subTest(o["label"]):
                self.assertIn(o["label"], known)
                for ring in o["rings"]:
                    self.assertGreaterEqual(len(ring), 3)
                    for lng, lat in ring:
                        self.assertTrue(LAT[0] - .3 <= lat <= LAT[1] + .3 and LNG[0] - .3 <= lng <= LNG[1] + .3)


if __name__ == "__main__":
    unittest.main()
