# Solvendo Internship 2026 — Problem B

This folder contains the fact-checking submission and audit trail for the 30 supplied claims.

## Validate

```bash
python check_format.py answers.json claims.json
```

The checker validates structure only; it does not score factual correctness.

## Files

- `answers.json`: one verdict per claim
- `claims_check.json`: expected performance estimate and methodology
- `research_notes.md`: methodology and source index
- `checklist.md`: implementation and review status
- `evidence/`: reserved for saved source extracts or snapshots
- `prompt-history/`: reserved for relevant AI research history
