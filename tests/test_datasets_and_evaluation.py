"""Dataset preprocessing, Indian 100-item test set, and evaluation export tests."""

from __future__ import annotations

import json
from pathlib import Path

from ml.evaluation.evaluator import REPORTS_EVAL_DIR, run_baseline_c_evaluations
from ml.evaluation.selective_prediction import (
    apply_temperature_calibration,
    fit_temperature_scaler,
    precision_coverage_curve,
)
from ml.preprocessing.cleaner import check_contamination, clean_and_deduplicate, split_dataset


def test_preprocessing_cleaning_dedup_and_contamination() -> None:
    records = [
        {"context": "Patient referred to PT for post-stroke gait rehab."},
        {"context": "Patient referred to PT for post-stroke gait rehab."},  # exact dup
        {"context": "Check PT and INR before warfarin dosing."},
        {"context": "PT."},  # short -> flagged for review, not silently dropped
    ]
    cleaned, report = clean_and_deduplicate(records, text_key="context")
    assert report.exact_duplicates_removed == 1
    assert report.flagged_for_review == 1
    assert any(r.get("needs_review") is True for r in cleaned)

    train_s, val_s, test_s = split_dataset(cleaned, train_ratio=0.5, val_ratio=0.25, seed=42)
    assert len(train_s) + len(val_s) + len(test_s) == len(cleaned)

    leak = check_contamination(train_s, train_s, text_key="context")
    assert leak["clean"] is False
    assert leak["exact_leakage_count"] >= 1


def test_indian_100_dataset_and_evaluation_export() -> None:
    indian_path = Path("datasets/custom_indian_test/indian_clinical_abbreviations_100.json")
    assert indian_path.exists()
    items = json.loads(indian_path.read_text(encoding="utf-8"))
    assert len(items) == 100

    report = run_baseline_c_evaluations()
    t1 = report["baselines"]["Baseline C (Rule-Based System)"]["task1_indian_100"]
    assert t1["total_items"] == 100
    assert t1["exact_match_accuracy"] > 0.80
    assert (REPORTS_EVAL_DIR / "latest_evaluation.json").exists()
    assert (REPORTS_EVAL_DIR / "latest_evaluation.csv").exists()


def test_selective_prediction_calibration() -> None:
    scores = [0.9, 0.85, 0.6, 0.4, 0.95]
    labels = [1, 1, 0, 0, 1]
    temp = fit_temperature_scaler(scores, labels)
    assert temp > 0
    cal = [apply_temperature_calibration(s, temp) for s in scores]
    curve = precision_coverage_curve(cal, labels)
    assert len(curve) > 0
    assert curve[0]["coverage"] == 1.0
