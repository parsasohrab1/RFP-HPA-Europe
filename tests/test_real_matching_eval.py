import pandas as pd
import pytest
from scripts.evaluate_real_matching import evaluate_frame


def _frame():
    return pd.DataFrame([
        {"request_id":"R1","mentor_id":"M1","request_specialty":"Cardiology",
         "mentor_specialty":"Cardiology","request_languages":'["English"]',
         "mentor_languages":'["English"]',"opt_in":True,"availability":"available",
         "relevance_label":1,"is_synthetic":False,"adjudication_source":"independent_panel"},
        {"request_id":"R1","mentor_id":"M2","request_specialty":"Cardiology",
         "mentor_specialty":"Neurology","request_languages":'["English"]',
         "mentor_languages":'["French"]',"opt_in":True,"availability":"available",
         "relevance_label":0,"is_synthetic":False,"adjudication_source":"independent_panel"},
    ])


def test_real_matching_metrics_are_computed_from_adjudicated_pairs():
    result = evaluate_frame(_frame())
    assert result["requests_evaluated"] == 1
    assert result["candidate_pairs_evaluated"] == 2
    assert result["MRR"] == 1.0
    assert result["at_k"]["1"]["precision"] == 1.0
    assert result["at_k"]["1"]["recall"] == 1.0


def test_synthetic_rows_are_rejected():
    frame = _frame()
    frame.loc[0, "is_synthetic"] = True
    with pytest.raises(ValueError, match="Synthetic"):
        evaluate_frame(frame)


def test_missing_adjudication_provenance_is_rejected():
    frame = _frame()
    frame.loc[0, "adjudication_source"] = ""
    with pytest.raises(ValueError, match="adjudication_source"):
        evaluate_frame(frame)
