"""Evaluate the live rule-based mentor ranker on independently labelled real pairs.

Input CSV is deliberately strict. No synthetic examples may be reported as real
performance. The script emits no metrics when the real labelled file is absent.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from app.matching import score_match

REQUIRED = {
    "request_id", "mentor_id", "request_specialty", "mentor_specialty",
    "request_languages", "mentor_languages", "opt_in", "availability",
    "relevance_label", "is_synthetic", "adjudication_source",
}


def parse_list(value):
    parsed = json.loads(value) if isinstance(value, str) else value
    if not isinstance(parsed, list):
        raise ValueError("Language columns must be JSON arrays")
    if any(not isinstance(item, str) for item in parsed):
        raise ValueError("Language arrays may contain strings only")
    return parsed


def as_bool(value):
    normalized = str(value).strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError(f"Invalid boolean value: {value!r}")


def dcg(relevances, k):
    return sum((2 ** int(rel) - 1) / math.log2(i + 2)
               for i, rel in enumerate(relevances[:k]))


def evaluate_frame(frame, ks=(1, 3, 5)):
    missing = REQUIRED - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("No labelled real matching pairs supplied")
    if any(as_bool(value) for value in frame["is_synthetic"]):
        raise ValueError("Synthetic records detected; refusing to label results as real")
    if frame["adjudication_source"].fillna("").astype(str).str.strip().eq("").any():
        raise ValueError("Every pair requires an independent adjudication_source")
    if frame["request_id"].isna().any() or frame["mentor_id"].isna().any():
        raise ValueError("request_id and mentor_id must be populated")
    if frame.duplicated(["request_id", "mentor_id"]).any():
        raise ValueError("Duplicate request_id/mentor_id candidate pairs are not allowed")

    labels_numeric = pd.to_numeric(frame["relevance_label"], errors="raise")
    if labels_numeric.isna().any() or not labels_numeric.isin([0, 1]).all():
        raise ValueError("relevance_label must contain only binary 0/1 values")
    labels = labels_numeric.astype(int)

    prepared = []
    for row in frame.to_dict("records"):
        opt_in = as_bool(row["opt_in"])
        synthetic = as_bool(row["is_synthetic"])
        if synthetic:
            raise ValueError("Synthetic records detected; refusing to label results as real")
        request = {
            "specialty": row["request_specialty"],
            "languages": parse_list(row["request_languages"]),
        }
        mentor = {
            "id": str(row["mentor_id"]),
            "specialty": row["mentor_specialty"],
            "languages": parse_list(row["mentor_languages"]),
            "opt_in": opt_in,
            "availability": str(row["availability"]),
        }
        eligible = opt_in and mentor["availability"].casefold() == "available"
        prepared.append({
            "request_id": str(row["request_id"]),
            "mentor_id": str(row["mentor_id"]),
            "score": score_match(request, mentor) if eligible else -1,
            "relevance": int(row["relevance_label"]),
            "eligible": eligible,
        })

    groups = []
    grouped = {}
    for item in prepared:
        grouped.setdefault(item["request_id"], []).append(item)
    for request_id in sorted(grouped):
        ranked = sorted(grouped[request_id],
                        key=lambda item: (-item["score"], item["mentor_id"]))
        groups.append((request_id, ranked))

    metric_sums = {
        k: {"precision": 0.0, "recall": 0.0, "ndcg": 0.0}
        for k in ks
    }
    reciprocal_ranks, average_precisions = [], []
    eligible_any = 0
    relevant_queries = 0
    covered = 0
    eligible_relevant_pairs = 0
    for _, ranked in groups:
        eligible_ranked = [item for item in ranked if item["eligible"]]
        eligible_rels = [item["relevance"] for item in eligible_ranked]
        relevant_total_all = sum(item["relevance"] for item in ranked)
        relevant_total_eligible = sum(eligible_rels)

        if eligible_ranked:
            eligible_any += 1
        if relevant_total_all:
            relevant_queries += 1
        if relevant_total_eligible:
            covered += 1
        eligible_relevant_pairs += relevant_total_eligible

        first = next((i + 1 for i, rel in enumerate(eligible_rels) if rel), None)
        reciprocal_ranks.append(1.0 / first if first else 0.0)

        hits = 0
        precisions = []
        for i, rel in enumerate(eligible_rels, 1):
            if rel:
                hits += 1
                precisions.append(hits / i)
        average_precisions.append(
            sum(precisions) / relevant_total_eligible
            if relevant_total_eligible else 0.0
        )

        for k in ks:
            top = eligible_rels[:k]
            hits_k = sum(top)
            metric_sums[k]["precision"] += hits_k / k
            metric_sums[k]["recall"] += (
                hits_k / relevant_total_eligible
                if relevant_total_eligible else 0.0
            )
            ideal = sorted(eligible_rels, reverse=True)[:k]
            denom = dcg(ideal, k)
            metric_sums[k]["ndcg"] += dcg(top, k) / denom if denom else 0.0

    n = len(groups)
    return {
        "evaluation_type": "real labelled pairwise relevance; rule-based ranking, not ML model accuracy",
        "requests_evaluated": n,
        "candidate_pairs_evaluated": int(len(frame)),
        "eligible_relevant_pairs": eligible_relevant_pairs,
        "requests_with_at_least_one_relevant_candidate": relevant_queries,
        "requests_with_at_least_one_eligible_relevant_candidate": covered,
        "eligible_candidate_coverage": eligible_any / n,
        "relevant_candidate_coverage": covered / relevant_queries if relevant_queries else None,
        "ranking_metric_denominator": "All evaluated requests; relevance denominators for Recall@K and AP include eligible relevant candidates only. Ineligible candidates are excluded from ranking metrics and reflected in coverage.",
        "MRR": sum(reciprocal_ranks) / n,
        "MAP": sum(average_precisions) / n,
        "at_k": {
            str(k): {name: value / n for name, value in vals.items()}
            for k, vals in metric_sums.items()
        },
        "limitations": [
            "Metrics depend on independent relevance adjudication quality.",
            "Observational ranking metrics do not establish clinical benefit or improved care.",
            "Ineligible mentors (opted out or unavailable) are excluded from ranking metrics; their relevance remains visible in the coverage denominator.",
            "No MAE/RMSE: this is a binary relevance ranking task, not regression.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/real/mentor_relevance_pairs.csv")
    parser.add_argument("--output", default="reports/real_matching_metrics.json")
    args = parser.parse_args()
    source = Path(args.input)
    if not source.is_file():
        raise SystemExit(
            f"REAL_DATA_REQUIRED: {source} not found. No metrics generated. "
            "Supply de-identified real request/mentor pairs with independent relevance labels."
        )
    result = evaluate_frame(pd.read_csv(source))
    result["input_file"] = str(source)
    result["data_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
