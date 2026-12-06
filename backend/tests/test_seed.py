from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import db, seed
from backend.main import app


def test_seed_rebuilds_database_to_waiting_queue(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db_path = tmp_path / "seed_test.db"
    monkeypatch.setenv("UNDERCOVER_DB_PATH", str(db_path))
    db.init_db()

    client = TestClient(app)
    client.post("/api/claims/CLM-1001/start")
    client.post(
        "/api/claims/CLM-1001/decision",
        json={
            "decision": "approve",
            "payout": 420.0,
            "reason": "Covered delay.",
            "policy_section": "Section 2: Trip Delay",
        },
    )
    assert client.get("/api/claims/CLM-1001").json()["status"] == "decided"

    assert seed.main() == 0
    assert "Rebuilt database with 25 waiting claims." in capsys.readouterr().out

    claims = client.get("/api/claims").json()
    assert len(claims) == 25
    assert all(claim["status"] == "waiting" for claim in claims)
    assert client.get("/api/claims/CLM-1001").json()["steps"] == []
