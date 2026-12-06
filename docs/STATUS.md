# Status

Pilot implementation in progress (Phases 1–5 complete):

- `backend/`: SQLite database (`backend/db.py`), Pydantic models (`backend/models.py`), idempotent seeding from `data/`, read APIs, and workflow APIs (`start_claim`, `add_claim_step`, `record_decision`, `pay_claim` with the $1,000 sign-off block, and `sign_off_claim`).
- `agent/`: LangChain `create_agent` on OpenRouter (`agent/main.py`) with backend-only API tools, step-by-step progress logging, and CLI (`agent/__main__.py`).
- `dashboard/`: OpenAI-inspired monochrome design system (`docs/BRAND.md`) with light/dark mode, claims queue with live polling (`QueueView.tsx`), full claim detail with activity timeline and handler sign-off (`ClaimDetailView.tsx`), and read-only agent instructions & policy wording (`InstructionsView.tsx`).
- `e2e/`: health check test (full pilot E2E suite upcoming in Phase 6).

## Commands

- `npm run dev` — start backend and dashboard
- `npm run check` — run Python, TypeScript, and Playwright checks
- `uv run -m agent` — work every waiting claim in queue order
- `uv run -m agent CLM-1001` — work a single claim
