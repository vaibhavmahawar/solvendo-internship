import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from guardrails import Evidence, Proposal, guard_proposal


class ReplayTests(unittest.TestCase):
    def test_official_table_evidence_is_accepted(self):
        evidence = Evidence("https://wto.example/members.pdf", "Table row: Timor-Leste, 30 Aug 2024", 1, "2024-08-30")
        result = guard_proposal(Proposal("supported", .99, "The table directly states the date.", (evidence,)), "2026-12-04")
        self.assertEqual(result["verdict"], "supported")

    def test_unavailable_source_is_visible_as_fallback(self):
        result = guard_proposal(Proposal("contradicted", .99, "Network lookup failed.", ()), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")
        self.assertIn("no qualifying authoritative evidence", result["guardrail_reasons"])

    def test_private_claim_is_not_false_by_default(self):
        result = guard_proposal(Proposal("contradicted", .99, "No public record found.", ()), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")
