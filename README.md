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

Problem B contains the researched claim-verification submission, primary-source
evidence workflow, deterministic guardrails, offline replay fixtures, and test
harness. The LLM may interpret evidence, but deterministic rules reject
unsupported supported/contradicted verdicts and fall back to `unverifiable` with
confidence `0.34` when public evidence is insufficient.

Run the Problem B tests with:

```powershell
Set-Location problem-b
./run_tests.ps1
```

The repository keeps research notes and evidence references so that the final
judgments can be audited and reproduced. Any repository-level prompt history is
kept outside the Problem B directory.
