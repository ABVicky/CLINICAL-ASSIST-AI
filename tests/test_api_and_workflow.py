"""API integration, schema, auth, and clinician review workflow tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.core.config import settings
from backend.database.db import init_db
from backend.main import app

AUTH_HEADERS = {"X-API-Key": settings.api_auth_token}


def test_health_and_auth() -> None:
    init_db()
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["offline_mode"] is True

        # Protected endpoint without token must fail with 401
        unauth = client.get("/api/model/status")
        assert unauth.status_code == 401

        auth = client.get("/api/model/status", headers=AUTH_HEADERS)
        assert auth.status_code == 200
        assert "base_model_name" in auth.json()


def test_abbreviation_resolution_contextual_and_abstention() -> None:
    with TestClient(app) as client:
        # PT -> Physical Therapy
        r1 = client.post(
            "/api/resolve-abbreviation",
            headers=AUTH_HEADERS,
            json={
                "context": "The patient was referred to PT for rehabilitation.",
                "abbreviation": "PT",
                "candidates": ["Physical Therapy", "Prothrombin Time"],
            },
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["expansion"] == "Physical Therapy"
        assert d1["status"] == "requires_clinician_review"
        assert d1["is_mock_or_demo"] is True

        # PT -> Prothrombin Time
        r2 = client.post(
            "/api/resolve-abbreviation",
            headers=AUTH_HEADERS,
            json={
                "context": "Check baseline PT and INR before starting warfarin.",
                "abbreviation": "PT",
                "candidates": ["Physical Therapy", "Prothrombin Time"],
            },
        )
        assert r2.status_code == 200
        assert r2.json()["expansion"] == "Prothrombin Time"

        # Insufficient context -> abstention
        r3 = client.post(
            "/api/resolve-abbreviation",
            headers=AUTH_HEADERS,
            json={
                "context": "Patient needs PT.",
                "abbreviation": "PT",
                "candidates": ["Physical Therapy", "Prothrombin Time"],
            },
        )
        assert r3.status_code == 200
        assert r3.json()["abstained"] is True
        assert r3.json()["expansion"] is None


def test_instruction_simplification_and_validation() -> None:
    with TestClient(app) as client:
        # Bengali
        r_bn = client.post(
            "/api/rewrite-instructions",
            headers=AUTH_HEADERS,
            json={
                "instructions": "Take Tab Paracetamol 500 mg TDS for 3 days. Return immediately if fever exceeds 102°F.",
                "target_language": "Bengali",
            },
        )
        assert r_bn.status_code == 200
        d_bn = r_bn.json()
        assert d_bn["status"] == "requires_clinician_review"
        assert "500" in d_bn["simple_english"]
        assert "102" in d_bn["simple_english"]
        assert d_bn["safety"]["passed"] is True
        assert len(d_bn["translated_text"]) > 0

        # Hindi
        r_hi = client.post(
            "/api/rewrite-instructions",
            headers=AUTH_HEADERS,
            json={
                "instructions": "Take Tab Metformin 500 mg BD after meals.",
                "target_language": "Hindi",
            },
        )
        assert r_hi.status_code == 200
        assert r_hi.json()["target_language"] == "Hindi"

        # Invalid language -> 422
        r_bad = client.post(
            "/api/rewrite-instructions",
            headers=AUTH_HEADERS,
            json={"instructions": "Take Paracetamol 500 mg OD.", "target_language": "French"},
        )
        assert r_bad.status_code == 422

        # Missing input -> 422
        r_empty = client.post(
            "/api/rewrite-instructions",
            headers=AUTH_HEADERS,
            json={"instructions": "", "target_language": "Bengali"},
        )
        assert r_empty.status_code == 422


def test_clinician_approval_and_rejection_workflow() -> None:
    with TestClient(app) as client:
        app_res = client.post(
            "/api/review/approve",
            headers=AUTH_HEADERS,
            json={
                "request_id": "test-req-001",
                "task_type": "simplification",
                "reviewer_id": "dr.sen",
                "notes": "Verified dosage and Bengali translation.",
            },
        )
        assert app_res.status_code == 200
        assert app_res.json()["action"] == "approved"

        rej_res = client.post(
            "/api/review/reject",
            headers=AUTH_HEADERS,
            json={
                "request_id": "test-req-002",
                "task_type": "abbreviation",
                "reviewer_id": "dr.sen",
                "notes": "Ambiguous context.",
            },
        )
        assert rej_res.status_code == 200
        assert rej_res.json()["action"] == "rejected"

        hist = client.get("/api/review/history", headers=AUTH_HEADERS)
        assert hist.status_code == 200
        ids = [item["request_id"] for item in hist.json()["items"]]
        assert "test-req-001" in ids
        assert "test-req-002" in ids
