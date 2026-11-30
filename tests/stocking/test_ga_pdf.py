import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ga_pdf", ROOT / "scripts/stocking/ga_pdf.py")
ga = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ga)


class GeorgiaParserTests(unittest.TestCase):
    def test_parses_official_table_rows(self):
        sample = """GEORGIA DEPARTMENT OF NATURAL RESOURCES
DATE       COUNTY              WATERBODY
10/27/2026 Rabun               Lake Burton
11/2/2026  Dawson              Amicalola Creek (DH)
"""
        rows = ga.parse_text(sample)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["stocked_on"], "2026-10-27")
        self.assertEqual(rows[0]["county"], "Rabun")
        self.assertEqual(rows[1]["water"], "Amicalola Creek (DH)")
        self.assertIsNone(rows[0]["quantity"])

    def test_ignores_invalid_dates_and_headers(self):
        self.assertEqual(ga.parse_text("DATE COUNTY WATERBODY\\n13/40/2026 A B"), [])


if __name__ == "__main__":
    unittest.main()
