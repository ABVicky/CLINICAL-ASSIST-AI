"""Centralized configuration for Clinical Assist AI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and YAML configs."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Clinical Assist AI"
    app_version: str = "0.1.0"
    app_mode: Literal["demo", "local_llm"] = Field(default="demo")
    offline_mode: bool = Field(default=True)

    api_host: str = Field(default="127.0.0.1")
    api_port: int = Field(default=8000)
    log_level: str = Field(default="INFO")
    api_auth_token: str = Field(default="clinical-assist-local-dev-token")

    database_url: str = Field(default=f"sqlite:///{PROJECT_ROOT / 'clinical_assist.db'}")

    base_model_name: str = Field(default="Qwen/Qwen2.5-1.5B-Instruct")
    base_model_path: str = Field(default=str(PROJECT_ROOT / "models/base/Qwen2.5-1.5B-Instruct"))
    task1_adapter_path: str = Field(default=str(PROJECT_ROOT / "models/task1/abbreviation_lora"))
    task2_adapter_path: str = Field(default=str(PROJECT_ROOT / "models/task2/simplification_lora"))

    device: Literal["auto", "cuda", "mps", "cpu"] = Field(default="auto")
    quantization: Literal["none", "4bit", "8bit"] = Field(default="none")
    max_new_tokens: int = Field(default=512, ge=32, le=2048)
    temperature: float = Field(default=0.1, ge=0.0, le=1.5)
    default_target_language: Literal["Bengali", "Hindi"] = Field(default="Bengali")

    def apply_offline_env(self) -> None:
        """Enforce Hugging Face offline environment variables when offline_mode is enabled."""
        if self.offline_mode:
            os.environ["HF_HUB_OFFLINE"] = "1"
            os.environ["TRANSFORMERS_OFFLINE"] = "1"
            os.environ["HF_DATASETS_OFFLINE"] = "1"
        else:
            os.environ.pop("HF_HUB_OFFLINE", None)
            os.environ.pop("TRANSFORMERS_OFFLINE", None)
            os.environ.pop("HF_DATASETS_OFFLINE", None)

    @property
    def sqlite_path(self) -> Path:
        """Return resolved filesystem path for SQLite database."""
        prefix = "sqlite:///"
        raw = self.database_url
        if raw.startswith(prefix):
            p = Path(raw[len(prefix):])
            return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()
        return (PROJECT_ROOT / "clinical_assist.db").resolve()


def load_yaml_config(filename: str) -> dict[str, Any]:
    """Load a YAML configuration file from the configs/ directory."""
    path = PROJECT_ROOT / "configs" / filename
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data if isinstance(data, dict) else {}


settings = Settings()
settings.apply_offline_env()
