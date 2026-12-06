import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from guardrails import classification_metrics, guard_proposal, Proposal


def run() -> int:
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = ["# Problem B Automated Test Report", "", f"- Tests run: {result.testsRun}", f"- Failures: {len(result.failures)}", f"- Errors: {len(result.errors)}", f"- Status: {'PASS' if result.wasSuccessful() else 'FAIL'}", "", "## Guardrail policy", "- Supported/contradicted verdicts require qualifying authoritative evidence.", "- Missing, stale, conflicting, partial, secondary-only, or LLM-only evidence falls back to unverifiable at confidence 0.34.", "- Live retrieval is optional and never overwrites replay fixtures."]
    (ROOT / "TEST_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(run())
