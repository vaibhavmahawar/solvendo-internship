# Solvendo Internship 2026

This repository contains the submission work for the Solvendo Internship 2026 assessment.

## Repository layout

```text
solvendo-internship-2026/
├── README.md
├── problem-a/
│   ├── matches.csv
│   ├── run.sh
│   ├── claims.json
│   ├── SETUP.md
│   ├── requirements.txt
│   ├── data/
│   ├── src/
│   ├── tests/
│   └── vendor/
├── problem-b/
│   ├── answers.json
│   ├── claims_check.json
│   ├── research_notes.md
│   ├── evidence/
│   └── tests/
└── prompt-history/
```

## Problem A

Problem A is an offline company-record reconciliation task. The implementation
uses configurable column aliases and dataset profiling, regex-based company-name
normalization, multi-pass blocking, bounded candidate ranking, cross-field
scoring, and deterministic headerless output.

The supplied development evaluation reports approximately 95.57% candidate
recall, 92.59% precision, 81.87% recall, and 86.90% F1. The full run benchmark
is below the 90-second target on the development machine. These are development
estimates, not guarantees for the hidden evaluation set.

See [problem-a/SETUP.md](problem-a/SETUP.md) for execution and testing.

## Problem B

Problem B verifies the 30 supplied claims against publicly available evidence as
of each claim's specified `as_of` date. The required verdicts are `supported`,
`contradicted`, and `unverifiable`.

### Research approach

The claims were reviewed using two passes. The first pass identified atomic facts,
historical dates, authoritative sources, evidence excerpts, provisional verdicts,
and confidence scores. The second pass independently re-checked source relevance,
historical applicability, treaty terminology, compound claims, and confidence
calibration.

Primary sources are preferred, including UN Treaty Collection, NATO, WTO, IAEA,
ICC, court, government, and depositary records. Secondary sources may help locate
primary material but are not sufficient final evidence on their own.

### Evidence policy and guardrails

A `supported` or `contradicted` verdict requires a valid authoritative source,
non-empty evidence, direct relevance to the claim, a compatible historical date,
and verification of every atomic part of a compound claim. Search snippets,
uncited statements, blogs, social media, and unsupported LLM output cannot
establish a final verdict.

The LLM may interpret evidence and propose a verdict, but deterministic guardrails
control acceptance. Missing or invalid sources, empty excerpts, stale sources,
secondary-only evidence, partial compound evidence, invalid verdicts, out-of-range
confidence, conflicting authoritative sources, and confidential claims are
rejected or routed to the conservative fallback:

```json
{
  "verdict": "unverifiable",
  "confidence": 0.34
}
```

Missing evidence is not automatically treated as proof that a claim is false.
Claims involving confidential meetings, undisclosed documents, internal legal
assessments, or non-public staffing information remain unverifiable unless a
public authoritative record establishes them.

### Automated testing

The deterministic test harness runs offline by default and does not require live
web access or an external API key. Run it with:

```powershell
Set-Location problem-b
./run_tests.ps1
```

The tests cover schema validation, duplicate or missing claim IDs, verdict and
confidence constraints, official and table-based evidence, missing sources,
stale sources, secondary-only evidence, conflicting sources, treaty terminology,
compound claims, private claims, invented URLs, malicious source instructions,
invalid LLM output, and unsupported certainty.

The harness reports schema pass rate, evidence coverage, primary-source coverage,
unsupported-verdict count, fallback rate, historical-date compliance,
compound-claim completeness, accuracy, macro-F1, confusion matrix, confidence
statistics, and multiclass Brier score. For Brier scoring, the selected verdict
receives the submitted confidence and the remaining probability is split equally
between the other two verdicts.

### Submission and audit files

- `problem-b/answers.json` — final answer for all 30 claims.
- `problem-b/claims.json` — original claim input.
- `problem-b/claims_check.json` — expected performance estimate and methodology.
- `problem-b/research_notes.md` — methodology, claim analysis, and source notes.
- `problem-b/checklist.md` — implementation and review checklist.
- `problem-b/check_format.py` — official output-format checker.
- `problem-b/guardrails.py` — deterministic evidence and verdict validation.
- `problem-b/live_adapter.py` — optional live retrieval adapter.
- `problem-b/test_runner.py` — offline test runner.
- `problem-b/run_tests.ps1` — one-command test execution.
- `problem-b/TEST_REPORT.md` — generated test summary.
- `problem-b/evidence/` — source extracts and evidence snapshots.
- `problem-b/tests/` — deterministic automated test suite.

The current validation result is 19 passing automated tests and a passing official
format checker for exactly 30 answer objects. The internal estimate is 24 correct
answers out of 30 and an expected Brier score of approximately 0.06. These are
internal estimates, not guarantees of the evaluator's final factual score.

### Limitations

Claims based on confidential meetings, private communications, undisclosed
annexes, internal legal opinions, or non-public personnel decisions cannot be
independently verified unless an authoritative public record establishes them.
Offline tests validate structure, evidence policy, fallback behavior, safety, and
calibration logic; they do not replace final factual review of live primary sources.
