"""Evaluate the live rule-based mentor ranker on independently labelled real pairs.

Input CSV is deliberately strict. No synthetic examples may be reported as real
performance. The script emits no metrics when the real labelled file is absent.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import math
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
    return parsed


def as_bool(value):
    return str(value).strip().lower() in {"true", "1", "yes"}


def dcg(relevances, k):
    return sum((2 ** int(rel) - 1) / math.log2(i + 2) for i, rel in enumerate(relevances[:k]))


def evaluate_frame(frame, ks=(1, 3, 5)):
    missing = REQUIRED - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("No labelled real matching pairs supplied")
    if frame["is_synthetic"].map(as_bool).any():
        raise ValueError("Synthetic records detected; refusing to label results as real")
    if frame["adjudication_source"].fillna("").astype(str).str.strip().eq("").any():
        raise ValueError("Every pair requires an independent adjudication_source")
    if frame["request_id"].isna().any() or frame["mentor_id"].isna().any():
        raise ValueError("request_id and mentor_id must be populated")
    labels = set(pd.to_numeric(frame["relevance_label"], errors="raise").astype(int).unique())
    if not labels.issubset({0, 1}):
        raise ValueError("relevance_label must be binary 0/1")

    groups = []
    for request_id, group in frame.groupby("request_id", sort=True):
        candidates = []
        for row in group.to_dict("records"):
            request = {
                "specialty": row["request_specialty"],
                "languages": parse_list(row["request_languages"]),
            }
            mentor = {
                "id": str(row["mentor_id"]),
                "specialty": row["mentor_specialty"],
                "languages": parse_list(row["mentor_languages"]),
                "opt_in": as_bool(row["opt_in"]),
                "availability": str(row["availability"]),
            }
            eligible = mentor["opt_in"] and mentor["availability"].casefold() == "available"
            score = score_match(request, mentor)
            candidates.append({
                "mentor_id": str(row["mentor_id"]),
                "score": score if eligible else -1,
                "relevance": int(row["relevance_label"]),
                "eligible": eligible,
            })
        candidates.sort(key=lambda x: (-x["score"], x["mentor_id"]))
        groups.append((str(request_id), candidates))

    metric_sums = {k: {"precision": 0.0, "recall": 0.0, "ndcg": 0.0} for k in ks}
    reciprocal_ranks, average_precisions = [], []
    eligible_any, relevant_queries, covered = 0, 0, 0
    for _, ranked in groups:
        eligible = [x for x in ranked if x["eligible"]]
        relevant_total = sum(x["relevance"] for x in ranked)
        if eligible:
            eligible_any += 1
        if relevant_total:
            relevant_queries += 1
        if any(x["relevance"] for x in eligible):
            covered += 1
        eligible_ranked = [x for x in ranked if x["eligible"]]
        rels = [x["relevance"] for x in eligible_ranked]
        first = next((i + 1 for i, rel in enumerate(rels) if rel), None)
        reciprocal_ranks.append(1.0 / first if first else 0.0)
        hits, precisions = 0, []
        for i, rel in enumerate(rels, 1):
            if rel:
                hits += 1
                precisions.append(hits / i)
        average_precisions.append(sum(precisions) / relevant_total if relevant_total else 0.0)
        for k in ks:
            top = rels[:k]
            hits_k = sum(top)
            metric_sums[k]["precision"] += hits_k / k
            metric_sums[k]["recall"] += hits_k / relevant_total if relevant_total else 0.0
            ideal = sorted(rels, reverse=True)[:k]
            denom = dcg(ideal, k)
            metric_sums[k]["ndcg"] += dcg(top, k) / denom if denom else 0.0

    n = len(groups)
    return {
        "evaluation_type": "real labelled pairwise relevance; rule-based ranking, not ML model accuracy",
        "requests_evaluated": n,
        "candidate_pairs_evaluated": int(len(frame)),
        "requests_with_at_least_one_relevant_candidate": relevant_queries,
        "eligible_candidate_coverage": eligible_any / n,
        "relevant_candidate_coverage": covered / relevant_queries if relevant_queries else None,
        "MRR": sum(reciprocal_ranks) / n,
        "MAP": sum(average_precisions) / n,
        "at_k": {str(k): {name: value / n for name, value in vals.items()}
                 for k, vals in metric_sums.items()},
        "limitations": [
            "Metrics depend on independent relevance adjudication quality.",
            "Observational ranking metrics do not establish clinical benefit or improved care.",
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
    result["data_sha256"] = __import__("hashlib").sha256(source.read_bytes()).hexdigest()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
