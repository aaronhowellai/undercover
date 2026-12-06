import { useCallback, useEffect, useState } from "react";
import { fetchClaims, type ClaimSummary } from "./api";
import { ClaimDetailView } from "./components/ClaimDetailView";
import { InstructionsView } from "./components/InstructionsView";
import { QueueView, type StatusFilter } from "./components/QueueView";

type ActiveTab = "queue" | "detail" | "instructions";

export function App() {
  const [claims, setClaims] = useState<ClaimSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [tab, setTab] = useState<ActiveTab>("queue");
  const [selectedClaimId, setSelectedClaimId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void fetchClaims()
      .then((data) => {
        if (!active) return;
        setClaims(data);
        setError(null);
      })
      .catch(() => {
        if (active) setError("Could not load claims from the backend.");
      });
    return () => {
      active = false;
    };
  }, []);

  const hasActiveWork = claims.some(
    (claim) => claim.status === "waiting" || claim.status === "in_progress",
  );

  const refreshClaims = useCallback(() => {
    void fetchClaims()
      .then((data) => {
        setClaims(data);
        setError(null);
      })
      .catch(() => {
        setError("Could not load claims from the backend.");
      });
  }, []);

  useEffect(() => {
    if (!hasActiveWork) return;
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        refreshClaims();
      }
    }, 2000);
    return () => {
      window.clearInterval(timer);
    };
  }, [hasActiveWork, refreshClaims]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <span className="brand-name">UnderCover</span>

        <nav className="nav-group" aria-label="Main navigation">
          <button
            type="button"
            className={`pill-btn${tab === "queue" || tab === "detail" ? " is-active" : ""}`}
            onClick={() => {
              setTab("queue");
            }}
          >
            Claims queue
          </button>
          <button
            type="button"
            className={`pill-btn${tab === "instructions" ? " is-active" : ""}`}
            onClick={() => {
              setTab("instructions");
            }}
          >
            Agent instructions
          </button>
        </nav>
      </header>

      <main>
        {error ? (
          <div className="alert-panel" role="alert">
            {error}
          </div>
        ) : null}

        {tab === "queue" ? (
          <QueueView
            claims={claims}
            filter={filter}
            onFilterChange={setFilter}
            onSelectClaim={(claimId) => {
              setSelectedClaimId(claimId);
              setTab("detail");
            }}
          />
        ) : null}

        {tab === "detail" && selectedClaimId ? (
          <ClaimDetailView
            claimId={selectedClaimId}
            onBack={() => {
              setTab("queue");
            }}
            onClaimUpdated={refreshClaims}
          />
        ) : null}

        {tab === "instructions" ? <InstructionsView /> : null}
      </main>
    </div>
  );
}
