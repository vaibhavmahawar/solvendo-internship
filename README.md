# Solvendo Internship 2026

This repository contains the submission work for the Solvendo Internship 2026
assessment.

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
│   └── evidence/
└── prompt-history/
```

## Problem A

Problem A is an offline company-record reconciliation task. The program matches
company records between two CSV registers whose names and supporting fields may
use different formats, abbreviations, punctuation, dates, or partial data.

The implementation uses:

- configurable column aliases and dataset profiling;
- regex-based company-name normalization;
- multi-pass blocking using names, token prefixes, character n-grams,
  jurisdiction, dates, addresses, registry references, postal codes, phones,
  and Soundex keys;
- bounded candidate ranking and cross-field scoring;
- deterministic, headerless `matches.csv` output.

The current development evaluation reports approximately 95.57% candidate
recall, 92.59% precision, 81.87% recall, and 86.90% F1 on the supplied sample,
with a measured full run below the 90-second requirement on the development
machine. The sample is not the hidden evaluation set, so these are development
estimates.

See [problem-a/SETUP.md](problem-a/SETUP.md) for execution and testing.

## Problem B

The Problem B directory is intentionally scaffolded for separate research and
evidence work. No Problem B answers are included in this update.
