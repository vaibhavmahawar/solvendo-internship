# Solvendo Internship 2026

This repository contains the submission work for both Solvendo internship
problems. Problem A is an offline entity-resolution program. Problem B is a
source-grounded claim-verification workflow.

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
│   ├── claims.json
│   ├── claims_check.json
│   ├── research_notes.md
│   ├── evidence/
│   ├── tests/
│   └── guardrails.py
└── prompt-history/
```

## Problem A — Company Record Reconciler

### Problem

Two registers contain roughly 50,000 companies each. The same company may be
written differently in each register, for example:

```text
Reliance Industries Ltd.
RELIANCE INDUSTRIES LIMITED
Reliance Inds.
```

The program must output the A/B record-ID pairs that represent the same real
company. It must work offline, use one CPU core, handle unseen records, and
finish within 90 seconds. The score is F1, so both precision and recall matter.

### Implementation approach

The matcher is a multi-stage pipeline:

```text
CSV input
  -> schema aliases and profiling
  -> deterministic normalization
  -> multi-pass candidate blocking
  -> cheap candidate ranking
  -> cross-field pair scoring
  -> threshold and ambiguity checks
  -> deterministic matches.csv
```

1. Schema aliases accept alternatives such as `company_name`, `country`,
   `postcode`, `telephone`, and `registration_date`.
2. Profiling measures row counts, missingness, and name uniqueness so optional
   fields are used only when available and informative.
3. Normalization creates stable comparison forms while preserving raw input.
4. Blocking avoids the 2.5-billion-pair Cartesian product.
5. Scoring combines name, location, address, date, registry, postal, and phone
   evidence with missing-value-aware rules.
6. The validation harness measures candidate recall, precision, recall, F1,
   output format, duplicates, and runtime.

### Why regex normalization is used

Company names contain predictable formatting noise. Regex-based normalization
is fast, deterministic, explainable, and works on companies not seen during
development. It is used to:

- remove URL and email noise;
- normalize case and accents;
- remove punctuation and repeated separators;
- normalize dotted legal forms such as `P.L.C.` and `G.m.b.H.`;
- standardize common abbreviations such as `Brothers/Bros`,
  `International/Intl`, and `Technologies/Tech`;
- remove common legal suffixes and connective words;
- produce reusable tokens, character n-grams, prefixes, and Soundex keys.

Raw names are never overwritten. Normalized forms are comparison features only,
which keeps the behavior auditable and reusable for unseen companies.

### Candidate generation

Candidate blocks are unioned so a pair can survive through any reliable route:

- exact and loose normalized names;
- rare name tokens and token prefixes for typo tolerance;
- character n-grams and Soundex plus jurisdiction;
- jurisdiction plus first token;
- exact incorporation date and year plus jurisdiction;
- city plus street number;
- registry-reference prefix;
- optional postal-code and phone suffixes.

The candidate list is ranked using inexpensive token, n-gram, jurisdiction,
city, and length features. Only a bounded shortlist reaches detailed scoring.
This prevents a common blocking key from causing runtime growth.

### Performance history

The original approach was close to the 90-second limit. Performance was improved
by normalizing every field once, replacing broad edit-distance work with
set-based similarities, using rare-token and rare-n-gram inverted indexes,
filtering implausible pairs early, ranking with bounded heaps, and using
adaptive shortlist sizes.

The lean name-focused configuration reached approximately 36.5 seconds. The
final configuration adds secondary-field blocks to raise candidate recall and
currently runs in approximately 84.9 seconds on the development machine. This
is below the required 90 seconds, but the margin is monitored.

### Current Problem A validation

On the supplied development sample:

- candidate recall: 95.57%;
- precision: 92.59%;
- recall: 81.87%;
- F1: 86.90%;
- output: 28,951 unique pairs;
- format checker: passed;
- unit tests: passed.

These are development estimates only; the hidden evaluation set is not included.

Run instructions are in [problem-a/SETUP.md](problem-a/SETUP.md).

## Problem B — Claim Verifier

### Problem

Thirty geopolitical statements must be classified as `supported`, `contradicted`,
or `unverifiable`, with calibrated confidence and a primary official source.
Each claim is judged as of its supplied `as_of` date, so later developments must
not rewrite the historical answer.

### Implementation approach

Problem B uses a two-pass research workflow:

1. Extract atomic facts, date, named institution, and source requirement.
2. Locate the authoritative primary record: treaty, voting record, filing,
   statistics release, court record, or official government statement.
3. Record the source URL or citation and the decisive evidence excerpt.
4. Verify every atomic part of compound claims.
5. Re-check historical applicability, terminology, counts, and relevance.
6. Assign a conservative verdict and calibrated confidence.
7. Run schema and evidence guardrails before accepting the answer.

The evidence policy rejects unsupported LLM output, search snippets, blogs,
social posts, missing excerpts, stale sources, secondary-only evidence, partial
compound support, invalid confidence, and conflicting authoritative sources.
Missing public evidence is not treated as proof of falsity; the safe fallback is
`unverifiable` with confidence `0.34`.

### Problem B validation

The offline test harness reports 19 tests passing. It covers schema validation,
duplicate IDs, confidence and verdict constraints, official evidence, stale and
secondary sources, conflicting sources, treaty terminology, compound claims,
private claims, prompt-injection cases, invalid model output, and conservative
fallback behavior.

See [problem-b/TEST_REPORT.md](problem-b/TEST_REPORT.md),
[problem-b/research_notes.md](problem-b/research_notes.md), and
[problem-b/checklist.md](problem-b/checklist.md).
