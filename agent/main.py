"""The UnderCover Agent."""

import json
import os
import time
from typing import Literal

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool, tool
from langchain_openai import ChatOpenAI
from openai import RateLimitError
from pydantic import SecretStr

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
HTTP_CLIENT_ERROR_MIN = 400
HTTP_CLIENT_ERROR_MAX = 500
HTTP_FORBIDDEN = 403
MAX_RATE_LIMIT_RETRIES = 5
DEFAULT_RATE_LIMIT_WAIT = 20.0
MAX_RATE_LIMIT_WAIT = 65.0


def _retry_delay(exc: RateLimitError) -> float:
    body = exc.body if isinstance(exc.body, dict) else {}
    error = body.get("error", {}) if isinstance(body.get("error"), dict) else {}
    metadata = (
        error.get("metadata", {}) if isinstance(error.get("metadata"), dict) else {}
    )
    headers = (
        metadata.get("headers", {}) if isinstance(metadata.get("headers"), dict) else {}
    )
    reset_raw = headers.get("X-RateLimit-Reset")
    if reset_raw is not None:
        wait = (float(reset_raw) / 1000.0) - time.time() + 1.0
        return max(1.0, min(wait, MAX_RATE_LIMIT_WAIT))
    return DEFAULT_RATE_LIMIT_WAIT


def _tool_json(response: httpx.Response) -> str:
    if HTTP_CLIENT_ERROR_MIN <= response.status_code < HTTP_CLIENT_ERROR_MAX:
        detail = response.json().get("detail", response.text)
        return f"Error {response.status_code}: {detail}"
    response.raise_for_status()
    return json.dumps(response.json())


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    base_url = os.getenv("BACKEND_URL", BACKEND_URL)
    return httpx.Client(base_url=base_url, timeout=30)


def _log_step(claim_id: str, step_type: str, message: str) -> None:
    with backend() as client:
        response = client.post(
            f"/api/claims/{claim_id}/steps",
            json={"step_type": step_type, "message": message},
        )
    response.raise_for_status()


def _make_tools(active_claim_id: str) -> list[BaseTool]:
    @tool
    def get_claim(claim_id: str) -> str:
        """Read a claim's story, items, supporting documents and current status."""
        _log_step(active_claim_id, "tool", f"Reading claim {claim_id}")
        with backend() as client:
            response = client.get(f"/api/claims/{claim_id}")
        return _tool_json(response)

    @tool
    def get_policy(policy_id: str) -> str:
        """Read a policy with its plan limits, waiting periods and add-ons."""
        _log_step(active_claim_id, "tool", f"Checking policy {policy_id}")
        with backend() as client:
            response = client.get(f"/api/policies/{policy_id}")
        return _tool_json(response)

    @tool
    def get_customer(customer_id: str) -> str:
        """Read a customer's profile and previous claim history."""
        _log_step(active_claim_id, "tool", f"Checking customer {customer_id} history")
        with backend() as client:
            response = client.get(f"/api/customers/{customer_id}")
        return _tool_json(response)

    @tool
    def get_policy_wording() -> str:
        """Read the UnderCover policy wording document."""
        _log_step(active_claim_id, "tool", "Reading policy wording")
        with backend() as client:
            response = client.get("/api/policy-wording")
        response.raise_for_status()
        return str(response.json()["content"])

    @tool
    def record_decision(
        claim_id: str,
        decision: Literal["approve", "decline", "refer"],
        payout: float,
        reason: str,
        policy_section: str,
    ) -> str:
        """Record the decision, payout, explanation and policy section for a claim."""
        with backend() as client:
            response = client.post(
                f"/api/claims/{claim_id}/decision",
                json={
                    "decision": decision,
                    "payout": payout,
                    "reason": reason,
                    "policy_section": policy_section,
                },
            )
        return _tool_json(response)

    @tool
    def pay_claim(claim_id: str, amount: float) -> str:
        """Pay an approved claim with the given US dollar amount."""
        with backend() as client:
            response = client.post(
                f"/api/claims/{claim_id}/pay",
                json={"amount": amount},
            )
        if response.status_code == HTTP_FORBIDDEN:
            return "Payment blocked: payouts over $1,000 require handler sign-off."
        return _tool_json(response)

    return [
        get_claim,
        get_policy,
        get_customer,
        get_policy_wording,
        record_decision,
        pay_claim,
    ]


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    with backend() as client:
        instructions_res = client.get("/api/instructions")
        instructions_res.raise_for_status()
        system_prompt = str(instructions_res.json()["instructions"])

        start_res = client.post(f"/api/claims/{claim_id}/start")
        start_res.raise_for_status()

    agent = create_agent(
        llm or model(),
        tools=_make_tools(claim_id),
        system_prompt=system_prompt,
    )
    for attempt in range(MAX_RATE_LIMIT_RETRIES):
        try:
            result = agent.invoke(
                {
                    "messages": [
                        {"role": "user", "content": f"Review and decide {claim_id}."}
                    ]
                },
                config={"configurable": {"thread_id": thread_id}},
            )
            _log_step(claim_id, "complete", "Finished claim review")
            return str(result["messages"][-1].text)
        except RateLimitError as exc:
            if attempt == MAX_RATE_LIMIT_RETRIES - 1:
                raise
            delay = _retry_delay(exc)
            _log_step(claim_id, "rate_limit", f"Rate limited; retrying in {delay:.0f}s")
            print(f"{claim_id}: rate limited, waiting {delay:.0f}s...")
            time.sleep(delay)
    raise RuntimeError("Rate limit retry loop exited unexpectedly")


def run_queue(llm: BaseChatModel | None = None) -> list[str]:
    """Run the agent on every waiting claim in queue order."""
    with backend() as client:
        response = client.get("/api/claims")
    response.raise_for_status()
    waiting = [c["claim_id"] for c in response.json() if c["status"] == "waiting"]
    processed: list[str] = []
    for claim_id in waiting:
        reply = run(claim_id, f"thread-{claim_id}", llm=llm)
        print(f"{claim_id}: {reply}")
        processed.append(claim_id)
    return processed
