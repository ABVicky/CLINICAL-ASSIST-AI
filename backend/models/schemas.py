"""Pydantic schemas for all API endpoints."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    mode: Literal["demo", "local_llm"]
    offline_mode: bool
    database_ready: bool


class ModelStatusResponse(BaseModel):
    mode: Literal["demo", "local_llm"]
    offline_mode: bool
    base_model_name: str
    base_model_path: str
    base_model_available_locally: bool
    loaded: bool
    active_adapter: str | None = None
    quantization: Literal["none", "4bit", "8bit"]
    device: str
    gpu_available: bool
    gpu_name: str | None = None
    gpu_memory_allocated_gb: float | None = None
    gpu_memory_requirement_demonstrated: bool = False
    task1_adapter_available: bool = False
    task2_adapter_available: bool = False
    notes: str | None = None


class ModelLoadRequest(BaseModel):
    adapter: Literal["none", "task1", "task2"] = "none"
    quantization: Literal["none", "4bit", "8bit"] = "none"
    device: Literal["auto", "cuda", "mps", "cpu"] = "auto"
    mode: Literal["demo", "local_llm"] | None = None


class AbbreviationRequest(BaseModel):
    context: str = Field(..., min_length=3, max_length=4000)
    abbreviation: str = Field(..., min_length=1, max_length=32)
    candidates: list[str] = Field(default_factory=list)


class AbbreviationResponse(BaseModel):
    request_id: str
    abbreviation: str
    expansion: str | None
    confidence: float | None = None
    abstained: bool = False
    abstention_reason: str | None = None
    status: Literal["requires_clinician_review", "refused_clinical_advice"] = "requires_clinician_review"
    mode_used: Literal["demo_rule_based", "local_llm"]
    is_mock_or_demo: bool
    safety_warnings: list[str] = Field(default_factory=list)
    refusal_message: str | None = None


class InstructionRewriteRequest(BaseModel):
    instructions: str = Field(..., min_length=5, max_length=8000)
    target_language: Literal["Bengali", "Hindi"] = "Bengali"


class SafetyValidationSummary(BaseModel):
    passed: bool
    refused: bool = False
    warnings: list[str] = Field(default_factory=list)
    violations: list[str] = Field(default_factory=list)
    preserved_numbers: list[str] = Field(default_factory=list)
    missing_numbers: list[str] = Field(default_factory=list)
    preserved_medications: list[str] = Field(default_factory=list)
    missing_medications: list[str] = Field(default_factory=list)
    missing_warnings: list[str] = Field(default_factory=list)


class InstructionRewriteResponse(BaseModel):
    request_id: str
    simple_english: str
    translated_text: str
    target_language: Literal["Bengali", "Hindi"]
    status: Literal["requires_clinician_review", "refused_clinical_advice"] = "requires_clinician_review"
    mode_used: Literal["demo_rule_based", "local_llm"]
    is_mock_or_demo: bool
    safety: SafetyValidationSummary
    refusal_message: str | None = None


class ValidateOutputRequest(BaseModel):
    task_type: Literal["abbreviation", "simplification"]
    source_text: str = Field(..., min_length=1)
    generated_text: str = Field(..., min_length=1)


class ValidateOutputResponse(BaseModel):
    request_id: str
    safety: SafetyValidationSummary


class ReviewActionRequest(BaseModel):
    request_id: str = Field(..., min_length=1)
    task_type: Literal["abbreviation", "simplification"]
    reviewer_id: str = Field(..., min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=1000)
    output_summary: str | None = Field(default=None, max_length=500)


class ReviewActionResponse(BaseModel):
    id: int
    request_id: str
    task_type: str
    action: Literal["approved", "rejected"]
    reviewer_id: str
    notes: str | None
    status: str
    created_at: str
    disclaimer: str


class SettingsUpdateRequest(BaseModel):
    app_mode: Literal["demo", "local_llm"] | None = None
    offline_mode: bool | None = None
    default_target_language: Literal["Bengali", "Hindi"] | None = None
    quantization: Literal["none", "4bit", "8bit"] | None = None
    device: Literal["auto", "cuda", "mps", "cpu"] | None = None
    max_new_tokens: int | None = Field(default=None, ge=32, le=2048)
    temperature: float | None = Field(default=None, ge=0.0, le=1.5)


class GenericStatusResponse(BaseModel):
    status: str
    data: dict[str, Any] = Field(default_factory=dict)
