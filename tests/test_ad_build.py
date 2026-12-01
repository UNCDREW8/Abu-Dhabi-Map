"""collector/ad_build.py: one area per district, ADREC's report figures where it has them, never a made-up rent."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "collector"))
import ad_build  # noqa: E402

DISTRICTS = [{"label": "Al Rahah", "lat": 24.45, "lng": 54.61}, {"label": "Al Danah", "lat": 24.49, "lng": 54.36},
             {"label": "Madinat Al Riyad", "lat": 24.25, "lng": 54.66}, {"label": "Al Wathbah", "lat": 24.26, "lng": 54.76},
             {"label": "Khalifa Industrial", "lat": 24.80, "lng": 54.65}]
CSV = """district,adrec_name,apt_sale_k_sqm,apt_sale_max_k_sqm,villa_sale_k_sqm,villa_sale_max_k_sqm,apt_lease_bn,villa_lease_bn
Al Rahah,Al Raha,21,39,12,12,1.16,0.04
Madinat Al Riyad,Madinat Al Riyad,,,6,18,,
Al Danah,Al Danah,,,,,2.44,0.04
"""


class Build(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp()
        self.csv = os.path.join(d, "adrec.csv")
        with open(self.csv, "w", encoding="utf-8") as f:
            f.write(CSV)

    def areas(self):
        files = ad_build.build(DISTRICTS, adrec=ad_build.adrec_rows(self.csv))
        return {a["label"]: a for a in files["areas.json"]["areas"]}, files

    def test_report_figures_and_sale_per_sq_ft(self):
        a, _ = self.areas()
        self.assertEqual(a["Al Rahah"]["adrec"]["apt_sale"], 21000)
        self.assertEqual(a["Al Rahah"]["sale_psf"], round(21000 / 10.7639))  # apartments first
        self.assertEqual(a["Madinat Al Riyad"]["sale_psf"], round(6000 / 10.7639))  # villas where no apartment figure
        self.assertEqual(a["Al Danah"]["adrec"]["apt_lease"], 2.44)
        self.assertIsNone(a["Al Danah"]["sale_psf"], "lease value only: no sale price")
        self.assertNotIn("adrec", a["Al Wathbah"])

    def test_no_rent_is_ever_made_up(self):
        a, files = self.areas()
        for x in a.values():
            self.assertIsNone(x["median"])
            self.assertEqual(x["n"], 0)
            self.assertEqual(x["by_unit"], [])
        self.assertEqual(files["meta.json"]["contracts_last_12m"], 0)
        self.assertTrue(a["Khalifa Industrial"]["staff"])

    def test_a_missing_report_file_builds_the_map_anyway(self):
        self.assertEqual(ad_build.adrec_rows(os.path.join(tempfile.mkdtemp(), "none.csv")), {})


if __name__ == "__main__":
    unittest.main()
