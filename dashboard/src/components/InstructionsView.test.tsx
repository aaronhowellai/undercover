import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { InstructionsView } from "./InstructionsView";

describe("InstructionsView", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders read-only instructions and policy wording", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: string) => {
        if (input === "/api/instructions") {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                instructions: "Follow the policy wording strictly.",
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

    render(<InstructionsView />);

    expect(
      await screen.findByText("Follow the policy wording strictly."),
    ).toBeTruthy();
    expect(screen.getByText("$1,000.00")).toBeTruthy();
    expect(screen.getByText("Policy wording (v2026.1)")).toBeTruthy();
    expect(screen.getByText("Section 1: Trip Cancellation")).toBeTruthy();
    expect(screen.queryByRole("textbox")).toBeNull();
  });
});
