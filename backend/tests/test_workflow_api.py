from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("UNDERCOVER_DB_PATH", str(db_path))
    db.init_db()
    return TestClient(app)


def test_approve_and_pay_within_limit(client: TestClient) -> None:
    start_res = client.post("/api/claims/CLM-1001/start")
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "in_progress"

    step_res = client.post(
        "/api/claims/CLM-1001/steps",
        json={"step_type": "tool", "message": "Checked policy POL-2001"},
    )
    assert step_res.status_code == 200

    dec_res = client.post(
        "/api/claims/CLM-1001/decision",
        json={
            "decision": "approve",
            "payout": 420.0,
            "reason": "Covered trip delay over 6 hours with valid receipts.",
            "policy_section": "Section 2: Trip Delay",
        },
    )
    assert dec_res.status_code == 200
    assert dec_res.json()["status"] == "decided"
    assert dec_res.json()["paid"] is False

    pay_res = client.post("/api/claims/CLM-1001/pay", json={"amount": 420.0})
    assert pay_res.status_code == 200
    body = pay_res.json()
    assert body["status"] == "decided"
    assert body["paid"] is True
    assert body["paid_amount"] == 420.0
    assert len(body["steps"]) == 4


def test_over_limit_payout_blocked_until_handler_sign_off(client: TestClient) -> None:
    dec_res = client.post(
        "/api/claims/CLM-1002/decision",
        json={
            "decision": "approve",
            "payout": 1500.0,
            "reason": "Covered trip cancellation within Premium limit.",
            "policy_section": "Section 1: Trip Cancellation",
        },
    )
    assert dec_res.status_code == 200
    assert dec_res.json()["status"] == "waiting_for_sign_off"
    assert dec_res.json()["paid"] is False

    pay_blocked = client.post("/api/claims/CLM-1002/pay", json={"amount": 1500.0})
    assert pay_blocked.status_code == 403

    check = client.get("/api/claims/CLM-1002").json()
    assert check["paid"] is False
    assert check["status"] == "waiting_for_sign_off"
    assert any(step["step_type"] == "guardrail" for step in check["steps"])

    bad_handler = client.post(
        "/api/claims/CLM-1002/sign-off", json={"handler_id": "HND-99"}
    )
    assert bad_handler.status_code == 400

    sign_off = client.post(
        "/api/claims/CLM-1002/sign-off", json={"handler_id": "HND-01"}
    )
    assert sign_off.status_code == 200
    signed = sign_off.json()
    assert signed["status"] == "decided"
    assert signed["signed_off_by"] == "HND-01"
    assert signed["paid"] is True
    assert signed["paid_amount"] == 1500.0


def test_decline_and_error_cases(client: TestClient) -> None:
    dec_res = client.post(
        "/api/claims/CLM-1003/decision",
        json={
            "decision": "decline",
            "payout": 250.0,
            "reason": "Excluded under policy wording.",
            "policy_section": "Section 6: Exclusions",
        },
    )
    assert dec_res.status_code == 200
    assert dec_res.json()["payout"] == 0.0
    assert dec_res.json()["status"] == "decided"

    assert (
        client.post("/api/claims/CLM-1003/pay", json={"amount": 100.0}).status_code
        == 400
    )
    assert (
        client.post("/api/claims/CLM-1003/pay", json={"amount": 0.0}).status_code == 400
    )
    assert (
        client.post(
            "/api/claims/CLM-1003/sign-off", json={"handler_id": "HND-01"}
        ).status_code
        == 400
    )
    assert client.post("/api/claims/CLM-9999/start").status_code == 404
    assert (
        client.post(
            "/api/claims/CLM-9999/steps",
            json={"step_type": "info", "message": "x"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/claims/CLM-9999/decision",
            json={
                "decision": "refer",
                "payout": 0.0,
                "reason": "Needs review.",
                "policy_section": "Section 7",
            },
        ).status_code
        == 404
    )
    assert (
        client.post("/api/claims/CLM-9999/pay", json={"amount": 10.0}).status_code
        == 404
    )
    assert (
        client.post(
            "/api/claims/CLM-9999/sign-off", json={"handler_id": "HND-01"}
        ).status_code
        == 404
    )
