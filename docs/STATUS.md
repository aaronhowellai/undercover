# Status

Pilot implementation in progress (Phase 1 complete):

- `backend/`: SQLite database (`backend/db.py`), Pydantic models (`backend/models.py`), idempotent seeding from `data/` (25 claims, policies, plans, customers, handlers, policy wording, and read-only agent instructions), and read APIs (`GET /api/health`, `/api/claims`, `/api/claims/{claim_id}`, `/api/policies/{policy_id}`, `/api/customers/{customer_id}`, `/api/policy-wording`, `/api/instructions`, `/api/handlers`).
- `agent/`: hello-world skeleton (upcoming in Phase 3).
- `dashboard/`: hello-world skeleton (upcoming in Phases 4–5).
- `e2e/`: health check test (upcoming in Phase 6).

## Commands

- `npm run dev` — start backend and dashboard
- `npm run check` — run Python, TypeScript, and Playwright checks
