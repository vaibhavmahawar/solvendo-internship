import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import unittest
from reconciler import normalize_company_name, normalize_name, normalize_text, parse_date, Matcher


class NormalizationTests(unittest.TestCase):
    def test_name_variants(self):
        self.assertEqual(normalize_name("Reliance Industries Ltd.")[0], normalize_name("RELIANCE INDUSTRIES LIMITED")[0])
        self.assertEqual(normalize_name("Reliance Inds.")[0], normalize_name("Reliance Industries")[0])
        self.assertEqual(normalize_name("Mahenust and Sons Infrastructure Private Limited")[0], normalize_name("Mahenust & Sons Infrastruucture Pvt Limited")[0])

    def test_missing_values(self):
        self.assertEqual(normalize_text(None), "")
        self.assertIsNone(parse_date(None))

    def test_partial_dates(self):
        self.assertEqual(parse_date("1957"), (1957, 0, 0))
        self.assertEqual(parse_date("1980-04-04"), (1980, 4, 4))

    def test_global_legal_and_noise_normalization(self):
        self.assertEqual(normalize_company_name("Example P.L.C.")[-1], "example")
        self.assertEqual(normalize_company_name("www.example.com, Example LLC"), ("example",))


class MatcherTests(unittest.TestCase):
    def test_exact_record(self):
        a = [{"record_id":"A000000","name":"Alpha Industries Ltd","jurisdiction":"US","city":"Boston","address_line":"1 Main St","incorporated":"2020","registry_ref":"A1"}]
        b = [{"record_id":"B000000","name":"ALPHA INDUSTRIES LIMITED","jurisdiction":"US","city":"Boston","address_line":"1 Main Street","incorporated":"2020","registry_ref":"B1"}]
        pairs = Matcher(a, b).match(threshold=0.5)
        self.assertEqual(pairs, [("A000000", "B000000")])


if __name__ == "__main__":
    unittest.main()
