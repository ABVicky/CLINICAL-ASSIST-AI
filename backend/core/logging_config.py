"""Privacy-preserving logging configuration.

Never logs raw clinical text or patient-like content; records metadata and hashes only.
"""

from __future__ import annotations

import hashlib
import logging
import sys
from typing import Any


def redact_clinical_text(text: str) -> str:
    """Return a non-reversible SHA-256 prefix and length instead of raw clinical text."""
    if not text:
        return "<empty>"
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    return f"<redacted len={len(text)} sha256={digest}>"


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure application logger with clean formatting."""
    logger = logging.getLogger("clinical_assist")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False
    return logger


def safe_log_payload(logger: logging.Logger, event: str, **metadata: Any) -> None:
    """Log an event with sanitized metadata fields."""
    sanitized = {}
    for k, v in metadata.items():
        if k in {"context", "instructions", "simple_english", "translated_text", "text", "prompt"} and isinstance(v, str):
            sanitized[k] = redact_clinical_text(v)
        else:
            sanitized[k] = v
    logger.info("%s | %s", event, sanitized)
