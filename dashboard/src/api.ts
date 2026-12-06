export type ClaimStatus =
  "waiting" | "in_progress" | "waiting_for_sign_off" | "decided";

export interface ClaimSummary {
  claim_id: string;
  policy_id: string;
  customer_id: string;
  claim_type: string;
  submitted_on: string;
  incident_date: string;
  incident_location: string;
  summary: string;
  amount_claimed: number;
  status: ClaimStatus;
  decision: "approve" | "decline" | "refer" | null;
  payout: number | null;
  paid: boolean;
  paid_amount: number | null;
  signed_off_by: string | null;
}

export interface ClaimItem {
  description: string;
  category: string;
  amount: number;
}

export interface ClaimDocument {
  name: string;
  type: string;
  content: string;
}

export interface ClaimStep {
  id: number;
  claim_id: string;
  step_type: string;
  message: string;
  created_at: string;
}

export interface PlanDetails {
  plan: string;
  name: string;
  trip_cancellation_max: number;
  trip_delay_waiting_hours: number;
  trip_delay_max: number;
  baggage_delay_waiting_hours: number;
  baggage_delay_max: number;
  baggage_max: number;
  per_item_limit: number;
  passport_max: number;
  emergency_medical_max: number;
  deductible: number;
}

export interface PolicyResponse {
  policy_id: string;
  customer_id: string;
  plan: string;
  plan_details: PlanDetails;
  add_ons: string[];
  purchased_on: string;
  sold_through: string;
  trip: {
    destination: string;
    departs_on: string;
    returns_on: string;
    trip_cost: number;
  };
  travelers: string[];
  status: string;
}

export interface PreviousClaim {
  claim_id: string;
  filed_on: string;
  incident_date: string;
  claim_type: string;
  summary: string;
  outcome: string;
  amount_paid: number;
}

export interface CustomerResponse {
  customer_id: string;
  name: string;
  email: string;
  phone: string;
  date_of_birth: string;
  address: {
    street: string;
    city: string;
    state: string;
    zip: string;
  };
  customer_since: string;
  previous_claims: PreviousClaim[];
}

export interface ClaimDetail extends ClaimSummary {
  story: string;
  items: ClaimItem[];
  documents: ClaimDocument[];
  reason: string | null;
  policy_section: string | null;
  signed_off_at: string | null;
  policy: PolicyResponse;
  customer: CustomerResponse;
  steps: ClaimStep[];
}

export interface HandlerResponse {
  handler_id: string;
  name: string;
  role: string;
  email: string;
  can_approve_over_limit: boolean;
}

export interface InstructionsResponse {
  instructions: string;
  payout_approval_limit: number;
}

export interface PolicyWordingResponse {
  version: string;
  content: string;
}

const MONEY_FORMATTER = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

export function formatMoney(amount: number): string {
  return MONEY_FORMATTER.format(amount);
}

const STATUS_LABELS: Record<ClaimStatus, string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  waiting_for_sign_off: "Waiting for sign-off",
  decided: "Decided",
};

export function formatStatus(status: ClaimStatus): string {
  return STATUS_LABELS[status];
}

export function formatClaimType(claimType: string): string {
  return claimType
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    throw new Error(`Request failed: ${String(response.status)}`);
  }
  return (await response.json()) as T;
}

export async function fetchHealth(): Promise<boolean> {
  try {
    const response = await fetch("/api/health");
    return response.ok;
  } catch {
    return false;
  }
}

export async function fetchClaims(): Promise<ClaimSummary[]> {
  return fetchJson<ClaimSummary[]>("/api/claims");
}

export async function fetchClaimDetail(claimId: string): Promise<ClaimDetail> {
  return fetchJson<ClaimDetail>(`/api/claims/${encodeURIComponent(claimId)}`);
}

export async function fetchHandlers(): Promise<HandlerResponse[]> {
  return fetchJson<HandlerResponse[]>("/api/handlers");
}

export async function fetchInstructions(): Promise<InstructionsResponse> {
  return fetchJson<InstructionsResponse>("/api/instructions");
}

export async function fetchPolicyWording(): Promise<PolicyWordingResponse> {
  return fetchJson<PolicyWordingResponse>("/api/policy-wording");
}

export async function signOffClaim(
  claimId: string,
  handlerId: string,
): Promise<ClaimDetail> {
  return fetchJson<ClaimDetail>(
    `/api/claims/${encodeURIComponent(claimId)}/sign-off`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ handler_id: handlerId }),
    },
  );
}
