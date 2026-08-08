# DoneAI Implementation Plan

> **Living document.** Update this plan as milestones are completed, decisions change, or new work is discovered. Every check-in should reflect reality.

## Milestones

### M0: Repository Scaffold ✅

**Goal:** Initialized monorepo with documentation, configuration, health-check applications, and infrastructure.

- [x] Root configuration files (`.gitignore`, `.editorconfig`, `.env.example`, `README.md`)
- [x] Documentation (`PRODUCT_SPEC.md`, `ARCHITECTURE.md`, `PRIVACY.md`, `IMPLEMENTATION_PLAN.md`)
- [x] Agent execution-plan instructions (`.agent/PLANS.md`)
- [x] Monorepo directory structure
- [x] Docker Compose for PostgreSQL, Redis, Qdrant
- [x] Frontend health-check placeholder (`/`)
- [x] Backend health-check (`GET /health`)
- [x] Makefile with all required commands
- [x] All commands passing (lint, typecheck, test)

**Acceptance criteria:**
- `make setup` completes without errors
- `make docker-up` starts all three infrastructure containers
- `make dev` starts both frontend and backend
- `curl http://localhost:8000/health` returns `{"status":"ok"}`
- `curl http://localhost:3000` returns the DoneAI placeholder page
- `make lint`, `make typecheck`, `make test` all pass

**Test requirements:**
- Frontend: placeholder page renders (Vitest)
- Backend: `GET /health` returns 200 (pytest)

---

### M1: API Contracts & Code Generation ✅

**Goal:** Establish the API schema as the source of truth and generate typed TypeScript contracts.

- [x] Pydantic models for all API endpoints (common, plan, evaluation, replan, knowledge)
- [x] FastAPI route stubs with correct request/response models (health → 200, others → 501)
- [x] OpenAPI schema generation (`make openapi`)
- [x] TypeScript contract generation wired (`scripts/generate-contracts.mjs`) — **blocked on Node ≥18**
- [x] Zod schemas for IndexedDB project data (in `packages/contracts/src/local/`)
- [x] Schema versioning with `detectSchemaVersion` migration helper
- [x] Fixtures for valid and invalid project data

**Acceptance criteria:**
- `make openapi` exports deterministic OpenAPI JSON ✅
- TypeScript generation wiring complete; execution blocked by Node v12 ✅ (documented)
- All API route stubs return correct status codes (health 200, plans/eval/replan/ingest 501) ✅
- OpenAPI docs visible at `/docs` ✅
- Zod schemas validate sample project data ✅
- 111 backend tests passing ✅
- Ruff linting passing ✅
- All intended success response schemas documented in OpenAPI ✅

**Test results:** 111/111 passed (83 model, 20 endpoint contract, 20 OpenAPI, 1 health)

**Environmental blocker:** Node.js v12.22.9 — TypeScript generation cannot execute.
`openapi-typescript` requires Node ≥18. All wiring, scripts, and documentation are in place.
Run `make openapi && make contracts` after upgrading Node.

---

### M2: AI Provider Abstraction ✅

**Goal:** Provider-agnostic AI interface with FakeAIProvider for tests and local development.

- [x] `AIProvider` abstract base class with generate, generate_structured, generate_stream
- [x] `OpenAICompatibleProvider` implementation via httpx (direct HTTP, no SDK dependency)
- [x] `FakeAIProvider` with 15 deterministic scenarios (valid, invalid, timeout, auth, rate-limit, repair, etc.)
- [x] Structured output handling with JSON extraction and one bounded repair attempt
- [x] Bounded retry with exponential backoff + jitter (configurable, injectable sleep/random)
- [x] Async semaphore concurrency guard (process-local, cancel-safe)
- [x] 11 typed provider errors (retryable/non-retryable, safe metadata only)
- [x] Provider-neutral internal models (messages, requests, responses, token usage)
- [x] Privacy-safe structured logging (no prompts, responses, or secrets)
- [x] Configuration validation at startup (fake mode needs no API key)
- [x] Provider factory with dependency injection support

**Test results:** 96 AI tests + 111 existing = 207/207 passed

**Acceptance criteria:**
- `FakeAIProvider` returns valid typed responses for plan generation and evaluation
- `OpenAICompatibleProvider` works with any OpenAI-compatible endpoint
- Malformed model output triggers JSON repair, then error
- Timeout and retry behavior matches configuration

**Test requirements:**
- Unit tests for both providers
- Tests for malformed output, timeout, retry exhaustion
- No test calls a real external API

---

### M3: Plan Generation

**Goal:** Turn a user goal into a validated structured plan.

- [ ] Goal normalization (clarify, categorize, detect unsupported)
- [ ] Unsupported goal detection and refusal
- [ ] PII detection and redaction pipeline
- [ ] Plan generation orchestration (AI call + validation)
- [ ] Plan validation (no cycles, at least one available task, rubrics present)
- [ ] Knowledge retrieval integration (RAG context injection)
- [ ] `POST /api/v1/plans` implementation

**Acceptance criteria:**
- Valid goal → structured plan with stages, tasks, dependencies, rubrics
- Unsupported goal → typed refusal response
- Plan has no dependency cycles
- At least one task is immediately available
- PII is redacted before AI call

**Test requirements:**
- Plan generation with FakeAIProvider
- Unsupported goal refusal
- PII redaction
- Cycle detection
- Knowledge citation attachment

---

### M4: Project State & IndexedDB

**Goal:** Durable local project storage with Zod validation.

- [ ] IndexedDB service layer (open, upgrade, CRUD)
- [ ] Project, Plan, Task, Submission, Evaluation Zod schemas
- [ ] Schema versioning and migration
- [ ] Zustand stores for transient app state
- [ ] Export/import (JSON download/upload)
- [ ] Project deletion

**Acceptance criteria:**
- Project survives browser reload
- Schema migration upgrades old data without loss
- Export produces valid JSON; import restores project
- Components access data through stores, not IndexedDB directly

**Test requirements:**
- IndexedDB service unit tests
- Zod schema validation tests
- Zustand store tests
- Migration tests

---

### M5: Frontend Shell & Navigation

**Goal:** All routes render with correct structure, navigation works, privacy notice present.

- [ ] `/` — Landing page with goal input
- [ ] `/create` — Goal creation and plan review flow
- [ ] `/project/[id]` — Task map with React Flow
- [ ] `/project/[id]/today` — Focused current task view
- [ ] `/privacy` — Privacy notice
- [ ] Layout with navigation
- [ ] Dark spatial canvas design
- [ ] Glass-like task cards
- [ ] Responsive layout
- [ ] Keyboard accessibility

**Acceptance criteria:**
- All routes render without errors
- Navigation between routes works
- Privacy notice is accessible from every page
- Design matches visual direction (dark canvas, aurora gradients, glass cards)
- All interactive elements are keyboard accessible

**Test requirements:**
- Component tests for each route
- Accessibility checks on interactive elements
- Playwright smoke test for navigation

---

### M6: Task Map & Progress Visualization

**Goal:** Interactive React Flow graph showing task dependencies and progress.

- [ ] Task node component with status states
- [ ] Dependency edge rendering
- [ ] Auto-layout for task graph
- [ ] Status-based node styling (available, locked, in-progress, passed, failed)
- [ ] Click to navigate to task detail
- [ ] Animation for state transitions
- [ ] Reduced-motion support

**Acceptance criteria:**
- Graph renders without layout overlaps
- Available tasks are visually distinct from locked
- Completed tasks glow
- Click navigates to task detail
- Animation is disabled when `prefers-reduced-motion` is set

**Test requirements:**
- Component tests for each node state
- Dependency resolution logic tests
- Playwright test for graph interaction

---

### M7: Submission & Streaming Evaluation

**Goal:** Submit work and watch AI evaluation stream in real time.

- [ ] Multi-type submission form (text, markdown, code, URL, checklist)
- [ ] Submission validation by type
- [ ] `POST /api/v1/evaluations` implementation
- [ ] SSE streaming from backend
- [ ] Evaluation event display (rubric item-by-item)
- [ ] Final verdict: pass, revise, skip
- [ ] Progress update after evaluation

**Acceptance criteria:**
- Each submission type has appropriate input UI
- Evaluation streams event-by-event to the browser
- Final verdict is displayed with rubric-anchored feedback
- Progress updates after evaluation completes
- Error states handled (stream disconnect, timeout)

**Test requirements:**
- Submission validation tests
- Streaming evaluation with FakeAIProvider
- SSE client tests
- Error state tests

---

### M8: Replanning

**Goal:** Regenerate affected future tasks while preserving completed work.

- [ ] `POST /api/v1/replans` implementation
- [ ] Identify affected tasks (downstream of changes)
- [ ] Preserve completed/passed tasks
- [ ] Regenerate only future tasks
- [ ] Merge regenerated plan with preserved tasks
- [ ] Revalidate entire plan

**Acceptance criteria:**
- Completed tasks are unchanged after replan
- Only downstream tasks are modified
- Regenerated plan passes all validation
- User can review and accept/reject the replan

**Test requirements:**
- Replan with FakeAIProvider
- Completed task preservation
- Plan revalidation after replan
- Partial replan (only affected subtree)

---

### M9: RAG Pipeline

**Goal:** Curated knowledge ingestion and retrieval for improved plan quality.

- [ ] Knowledge source manifest format
- [ ] Ingestion script (fetch, chunk, embed, store)
- [ ] Deterministic chunking
- [ ] Embedding generation (via AI provider)
- [ ] Hybrid retrieval (Qdrant dense + PostgreSQL keyword)
- [ ] Local reranking
- [ ] Citation preservation through generation
- [ ] `POST /api/v1/admin/knowledge/ingest` (admin-protected)
- [ ] Instructions-in-documents ignored

**Acceptance criteria:**
- `POST /api/v1/admin/knowledge/ingest` processes a manifest of sources
- Retrieval returns relevant chunks for a query
- Citations appear in generated plans when sources support claims
- Sourced facts are visually distinct from AI recommendations
- Invalid admin token returns 401

**Test requirements:**
- Chunking tests
- Retrieval tests with known corpus
- Admin auth tests
- Citation attachment tests
- Instruction-ignoring tests

---

### M10: E2E Journey & Polish

**Goal:** Full primary journey works end-to-end; production readiness.

- [ ] Primary E2E journey automated (Playwright)
- [ ] Error states covered for all user actions
- [ ] Loading states for all async operations
- [ ] Empty states (no projects, no tasks available)
- [ ] Performance baseline (LCP < 2.5s, no layout shift)
- [ ] Final accessibility audit
- [ ] Documentation review and update

**Acceptance criteria:**
- E2E test passes: create goal → plan → task map → submit → evaluate → unlock next → reload → verify persistence → delete
- All error, loading, and empty states render correctly
- No accessibility violations on critical paths

**Test requirements:**
- Full Playwright E2E test
- Accessibility audit
- Performance baseline measurement

---

## Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| AI provider structured output reliability varies | Evaluation breaks on malformed output | JSON repair fallback; FakeAIProvider for tests |
| IndexedDB quota limits in browsers | Large projects may hit storage caps | Export before quota exceeded; warn user |
| SSE streaming compatibility | Some proxies/browsers buffer SSE | Chunked transfer encoding; fallback to polling |
| PII detection false positives | Legitimate text may be redacted | Conservative detection; show warning, not block |
| Qdrant/Redis unavailability in dev | Local setup friction | Docker Compose; graceful degradation paths |
| React Flow performance with large graphs | Lag on plans with 50+ tasks | Virtualization; collapse completed subtrees |

## Decisions

Record significant decisions with date and rationale. Reference `docs/ARCHITECTURE.md` for the architecture decision log.

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-07-16 | M0 scaffold as self-contained phase | Establish all conventions, tooling, and docs before feature work |
| 2026-07-16 | Contracts generated from OpenAPI, not hand-written | Single source of truth; prevents drift; enforced by AD-002 |
| 2026-07-16 | FakeAIProvider before real provider | Enables offline development and deterministic tests from day one |

---

## Next Milestone

**M5: Frontend and Backend Integration**

Implement task dependency transitions, evaluation-result application, project completion
rules, temporary in-memory jobs, and deterministic fake planning/evaluation/replanning
workflows before any real Agent prompts are connected.
