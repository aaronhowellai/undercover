# Status

Pilot implementation in progress (Phases 1–3 complete):

- `backend/`: SQLite database (`backend/db.py`), Pydantic models (`backend/models.py`), idempotent seeding from `data/`, read APIs, and workflow APIs (`start_claim`, `add_claim_step`, `record_decision`, `pay_claim` with the $1,000 sign-off block, and `sign_off_claim`).
- `agent/`: LangChain `create_agent` on OpenRouter (`agent/main.py`) with backend-only API tools (`get_claim`, `get_policy`, `get_customer`, `get_policy_wording`, `record_decision`, `pay_claim`), step-by-step progress logging, and CLI (`agent/__main__.py`).
- `dashboard/`: hello-world skeleton (upcoming in Phases 4–5).
- `e2e/`: health check test (upcoming in Phase 6).

## Commands

- `npm run dev` — start backend and dashboard
- `npm run check` — run Python, TypeScript, and Playwright checks
- `uv run -m agent` — work every waiting claim in queue order
- `uv run -m agent CLM-1001` — work a single claim
