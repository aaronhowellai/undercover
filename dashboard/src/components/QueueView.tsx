import {
  formatClaimType,
  formatMoney,
  formatStatus,
  type ClaimStatus,
  type ClaimSummary,
} from "../api";

export type StatusFilter = "all" | ClaimStatus;

interface QueueViewProps {
  readonly claims: readonly ClaimSummary[];
  readonly filter: StatusFilter;
  readonly onFilterChange: (filter: StatusFilter) => void;
  readonly onSelectClaim: (claimId: string) => void;
}

const FILTER_OPTIONS: { key: StatusFilter; label: string }[] = [
  { key: "all", label: "All claims" },
  { key: "waiting", label: "Waiting" },
  { key: "in_progress", label: "In progress" },
  { key: "waiting_for_sign_off", label: "Waiting for sign-off" },
  { key: "decided", label: "Decided" },
];

function countFor(claims: readonly ClaimSummary[], key: StatusFilter): number {
  if (key === "all") return claims.length;
  return claims.filter((claim) => claim.status === key).length;
}

export function QueueView({
  claims,
  filter,
  onFilterChange,
  onSelectClaim,
}: QueueViewProps) {
  const visible =
    filter === "all"
      ? claims
      : claims.filter((claim) => claim.status === filter);

  return (
    <section aria-label="Claims queue">
      <div className="page-header">
        <h1>Claims queue</h1>
      </div>

      <div className="summary-grid" role="group" aria-label="Filter by status">
        {FILTER_OPTIONS.map((option) => (
          <button
            key={option.key}
            type="button"
            className={`summary-card${filter === option.key ? " is-selected" : ""}`}
            aria-pressed={filter === option.key}
            onClick={() => {
              onFilterChange(option.key);
            }}
          >
            <span className="summary-label">{option.label}</span>
            <span className="summary-count">
              {countFor(claims, option.key)}
            </span>
          </button>
        ))}
      </div>

      <div className="panel table-wrap">
        {visible.length === 0 ? (
          <p className="muted">No claims match this status.</p>
        ) : (
          <table className="claims-table queue-table">
            <colgroup>
              <col className="col-claim" />
              <col className="col-customer" />
              <col className="col-summary" />
              <col className="col-type" />
              <col className="col-money" />
              <col className="col-date" />
              <col className="col-status" />
              <col className="col-decision" />
              <col className="col-money" />
            </colgroup>
            <thead>
              <tr>
                <th>Claim</th>
                <th>Customer</th>
                <th>Summary</th>
                <th>Type</th>
                <th>Claimed</th>
                <th>Submitted</th>
                <th>Status</th>
                <th>Decision</th>
                <th>Payout</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((claim) => (
                <tr key={claim.claim_id}>
                  <td>
                    <button
                      type="button"
                      className="claim-link"
                      onClick={() => {
                        onSelectClaim(claim.claim_id);
                      }}
                    >
                      {claim.claim_id}
                    </button>
                  </td>
                  <td className="customer-cell">{claim.customer_name}</td>
                  <td className="summary-cell" title={claim.summary}>
                    {claim.summary}
                  </td>
                  <td className="muted">{formatClaimType(claim.claim_type)}</td>
                  <td className="mono">{formatMoney(claim.amount_claimed)}</td>
                  <td className="mono muted">{claim.submitted_on}</td>
                  <td>
                    <span className={`status-pill status-${claim.status}`}>
                      {formatStatus(claim.status)}
                    </span>
                  </td>
                  <td>
                    {claim.decision ? (
                      <span className={`decision-${claim.decision}`}>
                        {claim.decision.charAt(0).toUpperCase() +
                          claim.decision.slice(1)}
                      </span>
                    ) : (
                      <span className="muted">—</span>
                    )}
                  </td>
                  <td className="mono">
                    {claim.payout !== null ? formatMoney(claim.payout) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
