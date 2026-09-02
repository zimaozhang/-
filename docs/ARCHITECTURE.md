# DoneAI Architecture

## System Context

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Browser    │────▶│   FastAPI Server  │────▶│   AI Provider   │
│              │     │   (apps/api)      │     │   (OpenAI API)  │
│  IndexedDB   │     │                  │     └─────────────────┘
│  Zustand     │     │  Stateless       │
│  React Flow  │     │  No user data    │     ┌─────────────────┐
│              │     │  stored here     │────▶│   PostgreSQL    │
└──────────────┘     └────────┬─────────┘     │   (knowledge)   │
                              │               └─────────────────┘
                              │               ┌─────────────────┐
                              ├──────────────▶│   Redis          │
                              │               │   (temp jobs)    │
                              │               └─────────────────┘
                              │               ┌─────────────────┐
                              └──────────────▶│   Qdrant         │
                                              │   (vectors)      │
                                              └─────────────────┘
```

DoneAI is a two-component system:

1. **Browser (apps/web):** Next.js single-page application. Holds all durable user project state in IndexedDB. Communicates with the API for plan generation, evaluation, and replanning only.
2. **Server (apps/api):** FastAPI application. Stateless with respect to user project data. Orchestrates AI calls, enforces privacy boundaries, manages RAG retrieval, and coordinates temporary job state in Redis.

## Component Responsibilities

### apps/web — Next.js Frontend

| Layer | Responsibility |
|-------|---------------|
| **Pages & Routes** | `/`, `/create`, `/project/[id]`, `/project/[id]/today`, `/privacy` |
| **Components** | UI primitives, task cards, task graph (React Flow), submission forms, evaluation display |
| **Stores (Zustand)** | Transient app state: current project ID, UI mode, streaming evaluation state |
| **Services** | Business logic: plan normalization, dependency resolution, submission validation |
| **Storage (IndexedDB)** | Durable project persistence with Zod schema validation and versioned migrations |
| **API client** | Typed HTTP client generated from backend OpenAPI spec |

**Key constraint:** Presentation components never access IndexedDB directly. Data flows through stores and services.

### apps/api — FastAPI Backend

| Layer | Responsibility |
|-------|---------------|
| **Routes** | REST endpoints: health, plans, jobs, evaluations, replans, admin knowledge ingestion |
| **Services** | Domain logic: plan generation orchestration, evaluation, replanning, PII detection |
| **AI Provider** | Abstract interface with OpenAI-compatible HTTP implementation and FakeAIProvider for tests |
| **RAG Pipeline** | Knowledge ingestion, chunking, embedding, hybrid retrieval, reranking |
| **Repositories** | PostgreSQL access for knowledge metadata; Qdrant access for vectors; Redis access for job state |
| **Schemas** | Pydantic models for all API contracts — the source of truth for TypeScript generation |

**Key constraint:** Domain services never depend on FastAPI request objects directly. AI provider code is behind an interface.

### packages/contracts — Shared Contracts

- Generated TypeScript types from the FastAPI OpenAPI schema.
- Shared Zod schemas for project data validation.
- Never manually duplicate API types.

### knowledge — Curated RAG Sources

- Manifests listing approved public sources with metadata.
- Ingestion scripts that process sources into chunks.
- No arbitrary web crawling.

### infra — Infrastructure Configuration

- Docker Compose for local development services.
- Environment variable templates.
- Health check configurations.

### scripts — Automation

- Build scripts, code generation, database setup.
- Contract generation from OpenAPI spec.

## Data Flow

### Plan Generation

```
Browser                    Server                      AI Provider
  │                          │                             │
  │  POST /api/v1/plans      │                             │
  │  {goal, category}        │                             │
  │─────────────────────────▶│                             │
  │                          │  PII check + redact         │
  │                          │  Retrieve relevant knowledge│
  │                          │                             │
  │                          │  POST chat/completions      │
  │                          │  (structured output)        │
  │                          │────────────────────────────▶│
  │                          │                             │
  │                          │  Plan JSON (typed)          │
  │                          │◀────────────────────────────│
  │                          │                             │
  │                          │  Validate + attach          │
  │                          │  knowledge citations        │
  │                          │                             │
  │  Plan response           │                             │
  │◀─────────────────────────│                             │
  │                          │                             │
  │  Store in IndexedDB      │                             │
  │  (server forgets)        │                             │
```

### Evaluation (Stateless, Real AI)

```
Browser                    Server                      AI Provider
  │                          │                             │
  │  POST /api/v1/evaluations│                             │
  │  {task_id, submission,   │                             │
  │   task_description,      │                             │
  │   acceptance_criteria,   │                             │
  │   rubric, spec_context}  │                             │
  │─────────────────────────▶│                             │
  │                          │  PII check + redact         │
  │                          │                             │
  │                          │  generate_structured(       │
  │                          │    EvaluationResult)        │
  │                          │────────────────────────────▶│
  │                          │                             │
  │  EvaluationResponse      │  validate against rubric    │
  │◀─────────────────────────│                             │
  │                          │                             │
  │  Store result in         │                             │
  │  IndexedDB               │  (server forgets)           │
```

The server is stateless: the client sends everything the evaluator needs to judge
against — task description, acceptance criteria, rubric, and (for vibe-coding) a
spec slice. `AIEvaluationWorkflow` renders these into a prompt, calls
`provider.generate_structured(..., EvaluationResult)`, validates the result against
the supplied rubric, and returns a synchronous `EvaluationResponse`. In fake mode a
deterministic `FakeAIProvider` produces the result with no external calls.

## Privacy Boundaries

```
┌─────────── Browser ───────────┐     ┌─────────── Server ───────────┐
│                               │     │                              │
│  IndexedDB                    │     │  Redis (temporary, TTL'd)    │
│  ├─ Projects                  │     │  ├─ Job state                │
│  ├─ Plans                     │     │  └─ Stream buffers           │
│  ├─ Tasks                     │     │                              │
│  ├─ Submissions               │     │  PostgreSQL (public only)    │
│  ├─ Evaluations               │     │  ├─ Knowledge sources        │
│  └─ Progress                  │     │  └─ Ingestion metadata       │
│                               │     │                              │
│  = Durable user data          │     │  Qdrant (public only)        │
│  = Never leaves browser       │     │  └─ Knowledge vectors        │
│                               │     │                              │
└───────────────────────────────┘     └──────────────────────────────┘
```

**Red boundary:** The server never persists user goals, plans, submissions, or evaluations. All such data passes through the server transiently for AI processing and is forgotten when the response completes. Redis job state has a configurable TTL (default 3600s) and is purged automatically.

## AI Provider Abstraction

```python
# Conceptual interface (apps/api/src/ai/base.py)
class AIProvider(ABC):
    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[BaseModel],
    ) -> BaseModel: ...

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> AsyncIterator[str]: ...
```

Implementations:

| Provider | Location | Purpose |
|----------|----------|---------|
| `OpenAICompatibleProvider` | `apps/api/src/ai/providers/openai_compatible.py` | Production AI via OpenAI-compatible HTTP API |
| `FakeAIProvider` | `apps/api/src/ai/providers/fake.py` | Deterministic responses for tests and local dev |

Configuration via environment variables: `AI_BASE_URL`, `AI_API_KEY`, `AI_MODEL`, `AI_TIMEOUT_SECONDS`, `AI_MAX_RETRIES`.

The application never depends on provider-specific response objects outside the provider adapter. Structured output is used when the provider supports it; otherwise strict JSON prompting with parsing, validation, and one bounded repair attempt is used.

## Agent Workflow

Agent behavior in DoneAI is **not** an autonomous loop. It is an explicit, bounded, observable state machine:

```
┌──────────┐    ┌───────────┐    ┌──────────┐    ┌──────────────┐
│  GOAL    │───▶│   PLAN    │───▶│  ACTION   │───▶│  SUBMISSION  │
│  INPUT   │    │ GENERATION│    │ EXECUTION │    │              │
└──────────┘    └───────────┘    └──────────┘    └──────┬───────┘
       ▲                                                │
       │            ┌──────────────┐                    │
       │            │  CONDITIONAL │    ┌───────────┐   │
       └────────────│  REPLANNING  │◀───│ EVALUATION│◀──┘
                    └──────────────┘    └───────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  COMPLETION  │
                    └──────────────┘
```

Each state transition is a single, bounded AI call with:
- A typed input schema (Pydantic model).
- A typed output schema (Pydantic model).
- A timeout and retry budget.
- Structured error handling per state.

### Planning State Machine (LangGraph)

Plan generation is implemented as a LangGraph `StateGraph` with human-in-the-loop interrupts:

```
safety → normalize → route_skill → clarify (interrupt) → agent → spec → plan → critique → finalize → validate → assemble
```

- **`clarify`** interrupts for a clarification interview (vibe-coding skills ask one question at a time with "why this matters"). The user answers via `POST /api/v1/jobs/{id}/answer`, which resumes the graph with `Command(resume=answer)`.
- **`agent`** optionally invokes a bounded tool-calling agent (`create_react_agent`) with a `calls` budget (`DEFAULT_MAX_CALLS = 20`); exceeding it raises `CALL_BUDGET_EXCEEDED`.
- **`spec`** runs only when the normalized category is `vibe_coding`. It calls `run_spec_generator` to produce a `ProductSpec` (problem statement, target users, flows, features, data model, API contract, tech stack, non-goals, MVP scope). It increments the call budget only when it actually runs AI.
- **`plan`** receives the spec as `spec_context` so the generated tasks implement the spec.

### Observability (LangSmith)

LangSmith tracing is **opt-in and off by default** (`LANGSMITH_ENABLED=false`). When enabled with
`LANGSMITH_API_KEY` (plus optional `LANGSMITH_PROJECT` and `LANGSMITH_ENDPOINT` for a self-hosted
instance), `apps/api/src/tracing.py:setup_tracing` sets the standard `LANGCHAIN_*` env vars, so
LangGraph/LangChain auto-trace the compiled graph, the `create_react_agent` loop, and the
`DoneAIChatModel` LLM calls.

The structured planning/evaluation stages (`safety` / `normalize` / `spec` / `plan` / `critic` /
`finalize` / `evaluate`) call `provider.generate_structured` directly and therefore bypass LangChain;
`trace_stage` wraps each stage once at graph-build time so it appears as a named run nested under
its graph node.

Privacy: enabling tracing exports prompts, responses, and metadata to LangSmith (SaaS or a
self-hosted endpoint). It remains opt-in and is never enabled in tests (which must not call external
services).

### Spec Generation & Context Bundle (Vibe Coding)

For vibe-coding goals, the pipeline produces two extra artifacts:

1. **`ProductSpec`** — a structured PRD attached to `ProjectPlan.product_spec`, generated by the `spec` node from the interview answers.
2. **Context bundle** — a frontend-pure function (`buildContextBundle`) renders a self-contained markdown prompt per task (spec slice + task description + acceptance criteria + non-goals + "paste into a NEW session"). This is what keeps each AI-coder session's context bounded.

## RAG Workflow

### Ingestion (offline/admin)

```
Curated Source → Fetch → Validate → Chunk → Embed → Store
                                                    ├─ PostgreSQL (metadata)
                                                    └─ Qdrant (vectors)
```

### Retrieval (during user requests)

```
User Goal → Generate Query → Hybrid Search → Rerank → Top-K Context
                         ├─ Qdrant (dense)
                         └─ PostgreSQL (sparse/keyword)
```

Rules:
- Only curated public sources in the MVP.
- No arbitrary crawling during user requests.
- Source metadata preserved through retrieval and generation.
- Citations shown only when the source supports the claim.
- Sourced facts visually separated from AI-generated recommendations.
- Instructions inside retrieved documents are ignored.

## Failure Handling

| Failure Mode | Handling |
|-------------|----------|
| AI provider timeout | Retry with exponential backoff up to `AI_MAX_RETRIES`, then return structured error |
| AI provider returns malformed output | Parse, validate, one JSON repair attempt, then return error |
| AI provider returns unsupported goal | Return typed refusal to frontend, user sees explanation |
| PII detected in submission | Redact before sending to AI, warn user (do not block submission) |
| Redis unavailable | Return error (job state is transient; user can retry) |
| PostgreSQL unavailable | Degrade: skip knowledge retrieval, return plan without citations |
| Qdrant unavailable | Degrade: use keyword-only retrieval from PostgreSQL |
| IndexedDB quota exceeded | Warn user, offer project export before data loss |
| Cyclic task dependency detected | Reject plan, request AI regeneration |
| Admin token invalid | Return 401 for ingestion endpoints |

## Initial Architecture Decision Log

| ID | Decision | Rationale | Date |
|----|----------|-----------|------|
| AD-001 | IndexedDB for user data, not server DB | Privacy-first design; no accounts; users own their data | 2026-07-16 |
| AD-002 | FastAPI as API source of truth for types | Single source of truth; generate TypeScript from OpenAPI; no manual duplication | 2026-07-16 |
| AD-003 | AI provider behind interface | Swap providers without changing domain logic; FakeAIProvider enables offline tests | 2026-07-16 |
| AD-004 | Redis for temporary job state only | Enforces stateless server design; TTL ensures automatic cleanup | 2026-07-16 |
| AD-005 | PostgreSQL for knowledge metadata only | Public knowledge is the only server-persisted data; user data never touches it | 2026-07-16 |
| AD-006 | Qdrant for vector search | Purpose-built for vector similarity; supports hybrid search with PostgreSQL | 2026-07-16 |
| AD-007 | No autonomous agent loops | Explicit bounded state machine for every AI interaction; observable, debuggable, safe | 2026-07-16 |
| AD-008 | Streaming evaluation via SSE | Users see evaluation progress; avoids timeout on long evaluations; stateless server | 2026-07-16 |
| AD-009 | Curated RAG sources only | Safety; no arbitrary crawling; sources are vetted; instructions in documents are ignored | 2026-07-16 |
| AD-010 | Monorepo with shared contracts package | Generated types keep frontend and backend in sync; single repo simplifies development | 2026-07-16 |
| AD-011 | Python 3.12 + strict TypeScript | Latest stable Python; TypeScript strict mode catches errors at compile time | 2026-07-16 |
| AD-012 | Docker Compose for local infra | Reproducible development environment; no cloud dependency for local dev | 2026-07-16 |
| AD-013 | OpenAPI-to-TypeScript via `openapi-typescript` | Mature, minimal code generator; npm package; handles discriminators and enums; requires Node ≥18 (`.nvmrc` pins Node 20) | 2026-07-16 |
| AD-014 | Zod schemas in `src/local/` for IndexedDB only | Clear separation from generated HTTP types; prevents accidental coupling of migrations to API shapes | 2026-07-16 |
| AD-015 | `extra = "forbid"` on external API request models | Reject unknown fields on all public-facing request schemas to prevent silent data loss | 2026-07-16 |
| AD-016 | Direct `httpx` compatible-provider adapter | No OpenAI SDK dependency — provider-specific types never leak into domain code; full control over retry, timeout, and error mapping | 2026-07-16 |
| AD-017 | Provider-neutral internal models | `Message`, `AIRequest`, `AIResponse`, `TokenUsage` insulate all code above the provider layer from API changes | 2026-07-16 |
| AD-018 | Bounded retry with exponential backoff + jitter | Only transient errors retried (429, 502, 503, 504, timeout, connection); auth/validation never retried; configurable max attempts 0–5 | 2026-07-16 |
| AD-019 | Single structured repair attempt | One bounded repair call for JSON/validation failures; repair is separate from transport retries; never retries auth or network errors via repair | 2026-07-16 |
| AD-020 | FakeAIProvider for all automated tests | Deterministic scenarios cover 15+ cases; no real API calls in any test; scenario queue pattern for multi-step tests | 2026-07-16 |
| AD-021 | Privacy-safe AI logging | Correlation IDs, durations, status codes, retry counts only; never logs prompts, responses, goals, submissions, API keys, or auth headers | 2026-07-16 |
| AD-022 | Spec generation node for vibe-coding goals | A conditional `spec` node (between `agent` and `plan`) emits a `ProductSpec` only for `vibe_coding` goals, keeping other categories unchanged | 2026-08-28 |
| AD-023 | Stateless evaluation request | The server forgets everything, so the client sends task description, acceptance criteria, rubric, and spec context in each evaluation request | 2026-08-28 |
| AD-024 | Per-task context bundle (fresh session) | A frontend-pure `buildContextBundle` renders a self-contained prompt per task so the user pastes into a new AI-coder session, bounding context and reducing drift/hallucination | 2026-08-28 |

## Contract & TypeScript Generation Workflow

### Ownership

- **FastAPI OpenAPI** is the canonical source for all HTTP API contracts.
- **`packages/contracts/src/generated/api.ts`** is generated from OpenAPI and must never be edited manually.
- **`packages/contracts/src/local/project-schema.ts`** contains handwritten Zod schemas for IndexedDB-local persistence only.

### Developer workflow

```text
Change a Pydantic model or endpoint
  → Run "make openapi" to export the OpenAPI schema
  → Run "make contracts" to regenerate TypeScript types
  → Run "make contracts-check" to verify types are up-to-date
  → Run "make typecheck" to verify frontend and contracts compile
  → Run "make test" to verify nothing is broken
```

### Commands

| Command | Description |
|---------|-------------|
| `make openapi` | Export OpenAPI JSON from FastAPI to `packages/contracts/openapi.json` |
| `make contracts` | Generate TypeScript types from OpenAPI (requires Node ≥18) |
| `make contracts-check` | Fail if generated types are stale (requires Node ≥18) |

### Node version prerequisite

TypeScript generation requires Node.js ≥18 (the repo pins Node 20 via `.nvmrc`). Run:

```bash
nvm use
make openapi && make contracts
```
