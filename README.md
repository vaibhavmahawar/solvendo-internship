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

### Problem A limitations

- The supplied `sample_key.csv` is only a sample, so development precision,
  recall, F1, and candidate-recall estimates may not equal hidden-test results.
- The final configuration is below the 90-second requirement but has less margin
  than the lean name-focused configuration because secondary-field blocks expand
  the candidate pool.
- Postal-code and phone blocks are supported but cannot contribute when those
  columns are absent, as in the supplied dataset.
- Regex aliases and legal-suffix rules are intentionally conservative; unusual
  languages, scripts, transliterations, or local corporate forms may require
  additional configuration.
- Records with heavily corrupted names and no agreeing address, jurisdiction,
  date, registry, postal, or phone evidence may remain unverifiable.
- The deterministic scorer does not learn from new labels automatically and
  currently uses a globally tuned threshold and ambiguity margin.
- One-to-many relationships and duplicate real-world entities can remain
  ambiguous when the registers do not contain enough distinguishing evidence.

### Future Problem A improvements

- Add a larger labeled validation set with separate development and hidden-test
  style evaluations.
- Calibrate thresholds by jurisdiction, field completeness, name commonness, and
  data quality instead of relying only on global settings.
- Improve multilingual and transliteration-aware normalization for names,
  addresses, legal suffixes, and regional abbreviations.
- Add learned or statistically calibrated pair scoring above the deterministic
  blocking and normalization layer.
- Introduce active-learning review queues for borderline matches and use reviewed
  pairs to improve blocking keys and scoring weights.
- Add stronger duplicate and one-to-many conflict handling with explainable
  rejection reasons for ambiguous candidates.
- Expand robustness tests for malformed CSVs, encoding differences, missing
  columns, adversarial name variants, and very large input files.
- Add repeatable memory-use benchmarks and regression thresholds for runtime,
  candidate recall, precision, recall, and F1.
- Version normalization rules, scoring parameters, and evaluation configuration
  to preserve deterministic output across releases.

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

Primary sources are preferred, including UN Treaty Collection, NATO, WTO, IAEA,
ICC, court, government, and depositary records. Secondary sources may help locate
primary material but are not sufficient final evidence on their own.

The evidence policy rejects unsupported LLM output, search snippets, blogs,
social posts, missing excerpts, stale sources, secondary-only evidence, partial
compound support, invalid confidence, and conflicting authoritative sources.

A `supported` or `contradicted` verdict requires a valid authoritative source,
non-empty evidence, direct relevance to the claim, a compatible historical date,
and verification of every atomic part of a compound claim. Missing or invalid
sources, empty excerpts, stale sources, secondary-only evidence, partial
compound evidence, invalid verdicts, out-of-range confidence, conflicting
authoritative sources, and confidential claims are rejected or routed to the
conservative fallback:

```json
{
  "verdict": "unverifiable",
  "confidence": 0.34
}
```

Missing public evidence is not automatically treated as proof that a claim is
false. Claims involving confidential meetings, undisclosed documents, internal
legal assessments, or non-public staffing information remain unverifiable unless
a public authoritative record establishes them.

### Problem B validation

The offline test harness reports 19 tests passing. It covers schema validation,
duplicate IDs, confidence and verdict constraints, official evidence, stale and
secondary sources, conflicting sources, treaty terminology, compound claims,
private claims, prompt-injection cases, invalid model output, and conservative
fallback behavior.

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

The current validation result is 19 passing automated tests and a passing
official format checker for exactly 30 answer objects. The internal estimate is
24 correct answers out of 30 and an expected Brier score of approximately 0.06.
These are internal estimates, not guarantees of the evaluator's final factual
score.

### Limitations

Claims based on confidential meetings, private communications, undisclosed
annexes, internal legal opinions, or non-public personnel decisions cannot be
independently verified unless an authoritative public record establishes them.
Offline tests validate structure, evidence policy, fallback behavior, safety,
and calibration logic; they do not replace final factual review of live primary
sources.

See [problem-b/TEST_REPORT.md](problem-b/TEST_REPORT.md),
[problem-b/research_notes.md](problem-b/research_notes.md), and
[problem-b/checklist.md](problem-b/checklist.md).

### Future Problem B improvements

- Build a source registry containing official domains, source types, publication
  dates, treaty identifiers, and authority levels.
- Capture document titles, page or section references, excerpts, retrieval
  timestamps, and content hashes in structured citations.
- Add a historical-source resolver that checks whether evidence was public by the
  claim's `as_of` date.
- Improve compound-claim decomposition so every atomic fact receives evidence
  before the claim-level decision is assembled.
- Add explicit source-conflict workflows that compare terminology, scope,
  publication date, and legal status.
- Introduce retrieval caching and immutable evidence snapshots for reproducible
  live-mode runs.
- Calibrate confidence with held-out claims using reliability diagrams, expected
  calibration error, and Brier score.
- Expand adversarial testing for prompt injection, fabricated citations, stale
  pages, misleading tables, redirects, inaccessible PDFs, and partial content.
- Add human review for conflicting authoritative evidence and high-impact
  unverifiable claims.
