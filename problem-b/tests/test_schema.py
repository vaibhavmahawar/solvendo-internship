import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

ROOT = Path(__file__).parents[1]


class SchemaTests(unittest.TestCase):
    def test_input_has_30_unique_claims(self):
        claims = json.loads((ROOT / "claims.json").read_text(encoding="utf-8"))
        ids = [c["claim_id"] for c in claims]
        self.assertEqual(len(ids), 30)
        self.assertEqual(len(set(ids)), 30)
        for claim in claims:
            self.assertEqual(set(claim), {"claim_id", "claim", "stated_source", "as_of"})

    def test_existing_answers_have_required_shape(self):
        answers = json.loads((ROOT / "answers.json").read_text(encoding="utf-8"))
        claims = json.loads((ROOT / "claims.json").read_text(encoding="utf-8"))
        self.assertEqual({a["claim_id"] for a in answers}, {c["claim_id"] for c in claims})
        for answer in answers:
            self.assertIn(answer["verdict"], {"supported", "contradicted", "unverifiable"})
            self.assertGreaterEqual(answer["confidence"], .34)
            self.assertLessEqual(answer["confidence"], 1.0)
            self.assertTrue(answer["reasoning"].strip())
