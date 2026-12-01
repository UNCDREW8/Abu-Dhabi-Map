"""collector/hotels.py: OpenStreetMap hotels in Abu Dhabi."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "collector"))
import hotels  # noqa: E402


def node(i, tourism, name, lat, lon, **tags):
    return {"type": "node", "id": i, "lat": lat, "lon": lon, "tags": dict(tourism=tourism, name=name, **tags)}


RAW = {"elements": [
    node(1, "hotel", "Palm Hotel", 24.412, 54.388, stars="5", **{"name:ar": "فندق النخلة"}),
    {"type": "way", "id": 2, "center": {"lat": 24.4121, "lon": 54.3881}, "tags": {"tourism": "hotel", "name": "Palm Hotel"}},  # same place twice
    node(3, "apartment", "Creek Suites", 24.55, 54.58, stars="4S"),
    node(4, "hostel", "Backpackers", 24.56, 54.55),
    node(5, "guest_house", "Old Town House", 24.56, 54.54),
    node(6, "hotel", "", 24.5, 54.5),                              # no name
    node(7, "hotel", "Dubai Inn", 25.20, 55.27),                # outside Abu Dhabi
    node(8, "hotel", "Closed Hotel", 24.5, 54.5, **{"disused:tourism": "hotel"}),
    node(9, "attraction", "Museum", 24.5, 54.5),                   # not a place to stay
]}

class Hotels(unittest.TestCase):
    def test_build_keeps_named_places_in_abu_dhabi_once(self):
        out = hotels.build(RAW, today="2026-11-18")
        names = [h[0] for h in out["hotels"]]
        self.assertEqual(sorted(names), ["Backpackers", "Creek Suites", "Old Town House", "Palm Hotel"])
        palm = next(h for h in out["hotels"] if h[0] == "Palm Hotel")
        self.assertEqual(palm[1:4], ["فندق النخلة", "hotel", 5])
        kinds = {h[0]: h[2] for h in out["hotels"]}
        self.assertEqual(kinds["Creek Suites"], "apartments")
        self.assertEqual(kinds["Old Town House"], "guest")
        self.assertEqual(out["fetched"], "2026-11-18")

    def test_stars(self):
        self.assertEqual(hotels.stars_of({"stars": "4S"}), 4)
        self.assertEqual(hotels.stars_of({"stars": "3.5"}), 3.5)
        self.assertIsNone(hotels.stars_of({"stars": "luxury"}))
        self.assertIsNone(hotels.stars_of({"stars": "12"}))
        self.assertIsNone(hotels.stars_of({}))

    def test_a_short_answer_is_not_saved(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, "raw.json"), os.path.join(d, "hotels.json")
            json.dump(RAW, open(src, "w"))
            no_outlines = mock.patch.object(hotels, "load_outlines", return_value=None)  # the fixture, not data/outlines.json
            no_outlines.start()
            self.addCleanup(no_outlines.stop)
            self.assertEqual(hotels.main(["--from-file", src, "--out", out]), 1)
            self.assertFalse(os.path.exists(out))
            with mock.patch.object(hotels, "MIN_PLACES", 3):
                self.assertEqual(hotels.main(["--from-file", src, "--out", out]), 0)
            self.assertEqual(len(json.load(open(out))["hotels"]), 4)


class AbuDhabiOnlyAndGuestsOnlyTests(unittest.TestCase):
    # One square district, as data/outlines.json gives them ([lng, lat] rings).
    OUTLINES = None

    @classmethod
    def setUpClass(cls):
        import tempfile, os
        d = tempfile.mkdtemp()
        cls.path = os.path.join(d, "outlines.json")
        with open(cls.path, "w") as f:
            json.dump({"areas": [{"label": "Al Khalidiyah", "rings": [[[54.33, 24.46], [54.35, 24.46], [54.35, 24.48], [54.33, 24.48]]]}]}, f)
        cls.OUTLINES = hotels.load_outlines(cls.path)

    def place(self, name, lat, lng, tourism="hotel", **tags):
        return {"type": "node", "id": hash(name) % 10**6, "lat": lat, "lon": lng, "tags": {"tourism": tourism, "name": name, **tags}}

    def test_only_places_inside_a_district(self):
        raw = {"elements": [self.place("Marina Hotel", 24.47, 54.34),
                            self.place("Pier Hotel", 24.47, 54.3525),          # ~250 m outside the outline: kept
                            self.place("Island Hotel", 24.70, 54.90)]}         # in the search box, in no district
        names = [h[0] for h in hotels.build(raw, today="2026-11-18", outlines=self.OUTLINES)["hotels"]]
        self.assertEqual(sorted(names), ["Marina Hotel", "Pier Hotel"])
        self.assertEqual(len(hotels.build(raw, today="2026-11-18")["hotels"]), 3, "without outlines, the box alone (as before)")

    def test_staff_housing_and_residential_towers_are_not_places_to_stay(self):
        g = hotels.takes_guests
        self.assertFalse(g("Emirates Crew Building 1", "apartments", None))
        self.assertFalse(g("Sheraton Grand Hotel Staff Accomadation", "hotel", None), "staff housing even with 'hotel' in the name")
        self.assertFalse(g("Delmonte accommodation", "hotel", None))
        self.assertFalse(g("Al Mamzar Tower 1", "apartments", None), "a residential tower tagged as holiday flats")
        self.assertTrue(g("Backpacker 16 accomodation", "hostel", None), "accommodation for travellers")
        self.assertTrue(g("Ramada Hotel Apartments Tower", "apartments", None), "a hotel sign in the name")
        self.assertTrue(g("Marina Tower", "apartments", 4), "a star rating")
        self.assertTrue(g("Burj Al Arab", "hotel", 7))
