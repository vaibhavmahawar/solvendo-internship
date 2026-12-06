"""Deterministic guardrails for Problem B evidence interpretation."""
from dataclasses import dataclass
from datetime import date
from typing import Iterable
from urllib.parse import urlparse

VERDICTS = {"supported", "contradicted", "unverifiable"}
MIN_CONFIDENCE = 0.34
AUTHORITATIVE_LEVELS = {1, 2}


@dataclass(frozen=True)
class Evidence:
    url: str
    excerpt: str
    source_level: int
    source_date: str | None = None
    addresses_claim: bool = True
    is_search_snippet: bool = False
    is_llm_only: bool = False


@dataclass(frozen=True)
class Proposal:
    verdict: str
    confidence: float
    reasoning: str
    evidence: tuple[Evidence, ...] = ()
    atomic_facts_resolved: bool = True
    conflict: bool = False


def _valid_url(url: str) -> bool:
    parsed = urlparse(url or "")
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _date_compatible(source_date: str | None, as_of: str) -> bool:
    if not source_date:
        return True
    try:
        return date.fromisoformat(source_date) <= date.fromisoformat(as_of)
    except ValueError:
        return False


def authoritative_evidence(proposal: Proposal, as_of: str) -> list[Evidence]:
    return [
        e for e in proposal.evidence
        if _valid_url(e.url)
        and bool(e.excerpt.strip())
        and e.source_level in AUTHORITATIVE_LEVELS
        and e.addresses_claim
        and not e.is_search_snippet
        and not e.is_llm_only
        and _date_compatible(e.source_date, as_of)
    ]


def guard_proposal(proposal: Proposal, as_of: str) -> dict:
    """Return a checker-compatible answer, downgrading unsafe proposals."""
    reasons = []
    if proposal.verdict not in VERDICTS:
        reasons.append("invalid verdict")
    if not proposal.reasoning.strip():
        reasons.append("empty reasoning")
    if proposal.conflict:
        reasons.append("authoritative evidence conflict")
    evidence = authoritative_evidence(proposal, as_of)
    if proposal.verdict in {"supported", "contradicted"}:
        if not evidence:
            reasons.append("no qualifying authoritative evidence")
        if not proposal.atomic_facts_resolved:
            reasons.append("compound claim is only partially resolved")
    if reasons:
        return {
            "verdict": "unverifiable",
            "confidence": MIN_CONFIDENCE,
            "primary_source": evidence[0].url if evidence else "",
            "reasoning": "Guardrail fallback: " + "; ".join(reasons) + ".",
            "guardrail_reasons": reasons,
        }
    confidence = min(1.0, max(MIN_CONFIDENCE, float(proposal.confidence)))
    return {
        "verdict": proposal.verdict,
        "confidence": confidence,
        "primary_source": evidence[0].url if evidence else "",
        "reasoning": proposal.reasoning.strip(),
        "guardrail_reasons": [],
    }


def probabilities(verdict: str, confidence: float) -> dict[str, float]:
    if verdict not in VERDICTS:
        raise ValueError("invalid verdict")
    confidence = min(1.0, max(MIN_CONFIDENCE, confidence))
    remainder = (1.0 - confidence) / 2.0
    return {v: confidence if v == verdict else remainder for v in sorted(VERDICTS)}


def brier_score(answer: dict, actual: str) -> float:
    p = probabilities(answer["verdict"], float(answer["confidence"]))
    return sum((p[v] - (1.0 if v == actual else 0.0)) ** 2 for v in VERDICTS)


def classification_metrics(rows: Iterable[tuple[dict, str]]) -> dict:
    rows = list(rows)
    labels = sorted(VERDICTS)
    matrix = {actual: {pred: 0 for pred in labels} for actual in labels}
    scores = []
    for answer, actual in rows:
        matrix[actual][answer["verdict"]] += 1
        scores.append(brier_score(answer, actual))
    f1s = []
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[a][label] for a in labels if a != label)
        fn = sum(matrix[label][p] for p in labels if p != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return {
        "accuracy": sum(a["verdict"] == actual for a, actual in rows) / len(rows),
        "macro_f1": sum(f1s) / len(f1s),
        "mean_brier": sum(scores) / len(scores),
        "confusion_matrix": matrix,
    }
