"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from backend import db
from backend.models import (
    ClaimDetail,
    ClaimSummary,
    CustomerResponse,
    HandlerResponse,
    InstructionsResponse,
    PolicyResponse,
    PolicyWordingResponse,
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize and seed the SQLite database on startup."""
    db.init_db()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims() -> list[ClaimSummary]:
    """List all claims in queue order."""
    db.init_db()
    return db.list_claims()


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> ClaimDetail:
    """Return a single claim with its policy, customer history and steps."""
    db.init_db()
    claim = db.get_claim_detail(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return claim


@app.get("/api/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str) -> PolicyResponse:
    """Return a policy with its plan limits and add-ons."""
    db.init_db()
    policy = db.get_policy(policy_id)
    if policy is None:
        raise HTTPException(status_code=404, detail=f"Policy {policy_id} not found")
    return policy


@app.get("/api/customers/{customer_id}", operation_id="get_customer")
def get_customer(customer_id: str) -> CustomerResponse:
    """Return a customer and their previous claim history."""
    db.init_db()
    customer = db.get_customer(customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    return customer


@app.get("/api/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> PolicyWordingResponse:
    """Return the UnderCover policy wording document."""
    db.init_db()
    return db.get_policy_wording()


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> InstructionsResponse:
    """Return the read-only instructions for the UnderCover Agent."""
    db.init_db()
    return db.get_instructions()


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers() -> list[HandlerResponse]:
    """List all UnderCover claims handlers."""
    db.init_db()
    return db.list_handlers()
