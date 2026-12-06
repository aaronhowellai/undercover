# Status

Pilot implementation in progress (Phases 1–2 complete):

- `backend/`: SQLite database (`backend/db.py`), Pydantic models (`backend/models.py`), idempotent seeding from `data/`, read APIs, and workflow APIs (`start_claim`, `add_claim_step`, `record_decision`, `pay_claim` with the $1,000 sign-off block, and `sign_off_claim`).
- `agent/`: hello-world skeleton (upcoming in Phase 3).
- `dashboard/`: hello-world skeleton (upcoming in Phases 4–5).
- `e2e/`: health check test (upcoming in Phase 6).

## Commands

- `npm run dev` — start backend and dashboard
- `npm run check` — run Python, TypeScript, and Playwright checks
