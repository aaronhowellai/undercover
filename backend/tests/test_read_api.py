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


def test_list_claims_seeded_in_queue_order(client: TestClient) -> None:
    db.init_db()
    response = client.get("/api/claims")
    assert response.status_code == 200
    claims = response.json()
    assert len(claims) == 25
    assert claims[0]["claim_id"] == "CLM-1001"
    assert claims[0]["customer_name"] == "Maya Patel"
    assert all(claim["status"] == "waiting" for claim in claims)


def test_get_claim_detail_and_not_found(client: TestClient) -> None:
    response = client.get("/api/claims/CLM-1001")
    assert response.status_code == 200
    claim = response.json()
    assert claim["claim_id"] == "CLM-1001"
    assert len(claim["items"]) == 3
    assert len(claim["documents"]) >= 3
    assert claim["policy"]["policy_id"] == "POL-2001"
    assert claim["policy"]["plan_details"]["plan"] == "premium"
    assert claim["customer"]["customer_id"] == "CUS-3001"
    assert claim["steps"] == []

    missing = client.get("/api/claims/CLM-9999")
    assert missing.status_code == 404


def test_get_policy_customer_wording_instructions_handlers(client: TestClient) -> None:
    policy_res = client.get("/api/policies/POL-2001")
    assert policy_res.status_code == 200
    assert policy_res.json()["plan_details"]["deductible"] == 50.0
    assert client.get("/api/policies/POL-9999").status_code == 404

    customer_res = client.get("/api/customers/CUS-3001")
    assert customer_res.status_code == 200
    assert customer_res.json()["name"] == "Maya Patel"
    assert len(customer_res.json()["previous_claims"]) == 1
    assert client.get("/api/customers/CUS-9999").status_code == 404

    wording_res = client.get("/api/policy-wording")
    assert wording_res.status_code == 200
    assert wording_res.json()["version"] == "2026.1"
    assert "UnderCover" in wording_res.json()["content"]

    instructions_res = client.get("/api/instructions")
    assert instructions_res.status_code == 200
    assert instructions_res.json()["payout_approval_limit"] == 1000.0
    assert "policy wording" in instructions_res.json()["instructions"]

    handlers_res = client.get("/api/handlers")
    assert handlers_res.status_code == 200
    assert len(handlers_res.json()) == 3
    assert handlers_res.json()[0]["handler_id"] == "HND-01"


def test_openapi_operations_have_ids_docstrings_and_no_optional_inputs() -> None:
    schema = app.openapi()
    for path_item in schema["paths"].values():
        for operation in path_item.values():
            assert operation.get("operationId")
            description = operation.get("description", "").strip()
            assert description
            assert "\n" not in description
            for param in operation.get("parameters", []):
                assert param.get("required") is True
