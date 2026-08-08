# DoneAI

> Turn a goal into a path you can actually finish.

DoneAI creates an executable plan, gives you one task at a time, checks your work, and adjusts what comes next. No account required. Your projects stay in your browser.

## How It Differs From a Chatbot

| Chatbot | DoneAI |
|---------|--------|
| Conversational, unstructured | Structured plan with stages, tasks, dependencies |
| No task tracking | Live progress, locked/unlocked tasks, completion % |
| Generic encouragement | Rubric-based evaluation with specific feedback |
| Static advice | Dynamic replanning — adapts to your circumstances |
| Sessions lost on close | Projects persist in your browser (IndexedDB) |

## Privacy

DoneAI is anonymous by design. No accounts, no personal data collection, no persistent server-side storage of your projects. All project data lives in your browser's IndexedDB.

- **Fake mode (default)**: No external AI calls — everything runs locally.
- **Compatible mode**: Goals are sent to the configured AI provider for processing. No user data is stored on our servers.

Read [docs/PRIVACY.md](docs/PRIVACY.md) for details.

## Architecture

- [Product Specification](docs/PRODUCT_SPEC.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Privacy](docs/PRIVACY.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)

## Getting Started

### Prerequisites

- **Node.js 20+** — Use [nvm](https://github.com/nvm-sh/nvm): `nvm install 20 && nvm use 20`
- **Python 3.12+**
- Docker and Docker Compose (optional, for PostgreSQL/Redis/Qdrant)

### Setup

```bash
# Clone and enter the project
cd xingtu

# Use the correct Node version
nvm use

# Install dependencies
cd apps/api && pip install -e ".[dev]"
cd ../../apps/web && npm install
cd ../../packages/contracts && npm install

# Generate API contracts
cd ../.. && make openapi && make contracts
```

### Start the application

```bash
# Terminal 1 — Backend (port 8000)
cd apps/api && PYTHONPATH=. WORKFLOW_MODE=ai AI_PROVIDER_MODE=fake uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Frontend (port 3000)
cd apps/web && nvm use && npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

### Demo Script

**Before starting**: Open DevTools → Application → IndexedDB → doneai_projects → Clear.

1. **Landing page** — Shows product description, feature cards, privacy note, and any saved projects.
2. **Create a project** — Click "Start a project". Enter a goal:
   > Build a personal portfolio website in two weeks
3. **Watch generation** — Observe the 6-stage AI planning pipeline in real time:
   - Safety check → Goal clarification → Plan building → Gap review → Finalization → Validation
4. **Project map** — After generation completes, explore the React Flow task constellation. Toggle between Map and List views.
5. **Today's task** — Click "Go to Today's Task" or any task node. Start it, write a submission, and submit for evaluation.
6. **Evaluation** — See the rubric-based pass/revise feedback. If passed, the next task unlocks.
7. **Replan** — Return to the project page and click "Adjust Plan". Choose a reason, review the proposal, and apply or reject it.
8. **Reload** — Refresh the page. Confirm all progress, tasks, and evaluations are preserved.
9. **Delete** — Use the delete button to remove the project. All local data is gone.

### Clearing local data

To start fresh: open DevTools → Application → IndexedDB → doneai_projects → Clear.
Or use the "Delete All Local Projects" button on the Privacy page.

## Commands

| Command | Description |
|---------|-------------|
| `make openapi` | Export OpenAPI schema from FastAPI |
| `make contracts` | Generate TypeScript types from OpenAPI |
| `make contracts-check` | Verify generated types are current |
| `make lint` | Run all linters (ruff + eslint) |
| `make test` | Run all unit tests |
| `make e2e` | Run Playwright end-to-end tests |
| `make docker-up` | Start PostgreSQL, Redis, Qdrant |
| `make docker-down` | Stop infrastructure containers |

## Verification

```bash
# Backend
ruff check apps/api/src apps/api/tests
python -m pytest apps/api/tests -q          # 245 tests

# Frontend
cd apps/web && nvm use
npm run lint                                 # ESLint
npm run test                                 # Vitest (6 tests)
npm run build                                # Production build
npm run e2e                                  # Playwright E2E
```

## Known Limitations

- **No RAG grounding** — M5 generates plans from curated planning context only; no web search or knowledge retrieval
- **Fake evaluation** — Evaluations use deterministic fake responses; real AI evaluation is a future milestone (M7)
- **Process-local jobs** — Plan generation jobs live in backend process memory and expire after 1 hour; they do not survive server restart
- **Multi-tab** — Basic conflict detection via updatedAt; no formal conflict resolution dialog
- **Mobile** — Map view not optimized for narrow screens; use List view on mobile

## Stack

**Frontend:** Next.js App Router, TypeScript, Tailwind CSS, React Flow, Framer Motion, Zustand, IndexedDB, Zod

**Backend:** Python 3.12, FastAPI, Pydantic v2, HTTPX, PostgreSQL, Redis, Qdrant

**Testing:** Vitest, Playwright, pytest

## License

Proprietary. All rights reserved.
