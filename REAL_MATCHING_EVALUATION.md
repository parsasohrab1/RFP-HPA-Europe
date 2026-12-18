# Real-data mentor-ranking evaluation protocol

## Why this is not an ML accuracy report

CareBridge currently uses a deterministic rule-based ranking score. Its 0–100 score is a design weight, not a probability or accuracy. The repository currently has no approved, independently adjudicated real request/mentor relevance dataset, so no empirical ranking metric can yet be reported.

## Required input

Place a de-identified CSV at `data/real/mentor_relevance_pairs.csv`. One row represents one candidate mentor for one real mentorship request. Required columns:

| Column | Meaning |
|---|---|
| request_id | Stable pseudonymous request key |
| mentor_id | Stable pseudonymous mentor key |
| request_specialty | Requested specialty |
| mentor_specialty | Mentor's declared specialty |
| request_languages | JSON array of requested languages |
| mentor_languages | JSON array of mentor languages |
| opt_in | Explicit consent to be discoverable (true/false) |
| availability | Current availability; only "available" is eligible |
| relevance_label | Independent adjudication: 1 relevant, 0 not relevant |
| is_synthetic | Must be false for every row |
| adjudication_source | Non-empty panel/protocol identifier; no personal identifiers |

Do not place names, emails, phone numbers, patient identifiers, or sensitive clinical information in this file. Ensure documented lawful basis, consent/approval, de-identification, access controls and data-use permissions before ingestion.

## Run

```bash
python scripts/evaluate_real_matching.py --input data/real/mentor_relevance_pairs.csv
```

The evaluator refuses missing labels, missing provenance, empty input, and any synthetic rows. It reports request and pair denominators, eligible/relevant coverage, MRR, MAP, Precision@K, Recall@K and NDCG@K. It records the input SHA-256 for reproducibility.

## Interpretation

These are ranking metrics against independent relevance judgments, not clinical outcomes. Ranking metrics are computed only over eligible mentors (explicit opt-in and currently available). Relevant but ineligible mentors remain in the overall relevance-coverage denominator and are reported separately; they are not treated as rankable candidates. Recall@K and average-precision denominators use eligible relevant candidates. The evaluator rejects duplicate request/mentor pairs and invalid boolean values. If enough real data exist, add request-level temporal or institution-level holdouts before model/rule changes. Compare the current rule baseline against candidate alternatives on the same held-out requests; do not optimize on the test requests. MAE/RMSE are not appropriate for binary relevance ranking.

## Current status

The evaluator and tests are committed. No real labelled pair file was present in the repository at implementation time; therefore it generates no real performance metrics. A real outcome dataset is required before changing weights or claiming improvement.
