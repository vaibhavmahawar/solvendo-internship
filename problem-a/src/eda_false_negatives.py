#!/usr/bin/env python3
"""Explore sampled false negatives and name variations for Problem A.

This is deliberately a read-only analysis script. It uses the same Matcher and
normalization code as production, then reports where true pairs disappear:
before candidate scoring (blocking misses) or during scoring/thresholding.
"""
from __future__ import annotations

import argparse
import csv
import re
import time
from collections import Counter
from pathlib import Path

from reconciler import Matcher, normalize_company_name, read_csv


LEGAL_WORDS = {
    "limited", "ltd", "private", "pvt", "inc", "incorporated", "llc", "l.l.c",
    "corp", "corporation", "plc", "p.l.c", "gmbh", "sarl", "pte", "ag", "bv",
    "nv", "oy", "kk", "spa", "ltda", "fze", "fzco", "sa",
}
ABBREVIATIONS = {
    "bros", "brothers", "intl", "international", "tech", "technologies", "mfg",
    "manufacturing", "co", "company", "ind", "inds", "industry", "industries",
}


def read_key(path: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def variation_tags(left: str, right: str) -> list[str]:
    """Classify observable raw-name differences without using ground truth text."""
    tags = []
    l_raw, r_raw = str(left or ""), str(right or "")
    l_fold, r_fold = l_raw.lower(), r_raw.lower()
    if re.search(r"[.,'&()/\\-]", l_raw + r_raw):
        tags.append("punctuation_or_symbol")
    if l_raw != l_fold or r_raw != r_fold:
        tags.append("case")
    l_words, r_words = set(re.findall(r"[a-z0-9]+", l_fold)), set(re.findall(r"[a-z0-9]+", r_fold))
    if any(w in LEGAL_WORDS for w in l_words ^ r_words):
        tags.append("legal_suffix_or_form")
    if l_words & ABBREVIATIONS or r_words & ABBREVIATIONS:
        tags.append("abbreviation_candidate")
    if len(l_words) != len(r_words):
        tags.append("token_count_change")
    if any(ch.isdigit() for ch in l_raw + r_raw):
        tags.append("digits")
    if re.search(r"https?://|www\\.|@", l_fold + r_fold):
        tags.append("url_or_email_noise")
    if normalize_company_name(left) == normalize_company_name(right):
        tags.append("resolved_by_normalizer")
    else:
        tags.append("unresolved_after_normalizer")
    return tags


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--a", default="register_a.csv")
    parser.add_argument("--b", default="register_b.csv")
    parser.add_argument("--key", default="sample_key.csv")
    parser.add_argument("--examples", type=int, default=25)
    args = parser.parse_args()

    started = time.perf_counter()
    raw_a, raw_b = read_csv(args.a), read_csv(args.b)
    with open(args.key, newline="", encoding="utf-8") as stream:
        key = list(csv.DictReader(stream))
    matcher = Matcher(raw_a, raw_b)
    by_a = {r["id"]: r for r in matcher.a}
    by_b = {r["id"]: r for r in matcher.b}
    raw_by_a = {r["record_id"]: r for r in raw_a}
    raw_by_b = {r["record_id"]: r for r in raw_b}

    positives = [r for r in key if r.get("b_record_id", "").strip()]
    blocking_misses, scoring_misses, resolved = [], [], []
    tag_counts = Counter()
    for pair in positives:
        a_id, b_id = pair["a_record_id"], pair["b_record_id"]
        a, b = by_a[a_id], by_b[b_id]
        candidate_ids = matcher.candidates_for(a)
        true_b_index = next(i for i, row in enumerate(matcher.b) if row["id"] == b_id)
        if true_b_index not in candidate_ids:
            blocking_misses.append(pair)
            bucket = "blocking_miss"
        else:
            plausible = [i for i in candidate_ids if matcher.plausible(a, matcher.b[i])]
            ranked = sorted(((matcher.score(a, matcher.b[i])[0], i) for i in plausible), reverse=True)[:12]
            accepted = False
            if ranked:
                best, best_i = ranked[0]
                second = ranked[1][0] if len(ranked) > 1 else 0.0
                accepted = true_b_index == best_i and best >= 0.76 and best - second >= 0.035
            if accepted:
                resolved.append(pair)
                continue
            scoring_misses.append(pair)
            bucket = "scoring_miss"
        tags = variation_tags(raw_by_a[a_id]["name"], raw_by_b[b_id]["name"])
        tag_counts.update(f"{bucket}:{tag}" for tag in tags)

    print(f"positive_pairs={len(positives)}")
    print(f"blocking_misses={len(blocking_misses)} ({len(blocking_misses)/len(positives):.2%})")
    print(f"scoring_misses={len(scoring_misses)} ({len(scoring_misses)/len(positives):.2%})")
    print(f"resolved_by_current_flow={len(resolved)}")
    print(f"analysis_seconds={time.perf_counter() - started:.3f}")
    print("variation_counts:")
    for tag, count in tag_counts.most_common():
        print(f"  {tag}={count}")
    print("blocking_miss_examples:")
    for pair in blocking_misses[:args.examples]:
        print(f"  {pair['a_record_id']} | {raw_by_a[pair['a_record_id']]['name']}  =>  {pair['b_record_id']} | {raw_by_b[pair['b_record_id']]['name']}")
    print("scoring_miss_examples:")
    for pair in scoring_misses[:args.examples]:
        print(f"  {pair['a_record_id']} | {raw_by_a[pair['a_record_id']]['name']}  =>  {pair['b_record_id']} | {raw_by_b[pair['b_record_id']]['name']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
