"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from backend import db
from backend.models import (
    ClaimDetail,
    ClaimStep,
    ClaimSummary,
    CustomerResponse,
    DecisionRequest,
    HandlerResponse,
    InstructionsResponse,
    PayRequest,
    PolicyResponse,
    PolicyWordingResponse,
    SignOffRequest,
    StepRequest,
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


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str) -> ClaimDetail:
    """Mark a claim as in progress and reset its activity log."""
    db.init_db()
    claim = db.start_claim(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return claim


@app.post("/api/claims/{claim_id}/steps", operation_id="add_claim_step")
def add_claim_step(claim_id: str, body: StepRequest) -> ClaimStep:
    """Append a step-by-step progress event for a claim."""
    db.init_db()
    step = db.add_claim_step(claim_id, body.step_type, body.message)
    if step is None:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return step


@app.post("/api/claims/{claim_id}/decision", operation_id="record_decision")
def record_decision(claim_id: str, body: DecisionRequest) -> ClaimDetail:
    """Record the agent's decision, payout, reason and policy section."""
    db.init_db()
    claim = db.record_decision(claim_id, body)
    if claim is None:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return claim


@app.post("/api/claims/{claim_id}/pay", operation_id="pay_claim")
def pay_claim(claim_id: str, body: PayRequest) -> ClaimDetail:
    """Pay an approved claim if within limit or already signed off."""
    db.init_db()
    claim, error = db.pay_claim(claim_id, body.amount)
    if error == "not_found":
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    if error == "sign_off_required":
        raise HTTPException(
            status_code=403,
            detail="Payouts over $1,000 require handler sign-off before payment",
        )
    if error is not None or claim is None:
        raise HTTPException(status_code=400, detail=f"Cannot pay claim: {error}")
    return claim


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, body: SignOffRequest) -> ClaimDetail:
    """Sign off and pay an approved claim waiting for handler approval."""
    db.init_db()
    claim, error = db.sign_off_claim(claim_id, body.handler_id)
    if error == "not_found":
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    if error is not None or claim is None:
        raise HTTPException(status_code=400, detail=f"Cannot sign off claim: {error}")
    return claim
