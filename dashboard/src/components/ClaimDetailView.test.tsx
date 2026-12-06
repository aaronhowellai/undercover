import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ClaimDetail, HandlerResponse } from "../api";
import { ClaimDetailView } from "./ClaimDetailView";

const SAMPLE_CLAIM: ClaimDetail = {
  claim_id: "CLM-1002",
  policy_id: "POL-2002",
  customer_id: "CUS-3002",
  customer_name: "Tom Becker",
  claim_type: "trip_cancellation",
  submitted_on: "2026-06-25",
  incident_date: "2026-06-20",
  incident_location: "Prague, Czech Republic",
  summary: "Trip canceled due to sudden illness",
  story: "I came down with pneumonia two days before departure.",
  items: [
    { description: "Non-refundable flights", category: "flights", amount: 900 },
    { description: "Prepaid hotel", category: "accommodation", amount: 550 },
  ],
  amount_claimed: 1450,
  documents: [
    {
      name: "Doctor note",
      type: "medical_report",
      content: "Patient advised not to travel.",
    },
  ],
  status: "waiting_for_sign_off",
  decision: "approve",
  payout: 1450,
  reason: "Covered cancellation due to documented illness.",
  policy_section: "Section 1: Trip Cancellation",
  paid: false,
  paid_amount: null,
  signed_off_by: null,
  signed_off_at: null,
  policy: {
    policy_id: "POL-2002",
    customer_id: "CUS-3002",
    plan: "premium",
    plan_details: {
      plan: "premium",
      name: "UnderCover Premium",
      trip_cancellation_max: 5000,
      trip_delay_waiting_hours: 6,
      trip_delay_max: 800,
      baggage_delay_waiting_hours: 12,
      baggage_delay_max: 300,
      baggage_max: 1500,
      per_item_limit: 300,
      passport_max: 250,
      emergency_medical_max: 100000,
      deductible: 50,
    },
    add_ons: [],
    purchased_on: "2026-05-11",
    sold_through: "Northwind Airlines checkout",
    trip: {
      destination: "Prague, Czech Republic",
      departs_on: "2026-06-20",
      returns_on: "2026-06-29",
      trip_cost: 2650,
    },
    travelers: ["Tom Becker"],
    status: "active",
  },
  customer: {
    customer_id: "CUS-3002",
    name: "Tom Becker",
    email: "tom.becker@example.com",
    phone: "+1 414 555 0187",
    date_of_birth: "1979-11-02",
    address: {
      street: "2210 North Farwell Avenue",
      city: "Milwaukee",
      state: "WI",
      zip: "53202",
    },
    customer_since: "2022-06-30",
    previous_claims: [
      {
        claim_id: "CLM-0238",
        filed_on: "2023-05-08",
        incident_date: "2023-04-29",
        claim_type: "trip_delay",
        summary: "Storm delay in Chicago",
        outcome: "approved",
        amount_paid: 190,
      },
    ],
  },
  steps: [
    {
      id: 1,
      claim_id: "CLM-1002",
      step_type: "start",
      message: "Started reviewing claim",
      created_at: "2026-06-25T10:00:00Z",
    },
    {
      id: 2,
      claim_id: "CLM-1002",
      step_type: "guardrail",
      message: "Blocked payment of $1,450.00: handler sign-off required",
      created_at: "2026-06-25T10:01:00Z",
    },
  ],
};

const HANDLERS: HandlerResponse[] = [
  {
    handler_id: "HND-01",
    name: "Dana Whitfield",
    role: "Senior Claims Handler",
    email: "dana.whitfield@undercover.example",
    can_approve_over_limit: true,
  },
];

describe("ClaimDetailView", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders claim details, activity steps, and completes handler sign-off", async () => {
    const onBack = vi.fn();
    const onClaimUpdated = vi.fn();

    vi.stubGlobal(
      "fetch",
      vi.fn((input: string) => {
        if (input === "/api/claims/CLM-1002") {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(SAMPLE_CLAIM),
          });
        }
        if (input === "/api/handlers") {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(HANDLERS),
          });
        }
        if (input === "/api/claims/CLM-1002/sign-off") {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                ...SAMPLE_CLAIM,
                status: "decided",
                paid: true,
                paid_amount: 1450,
                signed_off_by: "HND-01",
              }),
          });
        }
        return Promise.resolve({ ok: false, status: 404 });
      }),
    );

    render(
      <ClaimDetailView
        claimId="CLM-1002"
        onBack={onBack}
        onClaimUpdated={onClaimUpdated}
      />,
    );

    expect(
      await screen.findByText(
        "I came down with pneumonia two days before departure.",
      ),
    ).toBeTruthy();
    expect(screen.getByText("Doctor note")).toBeTruthy();
    expect(screen.getByText("UnderCover Premium")).toBeTruthy();
    expect(screen.getByText("Tom Becker")).toBeTruthy();
    expect(screen.getByText("Started reviewing claim")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Sign off and pay" }));
    expect(await screen.findByText("Paid $1,450.00")).toBeTruthy();
    expect(onClaimUpdated).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: "Back to queue" }));
    expect(onBack).toHaveBeenCalledTimes(1);
  });
});
