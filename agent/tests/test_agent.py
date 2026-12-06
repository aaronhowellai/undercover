from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from openai import RateLimitError

from agent import __main__ as cli
from agent import main
from backend import db
from backend.main import app


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_path = tmp_path / "agent_test.db"
    monkeypatch.setenv("UNDERCOVER_DB_PATH", str(db_path))
    db.init_db()
    client = TestClient(app)
    monkeypatch.setattr(main, "backend", lambda: TestClient(app))
    return client


def test_run_approves_and_pays_claim_within_limit(api_client: TestClient) -> None:
    replies = [
        AIMessage(
            content="",
            tool_calls=[
                {"name": "get_claim", "args": {"claim_id": "CLM-1001"}, "id": "1"},
                {"name": "get_policy", "args": {"policy_id": "POL-2001"}, "id": "2"},
                {
                    "name": "get_customer",
                    "args": {"customer_id": "CUS-3001"},
                    "id": "3",
                },
                {"name": "get_policy_wording", "args": {}, "id": "4"},
            ],
        ),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "record_decision",
                    "args": {
                        "claim_id": "CLM-1001",
                        "decision": "approve",
                        "payout": 420.0,
                        "reason": "Covered trip delay with valid receipts.",
                        "policy_section": "Section 2: Trip Delay",
                    },
                    "id": "5",
                },
            ],
        ),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "pay_claim",
                    "args": {"claim_id": "CLM-1001", "amount": 420.0},
                    "id": "6",
                },
            ],
        ),
        AIMessage(content="Approved CLM-1001 for $420.00 and issued payment."),
    ]
    reply = main.run("CLM-1001", "thread-1", StubModel(messages=iter(replies)))
    assert "420.00" in reply

    claim = api_client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["decision"] == "approve"
    assert claim["paid"] is True
    assert claim["paid_amount"] == 420.0
    assert len(claim["steps"]) >= 6


def test_run_blocks_over_limit_payment_for_sign_off(api_client: TestClient) -> None:
    replies = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "record_decision",
                    "args": {
                        "claim_id": "CLM-1002",
                        "decision": "approve",
                        "payout": 1450.0,
                        "reason": "Covered trip cancellation.",
                        "policy_section": "Section 1: Trip Cancellation",
                    },
                    "id": "1",
                },
            ],
        ),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "pay_claim",
                    "args": {"claim_id": "CLM-1002", "amount": 1450.0},
                    "id": "2",
                },
            ],
        ),
        AIMessage(content="Approved CLM-1002 for $1,450.00; waiting for sign-off."),
    ]
    reply = main.run("CLM-1002", "thread-2", StubModel(messages=iter(replies)))
    assert "sign-off" in reply

    claim = api_client.get("/api/claims/CLM-1002").json()
    assert claim["status"] == "waiting_for_sign_off"
    assert claim["paid"] is False
    assert any(step["step_type"] == "guardrail" for step in claim["steps"])


def test_run_queue_processes_only_waiting_claims(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    for item in api_client.get("/api/claims").json()[2:]:
        api_client.post(
            f"/api/claims/{item['claim_id']}/decision",
            json={
                "decision": "refer",
                "payout": 0.0,
                "reason": "Already handled.",
                "policy_section": "Section 7",
            },
        )

    seen: list[str] = []

    def fake_run(claim_id: str, thread_id: str, llm=None) -> str:
        seen.append(claim_id)
        return f"done {thread_id}"

    monkeypatch.setattr(main, "run", fake_run)
    processed = main.run_queue()
    assert processed == ["CLM-1001", "CLM-1002"]
    assert seen == ["CLM-1001", "CLM-1002"]


def test_cli_single_queue_and_help(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "run", lambda cid, tid: f"decided {cid}")
    monkeypatch.setattr(cli, "run_queue", lambda: ["CLM-1001", "CLM-1002"])

    assert cli.main(["CLM-1001"]) == 0
    assert "CLM-1001: decided CLM-1001" in capsys.readouterr().out

    assert cli.main([]) == 0
    assert "Processed 2 waiting claims." in capsys.readouterr().out

    assert cli.main(["--help"]) == 0
    assert "Usage:" in capsys.readouterr().out

    assert cli.main(["CLM-1001", "EXTRA"]) == 2


def test_run_recovers_from_guessed_policy_id_404(api_client: TestClient) -> None:
    replies = [
        AIMessage(
            content="",
            tool_calls=[
                {"name": "get_claim", "args": {"claim_id": "CLM-1001"}, "id": "1"},
                {"name": "get_policy", "args": {"policy_id": "POL-1001"}, "id": "2"},
            ],
        ),
        AIMessage(
            content="",
            tool_calls=[
                {"name": "get_policy", "args": {"policy_id": "POL-2001"}, "id": "3"},
            ],
        ),
        AIMessage(content="Recovered after 404 and checked POL-2001."),
    ]
    reply = main.run("CLM-1001", "thread-404", StubModel(messages=iter(replies)))
    assert "POL-2001" in reply


def test_run_retries_after_rate_limit(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    slept: list[float] = []
    monkeypatch.setattr(main.time, "sleep", slept.append)

    class FlakyModel(StubModel):
        failed: bool = False

        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            if not self.failed:
                self.failed = True
                res = MagicMock(status_code=429, headers={})
                raise RateLimitError(
                    "Rate limit exceeded",
                    response=res,
                    body={"error": {"metadata": {"headers": {}}}},
                )
            return super()._generate(
                messages, stop=stop, run_manager=run_manager, **kwargs
            )

    replies = [AIMessage(content="Finished after retry.")]
    reply = main.run("CLM-1001", "thread-429", FlakyModel(messages=iter(replies)))
    assert reply == "Finished after retry."
    assert slept == [main.DEFAULT_RATE_LIMIT_WAIT]

    claim = api_client.get("/api/claims/CLM-1001").json()
    assert any(step["step_type"] == "rate_limit" for step in claim["steps"])


def test_model_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
