"""SQLite database management for clinician reviews, safety flags, and experiment logs."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from backend.core.config import settings


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_db_path() -> Path:
    return settings.sqlite_path


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Create SQLite tables if they do not exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS review_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL,
                task_type TEXT NOT NULL,
                action TEXT NOT NULL,
                reviewer_id TEXT NOT NULL,
                notes TEXT,
                input_hash TEXT,
                output_summary TEXT,
                safety_passed INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS safety_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL,
                task_type TEXT NOT NULL,
                passed INTEGER NOT NULL,
                refused INTEGER NOT NULL DEFAULT 0,
                warnings_json TEXT NOT NULL,
                violations_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS experiment_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_name TEXT NOT NULL,
                task_type TEXT NOT NULL,
                model_name TEXT NOT NULL,
                dataset_name TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )


def record_review_action(
    request_id: str,
    task_type: str,
    action: str,
    reviewer_id: str,
    notes: str | None = None,
    input_hash: str | None = None,
    output_summary: str | None = None,
    safety_passed: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Record a clinician approval or rejection in the prototype audit log."""
    created_at = _utc_now()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO review_audit_log
            (request_id, task_type, action, reviewer_id, notes, input_hash, output_summary, safety_passed, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                task_type,
                action,
                reviewer_id,
                notes,
                input_hash,
                output_summary,
                1 if safety_passed else 0,
                created_at,
            ),
        )
        row_id = cursor.lastrowid
    return {
        "id": row_id,
        "request_id": request_id,
        "task_type": task_type,
        "action": action,
        "reviewer_id": reviewer_id,
        "notes": notes,
        "safety_passed": safety_passed,
        "created_at": created_at,
        "disclaimer": "Prototype audit log only. Approval does not certify clinical safety.",
    }


def list_review_history(limit: int = 50, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM review_audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def record_safety_event(
    request_id: str,
    task_type: str,
    passed: bool,
    refused: bool,
    warnings: list[str],
    violations: list[str],
    db_path: Path | None = None,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO safety_audit_log
            (request_id, task_type, passed, refused, warnings_json, violations_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                task_type,
                1 if passed else 0,
                1 if refused else 0,
                json.dumps(warnings),
                json.dumps(violations),
                _utc_now(),
            ),
        )


def list_safety_events(limit: int = 50, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM safety_audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    results = []
    for r in rows:
        item = dict(r)
        item["warnings"] = json.loads(item.pop("warnings_json", "[]"))
        item["violations"] = json.loads(item.pop("violations_json", "[]"))
        item["passed"] = bool(item["passed"])
        item["refused"] = bool(item["refused"])
        results.append(item)
    return results


def record_experiment_run(
    run_name: str,
    task_type: str,
    model_name: str,
    dataset_name: str,
    metrics: dict[str, Any],
    db_path: Path | None = None,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO experiment_runs (run_name, task_type, model_name, dataset_name, metrics_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (run_name, task_type, model_name, dataset_name, json.dumps(metrics), _utc_now()),
        )
        return int(cursor.lastrowid)


def list_experiment_runs(limit: int = 25, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM experiment_runs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    results = []
    for r in rows:
        item = dict(r)
        item["metrics"] = json.loads(item.pop("metrics_json", "{}"))
        results.append(item)
    return results
