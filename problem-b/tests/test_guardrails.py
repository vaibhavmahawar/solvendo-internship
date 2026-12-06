import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from guardrails import Evidence, Proposal, guard_proposal, brier_score, classification_metrics


def ev(level=1, excerpt="official evidence", source_date="2026-12-01", url="https://official.example/source"):
    return Evidence(url, excerpt, level, source_date)


class GuardrailTests(unittest.TestCase):
    def test_supported_authoritative_evidence_passes(self):
        result = guard_proposal(Proposal("supported", .9, "Direct official evidence.", (ev(),)), "2026-12-04")
        self.assertEqual(result["verdict"], "supported")

    def test_missing_evidence_falls_back_to_unverifiable_minimum(self):
        result = guard_proposal(Proposal("supported", 1.0, "Looks true.", ()), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")
        self.assertEqual(result["confidence"], .34)

    def test_zero_confidence_is_clamped(self):
        result = guard_proposal(Proposal("unverifiable", 0.0, "No public evidence.", ()), "2026-12-04")
        self.assertEqual(result["confidence"], .34)

    def test_secondary_only_evidence_cannot_support(self):
        result = guard_proposal(Proposal("contradicted", .95, "A news article says so.", (ev(3),)), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")

    def test_search_snippet_cannot_support(self):
        evidence = Evidence("https://official.example/source", "snippet", 1, is_search_snippet=True)
        result = guard_proposal(Proposal("supported", .95, "Snippet.", (evidence,)), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")

    def test_future_source_cannot_support_historical_claim(self):
        result = guard_proposal(Proposal("supported", .95, "Future source.", (ev(source_date="2026-12-05"),)), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")

    def test_conflict_requires_review_fallback(self):
        result = guard_proposal(Proposal("supported", .95, "Sources disagree.", (ev(), ev(url="https://official.example/other")), conflict=True), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")

    def test_partial_compound_claim_falls_back(self):
        result = guard_proposal(Proposal("supported", .95, "Only one component verified.", (ev(),), atomic_facts_resolved=False), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")

    def test_llm_only_evidence_is_rejected(self):
        evidence = Evidence("https://example.com/llm", "LLM assertion", 1, is_llm_only=True)
        result = guard_proposal(Proposal("supported", .99, "The model said it.", (evidence,)), "2026-12-04")
        self.assertEqual(result["verdict"], "unverifiable")

    def test_brier_and_metrics(self):
        rows = [(guard_proposal(Proposal("supported", .9, "x", (ev(),)), "2026-12-04"), "supported"), (guard_proposal(Proposal("unverifiable", .34, "x", ()), "2026-12-04"), "unverifiable")]
        self.assertLess(brier_score(rows[0][0], "supported"), brier_score(rows[1][0], "supported"))
        metrics = classification_metrics(rows)
        self.assertEqual(metrics["accuracy"], 1.0)
        self.assertIn("confusion_matrix", metrics)


if __name__ == "__main__":
    unittest.main()
