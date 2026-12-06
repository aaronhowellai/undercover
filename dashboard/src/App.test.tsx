import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ClaimSummary } from "./api";
import { App } from "./App";

const SAMPLE_CLAIMS: ClaimSummary[] = [
  {
    claim_id: "CLM-1001",
    policy_id: "POL-2001",
    customer_id: "CUS-3001",
    claim_type: "trip_delay",
    submitted_on: "2026-06-24",
    incident_date: "2026-06-18",
    incident_location: "Rome, Italy",
    summary: "Flight home canceled by the airline",
    amount_claimed: 420,
    status: "waiting",
    decision: null,
    payout: null,
    paid: false,
    paid_amount: null,
    signed_off_by: null,
  },
  {
    claim_id: "CLM-1002",
    policy_id: "POL-2002",
    customer_id: "CUS-3002",
    claim_type: "trip_cancellation",
    submitted_on: "2026-06-25",
    incident_date: "2026-06-20",
    incident_location: "Prague, Czech Republic",
    summary: "Trip canceled due to sudden illness",
    amount_claimed: 1450,
    status: "waiting_for_sign_off",
    decision: "approve",
    payout: 1450,
    paid: false,
    paid_amount: null,
    signed_off_by: null,
  },
];

function mockFetch(claims: ClaimSummary[] = SAMPLE_CLAIMS, healthOk = true) {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string) => {
      if (input === "/api/health") {
        return Promise.resolve({ ok: healthOk });
      }
      if (input === "/api/claims") {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(claims),
        });
      }
      if (input === "/api/instructions") {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              instructions: "Read the policy wording.",
              payout_approval_limit: 1000,
            }),
        });
      }
      if (input === "/api/policy-wording") {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              version: "2026.1",
              content: "Section 1: Trip Cancellation",
            }),
        });
      }
      return Promise.resolve({ ok: false, status: 404 });
    }),
  );
}

describe("App", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders the queue, status counts, and filters claims", async () => {
    mockFetch();
    render(<App />);

    expect(await screen.findByText("Backend: up")).toBeTruthy();
    expect(await screen.findByText("CLM-1001")).toBeTruthy();
    expect(screen.getByText("$420.00")).toBeTruthy();
    expect(screen.getAllByText("$1,450.00")).toHaveLength(2);

    fireEvent.click(
      screen.getByRole("button", { name: /Waiting for sign-off/i }),
    );
    expect(screen.queryByText("CLM-1001")).toBeNull();
    expect(screen.getByText("CLM-1002")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "CLM-1002" }));
    expect(await screen.findByText(/CLM-1002/)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Agent instructions" }));
    expect(
      await screen.findByRole("heading", { name: "Agent instructions" }),
    ).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Claims queue" }));
    expect(screen.getByRole("heading", { name: "Claims queue" })).toBeTruthy();
  });

  it("toggles between light and dark themes", async () => {
    mockFetch();
    render(<App />);
    await screen.findByText("CLM-1001");

    expect(document.documentElement.dataset.theme).toBe("light");
    fireEvent.click(screen.getByRole("button", { name: "Dark mode" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    fireEvent.click(screen.getByRole("button", { name: "Light mode" }));
    expect(document.documentElement.dataset.theme).toBe("light");
  });

  it("shows error state when backend is down", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.reject(new Error("offline"))),
    );
    render(<App />);

    expect(await screen.findByText("Backend: down")).toBeTruthy();
    expect(
      await screen.findByText("Could not load claims from the backend."),
    ).toBeTruthy();
  });
});
