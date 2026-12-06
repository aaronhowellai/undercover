import { useEffect, useState } from "react";
import {
  fetchInstructions,
  fetchPolicyWording,
  formatMoney,
  type InstructionsResponse,
  type PolicyWordingResponse,
} from "../api";

export function InstructionsView() {
  const [instructions, setInstructions] = useState<InstructionsResponse | null>(
    null,
  );
  const [wording, setWording] = useState<PolicyWordingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void Promise.all([fetchInstructions(), fetchPolicyWording()])
      .then(([instData, wordingData]) => {
        if (!active) return;
        setInstructions(instData);
        setWording(wordingData);
        setError(null);
      })
      .catch(() => {
        if (active) setError("Could not load agent instructions.");
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) {
    return (
      <div className="alert-panel" role="alert">
        {error}
      </div>
    );
  }

  if (!instructions || !wording) {
    return <p className="muted">Loading instructions...</p>;
  }

  return (
    <section aria-label="Agent instructions" className="stack">
      <div className="page-header">
        <div>
          <h1>Agent instructions</h1>
          <p className="page-subtitle">
            Read-only prompt and policy wording used by the UnderCover Agent.
          </p>
        </div>
        <span className="status-pill status-waiting">Read only</span>
      </div>

      <div className="panel">
        <h2>System instructions</h2>
        <p className="muted" style={{ marginTop: "6px" }}>
          Payout approval limit:{" "}
          <span className="mono">
            {formatMoney(instructions.payout_approval_limit)}
          </span>
        </p>
        <div className="prose-block">{instructions.instructions}</div>
      </div>

      <div className="panel">
        <h2>Policy wording (v{wording.version})</h2>
        <div className="prose-block">{wording.content}</div>
      </div>
    </section>
  );
}
