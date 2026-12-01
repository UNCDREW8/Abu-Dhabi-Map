"""collector/ad_districts.py: every district gets an English name its link can be made from."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "collector"))
import ad_districts  # noqa: E402


class Names(unittest.TestCase):
    def test_english_first(self):
        self.assertEqual(ad_districts.name_of({"name": "الخالدية", "name:en": "Al Khalidiyah"}), "Al Khalidiyah")

    def test_arabic_only_gets_its_known_english_name(self):
        self.assertEqual(ad_districts.name_of({"name": "جزيرة مروح"}, 18471623), "Marawah Island")
        self.assertEqual(ad_districts.name_ar_of({"name": "جزيرة مروح"}), "جزيرة مروح")

    def test_unknown_arabic_only_keeps_a_linkable_id(self):
        self.assertEqual(ad_districts.name_of({"name": "مكان"}, 42), "مكان (42)")


if __name__ == "__main__":
    unittest.main()
