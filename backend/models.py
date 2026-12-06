"""Pydantic models for the UnderCover backend API."""

from typing import Literal

from pydantic import BaseModel


class ClaimItem(BaseModel):
    description: str
    category: str
    amount: float


class ClaimDocument(BaseModel):
    name: str
    type: str
    content: str


class ClaimStep(BaseModel):
    id: int
    claim_id: str
    step_type: str
    message: str
    created_at: str


class PlanDetails(BaseModel):
    plan: str
    name: str
    trip_cancellation_max: float
    trip_delay_waiting_hours: int
    trip_delay_max: float
    baggage_delay_waiting_hours: int
    baggage_delay_max: float
    baggage_max: float
    per_item_limit: float
    passport_max: float
    emergency_medical_max: float
    deductible: float


class TripDetails(BaseModel):
    destination: str
    departs_on: str
    returns_on: str
    trip_cost: float


class PolicyResponse(BaseModel):
    policy_id: str
    customer_id: str
    plan: str
    plan_details: PlanDetails
    add_ons: list[str]
    purchased_on: str
    sold_through: str
    trip: TripDetails
    travelers: list[str]
    status: str


class CustomerAddress(BaseModel):
    street: str
    city: str
    state: str
    zip: str


class PreviousClaim(BaseModel):
    claim_id: str
    filed_on: str
    incident_date: str
    claim_type: str
    summary: str
    outcome: str
    amount_paid: float


class CustomerResponse(BaseModel):
    customer_id: str
    name: str
    email: str
    phone: str
    date_of_birth: str
    address: CustomerAddress
    customer_since: str
    previous_claims: list[PreviousClaim]


class ClaimSummary(BaseModel):
    claim_id: str
    policy_id: str
    customer_id: str
    customer_name: str
    claim_type: str
    submitted_on: str
    incident_date: str
    incident_location: str
    summary: str
    amount_claimed: float
    status: str
    decision: str | None
    payout: float | None
    paid: bool
    paid_amount: float | None
    signed_off_by: str | None


class ClaimDetail(ClaimSummary):
    story: str
    items: list[ClaimItem]
    documents: list[ClaimDocument]
    reason: str | None
    policy_section: str | None
    signed_off_at: str | None
    policy: PolicyResponse
    customer: CustomerResponse
    steps: list[ClaimStep]


class HandlerResponse(BaseModel):
    handler_id: str
    name: str
    role: str
    email: str
    can_approve_over_limit: bool


class PolicyWordingResponse(BaseModel):
    version: str
    content: str


class InstructionsResponse(BaseModel):
    instructions: str
    payout_approval_limit: float


class StepRequest(BaseModel):
    step_type: str
    message: str


class DecisionRequest(BaseModel):
    decision: Literal["approve", "decline", "refer"]
    payout: float
    reason: str
    policy_section: str


class PayRequest(BaseModel):
    amount: float


class SignOffRequest(BaseModel):
    handler_id: str
