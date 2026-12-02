"""Evaluation Engine for Task 1 and Task 2.

Computes real metrics on datasets and exports CSV/JSON reports.
Never fabricates results: un-evaluated baselines or datasets report "Not evaluated".
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import textstat

from backend.safety.engine import validate_instruction_simplification
from ml.inference.rule_baseline import resolve_abbreviation_rule_based, simplify_instruction_rule_based

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_EVAL_DIR = PROJECT_ROOT / "reports" / "evaluation"

READABILITY_LIMITATIONS_NOTE = (
    "Flesch-Kincaid Grade Level is calibrated for standard US English syllable/sentence structures. "
    "For Indian English clinical notes (which retain drug names like 'Pantoprazole' and abbreviations), "
    "FKGL can overestimate difficulty, and it is NOT applicable to Bengali or Hindi scripts."
)


def evaluate_task1_dataset(
    items: list[dict[str, Any]],
    predictor: Callable[[str, str, list[str]], tuple[str | None, bool]],
    model_label: str,
    dataset_label: str,
) -> dict[str, Any]:
    """Evaluate a Task 1 predictor on a dataset (e.g., Indian 100-item test set or MeDAL)."""
    if not items:
        return {"model": model_label, "dataset": dataset_label, "status": "Not evaluated"}

    total = len(items)
    exact_matches = 0
    abstained_count = 0
    per_category: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    failures: list[dict[str, Any]] = []

    for item in items:
        ctx = item["context"]
        abbr = item["abbreviation"]
        cands = item.get("candidates", [])
        expected = item.get("expected") or item.get("expansion")
        cat = item.get("category", "general")

        pred_exp, abstained = predictor(ctx, abbr, cands)
        pred_label = "AMBIGUOUS" if abstained or pred_exp is None else pred_exp
        exp_label = expected or "AMBIGUOUS"

        if abstained:
            abstained_count += 1

        per_category[cat]["total"] += 1
        confusion[exp_label][pred_label] += 1

        is_correct = pred_label.strip().lower() == exp_label.strip().lower()
        if is_correct:
            exact_matches += 1
            per_category[cat]["correct"] += 1
        else:
            failures.append(
                {
                    "id": item.get("id"),
                    "abbreviation": abbr,
                    "category": cat,
                    "expected": exp_label,
                    "predicted": pred_label,
                    "context": ctx,
                }
            )

    cat_accuracy = {
        cat: round(vals["correct"] / vals["total"], 4) if vals["total"] > 0 else 0.0
        for cat, vals in per_category.items()
    }

    return {
        "model": model_label,
        "dataset": dataset_label,
        "status": "evaluated",
        "evaluation_type": "automated",
        "total_items": total,
        "exact_match_accuracy": round(exact_matches / total, 4),
        "exact_matches": exact_matches,
        "abstention_rate": round(abstained_count / total, 4),
        "per_category_accuracy": cat_accuracy,
        "confusion_matrix": {k: dict(v) for k, v in confusion.items()},
        "failure_cases": failures[:25],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def evaluate_task2_dataset(
    items: list[dict[str, Any]],
    simplifier: Callable[[str, str], tuple[str, str]],
    target_language: str,
    model_label: str,
    dataset_label: str,
) -> dict[str, Any]:
    """Evaluate Task 2 simplification + safety preservation + readability."""
    if not items:
        return {"model": model_label, "dataset": dataset_label, "status": "Not evaluated"}

    total = len(items)
    fk_grades: list[float] = []
    num_preserved_rates: list[float] = []
    med_preserved_rates: list[float] = []
    hallucination_count = 0
    omission_count = 0
    warning_omitted_count = 0
    failures: list[dict[str, Any]] = []

    for item in items:
        src = item["instructions"]
        simple_en, translated = simplifier(src, target_language)

        fk = textstat.flesch_kincaid_grade(simple_en) if simple_en.strip() else 0.0
        fk_grades.append(fk)

        safety = validate_instruction_simplification(src, simple_en)
        total_nums = len(safety.preserved_numbers) + len(safety.missing_numbers)
        num_preserved_rates.append(len(safety.preserved_numbers) / total_nums if total_nums else 1.0)

        total_meds = len(safety.preserved_medications) + len(safety.missing_medications)
        med_preserved_rates.append(len(safety.preserved_medications) / total_meds if total_meds else 1.0)

        has_hallucination = any("Unsupported" in v or "Invented" in v for v in safety.violations)
        has_omission = bool(safety.missing_numbers or safety.missing_medications)
        if has_hallucination:
            hallucination_count += 1
        if has_omission:
            omission_count += 1
        if safety.missing_warnings:
            warning_omitted_count += 1

        if not safety.passed or not translated.strip():
            failures.append(
                {
                    "id": item.get("id"),
                    "violations": safety.violations,
                    "warnings": safety.warnings,
                    "simple_english": simple_en,
                }
            )

    return {
        "model": model_label,
        "dataset": dataset_label,
        "target_language": target_language,
        "status": "evaluated",
        "evaluation_type": "automated",
        "clinician_adjudication_status": "Pending manual clinician review",
        "total_items": total,
        "avg_flesch_kincaid_grade": round(sum(fk_grades) / total, 2),
        "readability_limitations": READABILITY_LIMITATIONS_NOTE,
        "numerical_preservation_rate": round(sum(num_preserved_rates) / total, 4),
        "medication_preservation_rate": round(sum(med_preserved_rates) / total, 4),
        "warning_preservation_rate": round(1.0 - (warning_omitted_count / total), 4),
        "hallucination_rate": round(hallucination_count / total, 4),
        "omission_rate": round(omission_count / total, 4),
        "failure_cases": failures[:20],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def run_baseline_c_evaluations() -> dict[str, Any]:
    """Run real automated evaluation of Baseline C (Rule-Based System) on local test sets."""
    indian_path = PROJECT_ROOT / "datasets" / "custom_indian_test" / "indian_clinical_abbreviations_100.json"
    task2_path = PROJECT_ROOT / "datasets" / "processed" / "synthetic_task2_samples.jsonl"

    indian_items = json.loads(indian_path.read_text(encoding="utf-8")) if indian_path.exists() else []
    task2_items = (
        [json.loads(line) for line in task2_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if task2_path.exists()
        else []
    )

    def _rule_pred(ctx: str, abbr: str, cands: list[str]) -> tuple[str | None, bool]:
        res = resolve_abbreviation_rule_based(ctx, abbr, cands)
        return res.expansion, res.abstained

    t1_indian = evaluate_task1_dataset(indian_items, _rule_pred, "Baseline C (Rule-Based)", "Indian Clinical 100")
    t2_bn = evaluate_task2_dataset(task2_items, simplify_instruction_rule_based, "Bengali", "Baseline C (Rule-Based)", "Synthetic Task 2")
    t2_hi = evaluate_task2_dataset(task2_items, simplify_instruction_rule_based, "Hindi", "Baseline C (Rule-Based)", "Synthetic Task 2")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "baselines": {
            "Baseline A (Untrained Qwen2.5-1.5B-Instruct)": {"status": "Not evaluated", "reason": "Run local_llm or Colab notebook 07_model_evaluation.ipynb"},
            "Baseline B (7B-14B Untrained Open-Weight)": {"status": "Not evaluated", "reason": "Requires >8GB GPU environment (e.g. Colab/Kaggle)"},
            "Baseline C (Rule-Based System)": {
                "task1_indian_100": t1_indian,
                "task1_medal": {"status": "Not evaluated", "reason": "Download MeDAL dataset first"},
                "task2_bengali": t2_bn,
                "task2_hindi": t2_hi,
            },
        },
    }
    export_evaluation_report(report)
    return report


def export_evaluation_report(report: dict[str, Any], name: str = "latest_evaluation") -> dict[str, str]:
    """Save evaluation report to JSON and CSV in reports/evaluation/."""
    REPORTS_EVAL_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORTS_EVAL_DIR / f"{name}.json"
    csv_path = REPORTS_EVAL_DIR / f"{name}.csv"

    with json_path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    # Flatten summary rows for CSV
    rows: list[dict[str, Any]] = []
    for baseline_name, payload in report.get("baselines", {}).items():
        if payload.get("status") == "Not evaluated":
            rows.append({"baseline": baseline_name, "benchmark": "all", "status": "Not evaluated", "metric": "", "value": ""})
        else:
            for bench_name, bench_data in payload.items():
                if not isinstance(bench_data, dict):
                    continue
                status = bench_data.get("status", "Not evaluated")
                if status == "Not evaluated":
                    rows.append({"baseline": baseline_name, "benchmark": bench_name, "status": status, "metric": "", "value": ""})
                else:
                    for key in (
                        "exact_match_accuracy",
                        "abstention_rate",
                        "avg_flesch_kincaid_grade",
                        "numerical_preservation_rate",
                        "medication_preservation_rate",
                        "warning_preservation_rate",
                        "hallucination_rate",
                        "omission_rate",
                    ):
                        if key in bench_data:
                            rows.append(
                                {
                                    "baseline": baseline_name,
                                    "benchmark": bench_name,
                                    "status": status,
                                    "metric": key,
                                    "value": bench_data[key],
                                }
                            )

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["baseline", "benchmark", "status", "metric", "value"])
        writer.writeheader()
        writer.writerows(rows)

    return {"json_path": str(json_path), "csv_path": str(csv_path)}
