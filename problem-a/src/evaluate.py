#!/usr/bin/env python3
"""Evaluate matcher output against the supplied sampled key."""
from __future__ import annotations
import csv, os, subprocess, sys, time
from collections import Counter
from reconciler import Matcher, profile, read_csv, write_matches


def read_pairs(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [(r[0].strip(), r[1].strip()) for r in csv.reader(f) if r and any(x.strip() for x in r)]


def read_key(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def evaluate(predicted, key):
    truth = {(r["a_record_id"], r["b_record_id"]) for r in key if r.get("b_record_id", "").strip()}
    sampled_a = {r["a_record_id"] for r in key}
    sampled_pred = {(a, b) for a, b in predicted if a in sampled_a}
    tp = len(sampled_pred & truth)
    fp = len(sampled_pred - truth)
    fn = len(truth - sampled_pred)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    print(f"sampled_predictions={len(sampled_pred)} truth_pairs={len(truth)}")
    print(f"tp={tp} fp={fp} fn={fn} precision={precision:.4f} recall={recall:.4f} f1={f1:.4f}")
    print(f"sampled_A_without_prediction={len(sampled_a - {a for a, _ in sampled_pred})}")
    print(f"duplicate_predictions={len(predicted)-len(set(predicted))}")
    return precision, recall, f1


def candidate_recall(matcher, key):
    a_by_id = {r["id"]: r for r in matcher.a}
    b_by_id = {r["id"]: i for i, r in enumerate(matcher.b)}
    positives = [r for r in key if r.get("b_record_id", "").strip()]
    found = sum(
        b_by_id[r["b_record_id"]] in matcher.candidates_for(a_by_id[r["a_record_id"]])
        for r in positives
    )
    value = found / len(positives) if positives else 0.0
    print(f"candidate_recall={value:.4f} ({found}/{len(positives)})")
    return value


def main():
    root = os.path.dirname(os.path.dirname(__file__))
    source_dir = os.path.join(root, "data")
    a_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(source_dir, "register_a.csv")
    b_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(source_dir, "register_b.csv")
    k_path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(source_dir, "sample_key.csv")
    a, b, key = read_csv(a_path), read_csv(b_path), read_key(k_path)
    print(f"profile_a={profile(a)}")
    print(f"profile_b={profile(b)}")
    start = time.perf_counter()
    matcher = Matcher(a, b)
    prep = time.perf_counter() - start
    pairs, stats = matcher.match(return_stats=True)
    elapsed = time.perf_counter() - start
    print(f"rows_a={len(a)} rows_b={len(b)}")
    print(f"prepare_and_match_seconds={elapsed:.3f} preparation_seconds={prep:.3f}")
    print(f"candidate_pairs={stats['candidate_count']} accepted_pairs={stats['accepted_count']}")
    candidate_recall(matcher, key)
    evaluate(pairs, key)
    out = os.path.join(root, ".evaluation_matches.csv")
    write_matches(out, pairs)
    checker = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "check_format.py"), out], text=True, capture_output=True)
    print(checker.stdout.strip())
    os.remove(out)
    return checker.returncode


if __name__ == "__main__":
    raise SystemExit(main())
