# Status

The UnderCover claims pilot is complete:

- `backend/`: FastAPI + SQLite (`backend/db.py`, `backend/models.py`, `backend/main.py`) seeded idempotently from `data/` (25 claims, policies, plans, customers, handlers, policy wording, and read-only agent instructions; never reading `data/evals/` or `data/claims_manual.md`). Enforces the $1,000 payout sign-off block on `POST /api/claims/{claim_id}/pay` until a handler signs off via `POST /api/claims/{claim_id}/sign-off`.
- `agent/`: LangChain `create_agent` on OpenRouter (`agent/main.py`, `agent/__main__.py`) using `openai/gpt-6-luna` with low reasoning effort by default (or `MODEL_NAME` if set). Reaches claims, policies, customer history, policy wording, and its instructions exclusively through the backend API, logging step-by-step progress as it works.
- `dashboard/`: React + Vite + TypeScript dashboard styled per `docs/BRAND.md` (light/dark monochrome editorial theme with semantic status pills). Includes the filterable claims queue with live polling, full claim detail with step-by-step agent activity and handler sign-off, and read-only agent instructions.
- `e2e/`: Playwright end-to-end tests (`e2e/health.spec.ts`, `e2e/pilot.spec.ts`) covering the queue, claim detail, over-$1,000 payment block and handler sign-off, and read-only instructions.

## Commands

- `npm run dev` — start the backend and dashboard
- `npm run check` — run all Python, TypeScript, and Playwright checks
- `uv run -m backend.seed` — rebuild the database from `data/`, putting every claim back in the queue
- `uv run -m agent` — work every waiting claim in queue order
- `uv run -m agent CLM-1001` — work a single claim
