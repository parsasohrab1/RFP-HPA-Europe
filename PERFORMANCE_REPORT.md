# CareBridge Commons — Performance Evaluation Report

**Evaluation snapshot:** 2026-12-18  
**Branch:** `main`  
**Scope:** Real open aggregate health indicators and rule-based peer-mentor matching.

## 1. What is actually implemented

The current mentor-matching implementation is deterministic and rule-based, not a trained machine-learning model. It assigns up to 100 points:
- Specialty match: 50
- At least one shared language: 25
- Explicit mentor opt-in: 15
- Currently available: 10

Only mentors who opted in, are marked available, and have an ID are eligible. The result is a peer-learning suggestion requiring local approval; it is not clinical triage, diagnosis, care assignment or a measured clinical outcome.

## 2. Real data status

The repository documents World Bank aggregate health indicators and WHO Global Health Observatory as intended open-data sources. The World Bank retrieval script writes `data/open/world_bank_health_indicators.csv`; however, the current tracked repository tree does not contain this downloaded output. The current CI workflow runs the synthetic case generator and tests; it does not run the World Bank or WHO retrieval scripts.

The documented World Bank indicators are country-level life expectancy, health expenditure and physician-density context. They are not patient records, mentor outcomes, labeled matching examples or ground truth for ranking quality. The WHO retrieval source is also documented, but no downloaded WHO data artifact or model-evaluation dataset is present in the tracked tree.

The app's overview explicitly labels generated case requests as synthetic. The open-indicators endpoint reports the World Bank file's record count if that file exists; it does not establish model accuracy.

## 3. Performance metrics

| Metric | Result | Reason |
|---|---|---|
| MAE | Not applicable / not measured | No regression target or observed outcome labels |
| RMSE | Not applicable / not measured | No regression target or observed outcome labels |
| Accuracy | Not measured | No adjudicated correct/incorrect match labels |
| Precision / Recall / F1 | Not measured | No labeled relevance or successful-match outcomes |
| NDCG / MAP / MRR | Not measured | No ground-truth ranked relevance judgments |
| Coverage | Not measured on real cases | No verified real request/mentor evaluation cohort |
| Rule score range | 0–100 by design | Deterministic weighted rules, not empirical performance |

These are intentional unavailable values, not zeroes. The rule score is a design score and must not be presented as a probability, accuracy percentage or validated ranking quality.

## 4. What is needed for a valid real-data evaluation

1. Execute and archive the WHO and World Bank ingestion with retrieval timestamps, source URLs, schema, row counts, null rates and file hashes. Keep aggregate indicators separate from person-level matching data.
2. Collect an approved, de-identified, consented real evaluation set of mentorship requests and eligible mentor profiles, including independently adjudicated relevance judgments and observed outcomes (for example, accepted invitations or completed sessions).
3. Pre-register train/validation/test partitions and prevent the same mentor or request from leaking across partitions where applicable.
4. Evaluate ranking with Precision@K, Recall@K, NDCG@K, MAP/MRR, coverage, eligible-result rate and calibration only if a probabilistic model is later introduced. Report denominators and confidence intervals.
5. Keep the current deterministic rule-based score as a transparent baseline. Do not claim that aggregate WHO/World Bank country indicators validate mentor ranking.

## 5. Current conclusion

No defensible real-data MAE, RMSE, accuracy, F1 or ranking-quality score can be extracted from the currently tracked CareBridge data and implementation. The current implementation has rule weights and software tests, but no real labeled matching outcomes. A strict evaluator is now available at scripts/evaluate_real_matching.py; it calculates MRR, MAP, Precision@K, Recall@K, NDCG@K and coverage only from de-identified, independently adjudicated real request/mentor pairs, and rejects synthetic rows. Its input schema and run instructions are documented in REAL_MATCHING_EVALUATION.md. No real labelled pair file was present when this evaluator was added, so no real metrics are claimed. The latest CI workflow validates code/tests and generates synthetic demonstration requests; it does not train or evaluate a model on downloaded WHO/World Bank data.

No performance number is fabricated or substituted with a synthetic-data result.
