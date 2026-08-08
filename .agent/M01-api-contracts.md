# M01: API Contracts & Code Generation

## Status
COMPLETE (with environmental block on TypeScript generation)

### M1.1 Contract-completeness patch applied (2026-07-16)

All 7 endpoints now document their future success contracts in OpenAPI while
continuing to return truthful 501 stubs at runtime.

**Previously missing OpenAPI schemas (now present):**
- `EvaluationResponse`, `EvaluationResult` — exposed via `response_model=EvaluationResponse`
- `ReplanResponse`, `ReplanProposal` — exposed via `response_model=ReplanResponse`
- `IngestionAcceptedResponse` — exposed via `response_model=IngestionAcceptedResponse`
- `AgentProgressEvent` — injected via `_patch_openapi()` in `main.py`
- `IngestionResult` — injected via `_patch_openapi()` in `main.py`

**Route changes:**
- All stub endpoints now declare their future success `response_model` and
  `status_code` while returning `Response(status_code=501)` at runtime.
- SSE endpoint documents `AgentProgressEvent` via `$ref` under `text/event-stream`.
- Error responses use explicit `model: ApiErrorResponse` references.

## Goal
Establish FastAPI Pydantic models as the canonical source of truth for every public API contract. Implement contract-only endpoint stubs with comprehensive OpenAPI documentation. Set up OpenAPI-to-TypeScript generation pipeline. Refactor handwritten Zod schemas to cover only IndexedDB-local persistence data.

## Dependencies
- M0: Repository Scaffold ✅
- Python 3.12 ✅
- Node.js ≥18 ❌ (v12.22.9 — TypeScript generation blocked)

## Current repository state (verified 2026-07-16)

### apps/api
- `src/main.py` — FastAPI app with CORS, health router
- `src/config.py` — Pydantic Settings for env config
- `src/routes/health.py` — GET /health → {"status":"ok"}
- `src/routes/__init__.py` — exports health_router
- `tests/test_health.py` — 1 async test, passes
- `pyproject.toml` — deps: fastapi[standard], pydantic, httpx, redis, psycopg2-binary, qdrant-client, pydantic-settings, python-dotenv; dev: pytest, pytest-asyncio

### packages/contracts
- `src/schemas.ts` — Zod schemas for Task, Stage, Plan, Project with enums
- `src/index.ts` — re-exports schemas
- `package.json` — `@doneai/contracts` with zod, typescript
- No `src/local/` or `src/generated/` directories
- No fixtures
- No tests

### Environment
- Node v12.22.9 — cannot run modern TypeScript tooling or generators
- Python 3.12.7 — fully functional
- Docker Compose config valid, daemon inaccessible

## Scope

### In scope
- Pydantic v2 models for all API contracts (common, plan, evaluation, replan, knowledge)
- Endpoint stubs with accurate OpenAPI (health functional, others → 501)
- Admin token dependency on knowledge ingestion stub
- OpenAPI export script (`make openapi`)
- TypeScript generation wiring (commands, scripts, directory structure)
- Refactored local Zod schemas with `src/local/` directory
- Fixtures for valid/invalid project data
- Comprehensive backend tests (models + endpoint contracts + OpenAPI)
- Documentation updates

### Explicit non-goals
- Real AI calls, Redis jobs, PostgreSQL, Qdrant, RAG ingestion
- Evaluation or replanning logic
- Authentication beyond admin token header check
- SSE streaming implementation (stub only)
- Manual TypeScript API type duplication
- Fabricating generated output to work around Node version

## Contract ownership rules (M1 decisions)

1. FastAPI OpenAPI is the canonical source for network API contracts.
2. Generated TypeScript in `src/generated/` must never be edited manually.
3. Handwritten Zod schemas in `src/local/` cover only IndexedDB persistence.
4. Local schemas may import generated enum/scalar types but must not couple migrations to HTTP response shapes.
5. No manual duplication of API request/response interfaces in frontend code.
6. Generated files include a header: "AUTO-GENERATED — DO NOT EDIT MANUALLY."

## Affected files

### New files
- [ ] `.agent/M01-api-contracts.md` — this plan
- [ ] `apps/api/src/schemas/__init__.py`
- [ ] `apps/api/src/schemas/common.py` — error, health, job, citation models
- [ ] `apps/api/src/schemas/plan.py` — goal, stage, task, plan models
- [ ] `apps/api/src/schemas/evaluation.py` — submission, evaluation models
- [ ] `apps/api/src/schemas/replan.py` — replan models
- [ ] `apps/api/src/schemas/knowledge.py` — knowledge ingestion models
- [ ] `apps/api/src/routes/plans.py` — POST /api/v1/plans stub
- [ ] `apps/api/src/routes/jobs.py` — GET job events/result stubs
- [ ] `apps/api/src/routes/evaluations.py` — POST /api/v1/evaluations stub
- [ ] `apps/api/src/routes/replans.py` — POST /api/v1/replans stub
- [ ] `apps/api/src/routes/knowledge.py` — POST /api/v1/admin/knowledge/ingest stub
- [ ] `apps/api/src/routes/dependencies.py` — admin token dependency
- [ ] `apps/api/src/openapi.py` — OpenAPI export helper
- [ ] `apps/api/tests/conftest.py` — shared test fixtures
- [ ] `apps/api/tests/test_models_common.py`
- [ ] `apps/api/tests/test_models_plan.py`
- [ ] `apps/api/tests/test_models_evaluation.py`
- [ ] `apps/api/tests/test_models_replan.py`
- [ ] `apps/api/tests/test_models_knowledge.py`
- [ ] `apps/api/tests/test_endpoint_contracts.py`
- [ ] `apps/api/tests/test_openapi.py`
- [ ] `packages/contracts/src/local/project-schema.ts` — refactored local-only schemas
- [ ] `packages/contracts/src/local/project-schema.test.ts`
- [ ] `packages/contracts/src/generated/.gitkeep`
- [ ] `packages/contracts/fixtures/valid-project.json`
- [ ] `packages/contracts/fixtures/invalid-project-missing-fields.json`
- [ ] `packages/contracts/fixtures/invalid-project-duplicate-ids.json`
- [ ] `packages/contracts/fixtures/invalid-project-cyclic-deps.json`
- [ ] `packages/contracts/README.md`
- [ ] `scripts/generate-contracts.sh`

### Modified files
- [ ] `apps/api/src/main.py` — register new routers, OpenAPI metadata, operation ID config
- [ ] `apps/api/src/routes/__init__.py` — export all routers
- [ ] `apps/api/src/routes/health.py` — add response model
- [ ] `packages/contracts/src/index.ts` — export local + generated
- [ ] `packages/contracts/package.json` — add scripts for generation
- [ ] `packages/contracts/tsconfig.json` — update for new directory structure
- [ ] `Makefile` — add openapi, contracts, contracts-check targets
- [ ] `docs/ARCHITECTURE.md` — add AD-013, generation workflow
- [ ] `docs/IMPLEMENTATION_PLAN.md` — update M1 status
- [ ] `README.md` — add contract workflow section

## Implementation steps

1. [ ] Create execution plan (this file)
2. [ ] Create `apps/api/src/schemas/` package with all Pydantic models
3. [ ] Create route stubs for all endpoints
4. [ ] Create admin token dependency
5. [ ] Wire routes into main app with OpenAPI metadata
6. [ ] Create OpenAPI export helper and `make openapi` target
7. [ ] Set up TypeScript generation wiring (scripts, package.json commands)
8. [ ] Restructure packages/contracts: src/local/, src/generated/, fixtures/
9. [ ] Refactor local Zod schemas with tests
10. [ ] Write backend model validation tests
11. [ ] Write endpoint contract tests
12. [ ] Write OpenAPI quality tests
13. [ ] Update documentation
14. [ ] Run all commands and fix issues
15. [ ] Mark M1 complete in IMPLEMENTATION_PLAN.md

## Risks

| Risk | Mitigation |
|------|------------|
| Node v12 blocks TypeScript generation | Complete all wiring; mark generation as blocked; document exact command to run after upgrade |
| Large Pydantic model surface | Build incrementally; validate with tests at each layer |
| OpenAPI export stability | Deterministic sort keys; test for idempotent output |
| Zod schema duplication with API models | Clear separation: local/ for IndexedDB, generated/ for HTTP |

## Acceptance criteria

- [ ] All Pydantic models defined with constraints, enums, examples
- [ ] All 7 endpoints expose accurate OpenAPI documentation
- [ ] GET /health returns 200; contract-only POST endpoints return 501
- [ ] Admin ingestion requires admin token even as stub
- [ ] Structured error response used consistently
- [ ] Plan validation rejects cycles, missing deps, invalid rubrics
- [ ] Operation IDs are stable and unique
- [ ] `make openapi` exports deterministic JSON
- [ ] TypeScript generation is wired (blocked on Node, documented)
- [ ] Local Zod schemas are in src/local/ with fixtures and tests
- [ ] Backend tests cover models, endpoints, and OpenAPI
- [ ] No secrets in OpenAPI output
- [ ] All runnable commands pass
- [ ] Documentation updated

## Test plan

- [ ] Model tests: valid/invalid for each Pydantic model class
- [ ] Plan validation: cycles, duplicates, missing refs, rubric weights
- [ ] Endpoint tests: method, path, status, response model, content type, operation ID
- [ ] Admin endpoint: missing token, wrong token, correct token
- [ ] OpenAPI tests: generation succeeds, operation IDs unique, schemas present, no secrets
- [ ] Zod local schema tests: valid project, invalid fixtures, version validation
