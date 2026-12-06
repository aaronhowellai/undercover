import { useEffect, useState } from "react";
import {
  fetchClaimDetail,
  fetchHandlers,
  formatClaimType,
  formatMoney,
  formatStatus,
  signOffClaim,
  type ClaimDetail,
  type HandlerResponse,
} from "../api";

interface ClaimDetailViewProps {
  readonly claimId: string;
  readonly onBack: () => void;
  readonly onClaimUpdated: () => void;
}

function SignOffControls({
  handlers,
  selectedHandler,
  signingOff,
  signOffError,
  onSelectHandler,
  onSignOff,
}: {
  readonly handlers: readonly HandlerResponse[];
  readonly selectedHandler: string;
  readonly signingOff: boolean;
  readonly signOffError: string | null;
  readonly onSelectHandler: (id: string) => void;
  readonly onSignOff: () => void;
}) {
  return (
    <div style={{ marginTop: "18px" }}>
      <h3>Handler sign-off required</h3>
      <p className="muted" style={{ marginTop: "4px" }}>
        Payouts over $1,000.00 require handler approval before payment.
      </p>
      <div className="signoff-row">
        <label htmlFor="handler-select" className="kv-label">
          Handler
        </label>
        <select
          id="handler-select"
          className="select-input"
          value={selectedHandler}
          onChange={(event) => {
            onSelectHandler(event.target.value);
          }}
        >
          {handlers.map((handler) => (
            <option key={handler.handler_id} value={handler.handler_id}>
              {handler.name} ({handler.handler_id})
            </option>
          ))}
        </select>
        <button
          type="button"
          className="pill-btn is-primary"
          disabled={signingOff || !selectedHandler}
          onClick={onSignOff}
        >
          {signingOff ? "Signing off..." : "Sign off and pay"}
        </button>
      </div>
      {signOffError ? (
        <p className="decision-decline" style={{ marginTop: "8px" }}>
          {signOffError}
        </p>
      ) : null}
    </div>
  );
}

function getPaymentLabel(claim: ClaimDetail): string {
  if (claim.paid && claim.paid_amount !== null) {
    return `Paid ${formatMoney(claim.paid_amount)}`;
  }
  if (claim.status === "waiting_for_sign_off") {
    return "Blocked pending handler sign-off";
  }
  return "Not paid";
}

function DecisionCard({
  claim,
  handlers,
  selectedHandler,
  signingOff,
  signOffError,
  onSelectHandler,
  onSignOff,
}: {
  readonly claim: ClaimDetail;
  readonly handlers: readonly HandlerResponse[];
  readonly selectedHandler: string;
  readonly signingOff: boolean;
  readonly signOffError: string | null;
  readonly onSelectHandler: (id: string) => void;
  readonly onSignOff: () => void;
}) {
  const paymentLabel = getPaymentLabel(claim);

  return (
    <div className="panel">
      <h2>Decision</h2>
      {claim.decision ? (
        <>
          <div className="kv-list">
            <div>
              <div className="kv-label">Outcome</div>
              <div className={`kv-value decision-${claim.decision}`}>
                {claim.decision.charAt(0).toUpperCase() +
                  claim.decision.slice(1)}
              </div>
            </div>
            <div>
              <div className="kv-label">Payout</div>
              <div className="kv-value mono">
                {claim.payout !== null ? formatMoney(claim.payout) : "—"}
              </div>
            </div>
            <div>
              <div className="kv-label">Payment</div>
              <div className="kv-value">{paymentLabel}</div>
            </div>
            {claim.signed_off_by ? (
              <div>
                <div className="kv-label">Signed off by</div>
                <div className="kv-value mono">{claim.signed_off_by}</div>
              </div>
            ) : null}
          </div>
          {claim.reason ? <p className="prose-block">{claim.reason}</p> : null}
          {claim.policy_section ? (
            <p className="muted" style={{ marginTop: "10px" }}>
              Policy section: {claim.policy_section}
            </p>
          ) : null}
        </>
      ) : (
        <p className="muted" style={{ marginTop: "8px" }}>
          No decision recorded yet.
        </p>
      )}

      {claim.status === "waiting_for_sign_off" ? (
        <SignOffControls
          handlers={handlers}
          selectedHandler={selectedHandler}
          signingOff={signingOff}
          signOffError={signOffError}
          onSelectHandler={onSelectHandler}
          onSignOff={onSignOff}
        />
      ) : null}
    </div>
  );
}

function PolicyAndCustomerPanels({ claim }: { readonly claim: ClaimDetail }) {
  const { policy, customer } = claim;
  return (
    <>
      <div className="panel">
        <h2>Policy and plan</h2>
        <div className="kv-list">
          <div>
            <div className="kv-label">Policy</div>
            <div className="kv-value mono">{policy.policy_id}</div>
          </div>
          <div>
            <div className="kv-label">Plan</div>
            <div className="kv-value">{policy.plan_details.name}</div>
          </div>
          <div>
            <div className="kv-label">Deductible</div>
            <div className="kv-value mono">
              {formatMoney(policy.plan_details.deductible)}
            </div>
          </div>
          <div>
            <div className="kv-label">Destination</div>
            <div className="kv-value">{policy.trip.destination}</div>
          </div>
          <div>
            <div className="kv-label">Trip dates</div>
            <div className="kv-value mono">
              {policy.trip.departs_on} to {policy.trip.returns_on}
            </div>
          </div>
          <div>
            <div className="kv-label">Add-ons</div>
            <div className="kv-value">
              {policy.add_ons.length > 0 ? policy.add_ons.join(", ") : "None"}
            </div>
          </div>
        </div>
      </div>

      <div className="panel">
        <h2>Customer and claim history</h2>
        <div className="kv-list">
          <div>
            <div className="kv-label">Customer</div>
            <div className="kv-value">{customer.name}</div>
          </div>
          <div>
            <div className="kv-label">Customer ID</div>
            <div className="kv-value mono">{customer.customer_id}</div>
          </div>
          <div>
            <div className="kv-label">Customer since</div>
            <div className="kv-value mono">{customer.customer_since}</div>
          </div>
        </div>
        {customer.previous_claims.length === 0 ? (
          <p className="muted" style={{ marginTop: "12px" }}>
            No previous claims on file.
          </p>
        ) : (
          <ul className="step-list">
            {customer.previous_claims.map((prev) => (
              <li key={prev.claim_id} className="step-item">
                <span className="step-meta">
                  {prev.claim_id} · {prev.filed_on} ·{" "}
                  {formatClaimType(prev.claim_type)} · {prev.outcome} (
                  {formatMoney(prev.amount_paid)})
                </span>
                <span>{prev.summary}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}

export function ClaimDetailView({
  claimId,
  onBack,
  onClaimUpdated,
}: ClaimDetailViewProps) {
  const [claim, setClaim] = useState<ClaimDetail | null>(null);
  const [handlers, setHandlers] = useState<HandlerResponse[]>([]);
  const [selectedHandler, setSelectedHandler] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [signOffError, setSignOffError] = useState<string | null>(null);
  const [signingOff, setSigningOff] = useState(false);

  useEffect(() => {
    let active = true;
    void Promise.all([fetchClaimDetail(claimId), fetchHandlers()])
      .then(([claimData, handlerList]) => {
        if (!active) return;
        setClaim(claimData);
        setHandlers(handlerList);
        if (handlerList[0]) {
          setSelectedHandler(handlerList[0].handler_id);
        }
        setError(null);
      })
      .catch(() => {
        if (active) setError(`Could not load claim ${claimId}.`);
      });
    return () => {
      active = false;
    };
  }, [claimId]);

  const isActive =
    claim?.status === "waiting" || claim?.status === "in_progress";

  useEffect(() => {
    if (!isActive) return;
    const timer = window.setInterval(() => {
      if (document.visibilityState !== "visible") return;
      void fetchClaimDetail(claimId)
        .then((updated) => {
          setClaim(updated);
          if (
            updated.status !== "waiting" &&
            updated.status !== "in_progress"
          ) {
            onClaimUpdated();
          }
        })
        .catch(() => {
          setError(`Could not refresh claim ${claimId}.`);
        });
    }, 2000);
    return () => {
      window.clearInterval(timer);
    };
  }, [claimId, isActive, onClaimUpdated]);

  const handleSignOff = () => {
    if (!claim || !selectedHandler) return;
    setSigningOff(true);
    setSignOffError(null);
    void signOffClaim(claim.claim_id, selectedHandler)
      .then((updated) => {
        setClaim(updated);
        onClaimUpdated();
      })
      .catch(() => {
        setSignOffError("Could not complete handler sign-off.");
      })
      .finally(() => {
        setSigningOff(false);
      });
  };

  if (error) {
    return (
      <div className="stack">
        <button type="button" className="pill-btn" onClick={onBack}>
          Back to queue
        </button>
        <div className="alert-panel" role="alert">
          {error}
        </div>
      </div>
    );
  }

  if (!claim) {
    return <p className="muted">Loading claim {claimId}...</p>;
  }

  return (
    <section aria-label={`Claim ${claim.claim_id}`} className="stack">
      <div className="page-header">
        <div>
          <button
            type="button"
            className="pill-btn"
            style={{ marginBottom: "14px" }}
            onClick={onBack}
          >
            Back to queue
          </button>
          <h1>
            <span className="mono">{claim.claim_id}</span> · {claim.summary}
          </h1>
          <p className="page-subtitle">
            {formatClaimType(claim.claim_type)} · {claim.incident_location} ·
            Incident {claim.incident_date}
          </p>
        </div>
        <span className={`status-pill status-${claim.status}`}>
          {formatStatus(claim.status)}
        </span>
      </div>

      <div className="detail-grid">
        <div className="stack">
          <div className="panel">
            <h2>Customer story</h2>
            <p className="prose-block">{claim.story}</p>
          </div>

          <div className="panel table-wrap">
            <h2>Claimed items</h2>
            <table className="claims-table" style={{ marginTop: "8px" }}>
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Category</th>
                  <th>Amount</th>
                </tr>
              </thead>
              <tbody>
                {claim.items.map((item) => (
                  <tr key={`${item.description}-${String(item.amount)}`}>
                    <td>{item.description}</td>
                    <td className="muted">{formatClaimType(item.category)}</td>
                    <td className="mono">{formatMoney(item.amount)}</td>
                  </tr>
                ))}
                <tr>
                  <td>
                    <strong>Total claimed</strong>
                  </td>
                  <td />
                  <td className="mono">
                    <strong>{formatMoney(claim.amount_claimed)}</strong>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div className="panel">
            <h2>Supporting documents</h2>
            <div className="stack" style={{ marginTop: "12px" }}>
              {claim.documents.map((doc) => (
                <article key={doc.name} className="doc-card">
                  <h3>{doc.name}</h3>
                  <p className="step-meta">{formatClaimType(doc.type)}</p>
                  <p className="prose-block">{doc.content}</p>
                </article>
              ))}
            </div>
          </div>

          <PolicyAndCustomerPanels claim={claim} />
        </div>

        <div className="stack">
          <DecisionCard
            claim={claim}
            handlers={handlers}
            selectedHandler={selectedHandler}
            signingOff={signingOff}
            signOffError={signOffError}
            onSelectHandler={setSelectedHandler}
            onSignOff={handleSignOff}
          />

          <div className="panel">
            <h2>Agent activity</h2>
            {claim.steps.length === 0 ? (
              <p className="muted" style={{ marginTop: "8px" }}>
                No agent activity yet.
              </p>
            ) : (
              <ol className="step-list">
                {claim.steps.map((step) => (
                  <li key={step.id} className="step-item">
                    <span className="step-meta">
                      {step.step_type} · {step.created_at}
                    </span>
                    <span>{step.message}</span>
                  </li>
                ))}
              </ol>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
