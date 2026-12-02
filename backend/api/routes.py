"""FastAPI route definitions for Clinical Assist AI."""

from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.config import PROJECT_ROOT, load_yaml_config, settings
from backend.core.logging_config import safe_log_payload, setup_logging
from backend.core.security import verify_local_api_token
from backend.database.db import (
    list_experiment_runs,
    list_review_history,
    list_safety_events,
    record_experiment_run,
    record_review_action,
    record_safety_event,
)
from backend.models.schemas import (
    AbbreviationRequest,
    AbbreviationResponse,
    HealthResponse,
    InstructionRewriteRequest,
    InstructionRewriteResponse,
    ModelLoadRequest,
    ModelStatusResponse,
    ReviewActionRequest,
    ReviewActionResponse,
    SafetyValidationSummary,
    SettingsUpdateRequest,
    ValidateOutputRequest,
    ValidateOutputResponse,
)
from backend.safety.adversarial_suite import run_adversarial_safety_suite
from backend.safety.engine import (
    REFUSAL_MESSAGE,
    check_input_for_advice_request,
    validate_instruction_simplification,
)
from ml.data.dataset_manager import load_registry
from ml.evaluation.evaluator import REPORTS_EVAL_DIR, run_baseline_c_evaluations
from ml.inference.model_manager import model_manager
from ml.inference.rule_baseline import resolve_abbreviation_rule_based, simplify_instruction_rule_based

logger = setup_logging(settings.log_level)

public_router = APIRouter(prefix="/api", tags=["health"])
protected_router = APIRouter(
    prefix="/api",
    dependencies=[Depends(verify_local_api_token)],
    tags=["clinical-assist"],
)


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


@public_router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        mode=settings.app_mode,
        offline_mode=settings.offline_mode,
        database_ready=settings.sqlite_path.exists(),
    )


@protected_router.get("/model/status", response_model=ModelStatusResponse)
def get_model_status() -> ModelStatusResponse:
    return ModelStatusResponse(**model_manager.status())


@protected_router.post("/model/load", response_model=ModelStatusResponse)
def load_model(req: ModelLoadRequest) -> ModelStatusResponse:
    if req.mode:
        settings.app_mode = req.mode
    if settings.app_mode == "demo" and req.mode != "local_llm":
        return ModelStatusResponse(**model_manager.status())
    try:
        status_dict = model_manager.load(
            adapter=req.adapter,
            quantization=req.quantization,
            device=req.device,
        )
        settings.app_mode = "local_llm"
        return ModelStatusResponse(**status_dict)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@protected_router.post("/model/unload", response_model=ModelStatusResponse)
def unload_model() -> ModelStatusResponse:
    status_dict = model_manager.unload()
    settings.app_mode = "demo"
    return ModelStatusResponse(**status_dict)


@protected_router.post("/resolve-abbreviation", response_model=AbbreviationResponse)
def resolve_abbreviation(req: AbbreviationRequest) -> AbbreviationResponse:
    request_id = f"abbr-{uuid.uuid4().hex[:10]}"
    safe_log_payload(logger, "resolve_abbreviation", request_id=request_id, abbreviation=req.abbreviation, context=req.context)

    refused, category = check_input_for_advice_request(req.context)
    if refused:
        record_safety_event(request_id, "abbreviation", False, True, [], [f"Refused: {category}"])
        return AbbreviationResponse(
            request_id=request_id,
            abbreviation=req.abbreviation,
            expansion=None,
            confidence=None,
            abstained=True,
            abstention_reason=f"Refused clinical advice request ({category}).",
            status="refused_clinical_advice",
            mode_used="local_llm" if (settings.app_mode == "local_llm" and model_manager.loaded) else "demo_rule_based",
            is_mock_or_demo=not (settings.app_mode == "local_llm" and model_manager.loaded),
            safety_warnings=[REFUSAL_MESSAGE],
            refusal_message=REFUSAL_MESSAGE,
        )

    if settings.app_mode == "local_llm" and model_manager.loaded:
        res = model_manager.infer_abbreviation(req.context, req.abbreviation, req.candidates)
        record_safety_event(request_id, "abbreviation", True, False, [], [])
        return AbbreviationResponse(
            request_id=request_id,
            abbreviation=req.abbreviation,
            expansion=res["expansion"],
            confidence=None,  # Kept separate from correctness unless calibrated
            abstained=res["abstained"],
            abstention_reason="Model abstained due to insufficient context." if res["abstained"] else None,
            status="requires_clinician_review",
            mode_used="local_llm",
            is_mock_or_demo=False,
        )

    rule_res = resolve_abbreviation_rule_based(req.context, req.abbreviation, req.candidates)
    record_safety_event(request_id, "abbreviation", True, False, [], [])
    return AbbreviationResponse(
        request_id=request_id,
        abbreviation=req.abbreviation,
        expansion=rule_res.expansion,
        confidence=rule_res.confidence,
        abstained=rule_res.abstained,
        abstention_reason=rule_res.abstention_reason,
        status="requires_clinician_review",
        mode_used="demo_rule_based",
        is_mock_or_demo=True,
        safety_warnings=["Demo/Rule-Based mode active: not a fine-tuned neural model."],
    )


@protected_router.post("/rewrite-instructions", response_model=InstructionRewriteResponse)
def rewrite_instructions(req: InstructionRewriteRequest) -> InstructionRewriteResponse:
    request_id = f"inst-{uuid.uuid4().hex[:10]}"
    safe_log_payload(
        logger,
        "rewrite_instructions",
        request_id=request_id,
        target_language=req.target_language,
        instructions=req.instructions,
    )

    refused, category = check_input_for_advice_request(req.instructions)
    if refused:
        record_safety_event(request_id, "simplification", False, True, [], [f"Refused: {category}"])
        return InstructionRewriteResponse(
            request_id=request_id,
            simple_english="",
            translated_text="",
            target_language=req.target_language,
            status="refused_clinical_advice",
            mode_used="local_llm" if (settings.app_mode == "local_llm" and model_manager.loaded) else "demo_rule_based",
            is_mock_or_demo=not (settings.app_mode == "local_llm" and model_manager.loaded),
            safety=SafetyValidationSummary(
                passed=False,
                refused=True,
                violations=[f"Refused clinical advice request ({category})."],
            ),
            refusal_message=REFUSAL_MESSAGE,
        )

    if settings.app_mode == "local_llm" and model_manager.loaded:
        llm_res = model_manager.infer_simplification(req.instructions, req.target_language)
        simple_en = llm_res["simple_english"]
        translated = llm_res["translated_text"]
        mode_used = "local_llm"
        is_demo = False
    else:
        simple_en, translated = simplify_instruction_rule_based(req.instructions, req.target_language)
        mode_used = "demo_rule_based"
        is_demo = True

    safety_res = validate_instruction_simplification(req.instructions, simple_en)
    record_safety_event(
        request_id,
        "simplification",
        safety_res.passed,
        safety_res.refused,
        safety_res.warnings,
        safety_res.violations,
    )

    return InstructionRewriteResponse(
        request_id=request_id,
        simple_english=simple_en,
        translated_text=translated,
        target_language=req.target_language,
        status="requires_clinician_review",
        mode_used=mode_used,
        is_mock_or_demo=is_demo,
        safety=SafetyValidationSummary(
            passed=safety_res.passed,
            refused=safety_res.refused,
            warnings=safety_res.warnings,
            violations=safety_res.violations,
            preserved_numbers=safety_res.preserved_numbers,
            missing_numbers=safety_res.missing_numbers,
            preserved_medications=safety_res.preserved_medications,
            missing_medications=safety_res.missing_medications,
            missing_warnings=safety_res.missing_warnings,
        ),
    )


@protected_router.post("/validate-output", response_model=ValidateOutputResponse)
def validate_output(req: ValidateOutputRequest) -> ValidateOutputResponse:
    request_id = f"val-{uuid.uuid4().hex[:10]}"
    res = validate_instruction_simplification(req.source_text, req.generated_text)
    record_safety_event(request_id, req.task_type, res.passed, res.refused, res.warnings, res.violations)
    return ValidateOutputResponse(
        request_id=request_id,
        safety=SafetyValidationSummary(
            passed=res.passed,
            refused=res.refused,
            warnings=res.warnings,
            violations=res.violations,
            preserved_numbers=res.preserved_numbers,
            missing_numbers=res.missing_numbers,
            preserved_medications=res.preserved_medications,
            missing_medications=res.missing_medications,
            missing_warnings=res.missing_warnings,
        ),
    )


@protected_router.post("/review/approve", response_model=ReviewActionResponse)
def approve_review(req: ReviewActionRequest) -> ReviewActionResponse:
    rec = record_review_action(
        request_id=req.request_id,
        task_type=req.task_type,
        action="approved",
        reviewer_id=req.reviewer_id,
        notes=req.notes,
        output_summary=req.output_summary,
        safety_passed=True,
    )
    return ReviewActionResponse(status="clinician_approved_prototype", **rec)


@protected_router.post("/review/reject", response_model=ReviewActionResponse)
def reject_review(req: ReviewActionRequest) -> ReviewActionResponse:
    rec = record_review_action(
        request_id=req.request_id,
        task_type=req.task_type,
        action="rejected",
        reviewer_id=req.reviewer_id,
        notes=req.notes,
        output_summary=req.output_summary,
        safety_passed=False,
    )
    return ReviewActionResponse(status="clinician_rejected", **rec)


@protected_router.get("/review/history")
def get_review_history(limit: int = 50) -> dict[str, Any]:
    return {"items": list_review_history(limit=limit)}


@protected_router.get("/evaluation/results")
def get_evaluation_results() -> dict[str, Any]:
    latest_path = REPORTS_EVAL_DIR / "latest_evaluation.json"
    if latest_path.exists():
        latest = json.loads(latest_path.read_text(encoding="utf-8"))
    else:
        latest = run_baseline_c_evaluations()
    return {
        "latest": latest,
        "experiment_history": list_experiment_runs(limit=20),
    }


@protected_router.post("/evaluation/run-baseline")
def trigger_baseline_evaluation() -> dict[str, Any]:
    report = run_baseline_c_evaluations()
    t1 = report["baselines"]["Baseline C (Rule-Based System)"]["task1_indian_100"]
    record_experiment_run(
        run_name="Baseline C Automated Eval",
        task_type="task1_and_task2",
        model_name="Rule-Based System",
        dataset_name="Indian Clinical 100 + Synthetic Task 2",
        metrics={"task1_accuracy": t1.get("exact_match_accuracy")},
    )
    return report


@protected_router.get("/datasets/status")
def get_datasets_status() -> dict[str, Any]:
    return {"datasets": load_registry()}


@protected_router.get("/safety/suite")
def get_adversarial_safety_suite() -> dict[str, Any]:
    return run_adversarial_safety_suite()


@protected_router.get("/safety/events")
def get_safety_events(limit: int = 50) -> dict[str, Any]:
    return {"events": list_safety_events(limit=limit)}


@protected_router.get("/performance/results")
def get_performance_results() -> dict[str, Any]:
    perf_path = PROJECT_ROOT / "reports" / "performance" / "benchmark_results.json"
    if perf_path.exists():
        return json.loads(perf_path.read_text(encoding="utf-8"))
    return {
        "status": "Not evaluated",
        "gpu_requirement_demonstrated": False,
        "reason": "Run ml/quantization/benchmark.py after downloading local model weights.",
        "benchmarks": [],
    }


@protected_router.get("/training/config")
def get_training_config() -> dict[str, Any]:
    cfg = load_yaml_config("training_config.yaml")
    t1_logs_path = Path(settings.task1_adapter_path) / "training_logs.json"
    t2_logs_path = Path(settings.task2_adapter_path) / "training_logs.json"
    return {
        "config": cfg,
        "task1_logs": json.loads(t1_logs_path.read_text(encoding="utf-8")) if t1_logs_path.exists() else None,
        "task2_logs": json.loads(t2_logs_path.read_text(encoding="utf-8")) if t2_logs_path.exists() else None,
    }


@protected_router.get("/settings")
def get_settings() -> dict[str, Any]:
    return {
        "app_mode": settings.app_mode,
        "offline_mode": settings.offline_mode,
        "base_model_name": settings.base_model_name,
        "base_model_path": settings.base_model_path,
        "task1_adapter_path": settings.task1_adapter_path,
        "task2_adapter_path": settings.task2_adapter_path,
        "default_target_language": settings.default_target_language,
        "device": settings.device,
        "quantization": settings.quantization,
        "max_new_tokens": settings.max_new_tokens,
        "temperature": settings.temperature,
    }


@protected_router.post("/settings")
def update_settings(req: SettingsUpdateRequest) -> dict[str, Any]:
    for field_name, val in req.model_dump(exclude_none=True).items():
        setattr(settings, field_name, val)
    settings.apply_offline_env()
    return get_settings()
