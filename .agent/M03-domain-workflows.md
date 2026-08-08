# M03: Domain State Machine and Deterministic Fake Workflows

## Status
COMPLETE

## Goal
Implement the deterministic business foundation for the DoneAI lifecycle:
Goal → Plan job → Plan → Task state → Submission → Evaluation → Progress → Replan → Completion.

Pure domain state machine, fake workflows, temporary job system, functional endpoints (plans, jobs, SSE, evaluations, replans).

## M2 closure checks

### README.md — partially done, needs updates
- Need to document `WORKFLOW_MODE=fake` and fake-mode behavior

### docs/PRIVACY.md — needs temporary job disclosure
- Need to document in-memory temporary plan jobs with TTL

### generate_stream() tests — basic coverage exists, acceptable for M3
- Existing tests cover: normal SSE, [DONE], malformed data, HTTP failure
- Streaming is experimental; M3 SSE implementation does not depend on provider streaming

## Scope

### In scope
- Pure task/project state machine (no FastAPI, no DB, no AI)
- Task transitions: locked→available→in_progress→submitted→passed/revise
- Task availability derived from dependency state
- Evaluation consistency validation
- Project progress and completion calculation
- Replan proposal validation and application
- Process-local temporary job store with TTL
- Job runner for fake plan generation
- SSE progress events
- Deterministic fake planning/evaluation/replanning workflows
- Functional HTTP endpoints replacing 501 stubs
- Comprehensive offline tests

### Non-goals
- Real AI prompts, OpenAICompatibleProvider in workflows
- RAG, PostgreSQL, Redis, Qdrant
- Frontend, IndexedDB
- User accounts, durable storage
- Knowledge ingestion (remains 501)
- URL fetching, code execution

## Architecture decisions

1. Domain functions are pure — no FastAPI, no HTTP, no DB, no AI provider
2. Workflow interfaces separate from AI providers
3. Fake workflows use explicit scenarios, not random
4. Job store is process-local with configurable TTL
5. SSE emits typed events without chain-of-thought
6. Replan proposals require explicit application

## Expected files

### New
- apps/api/src/domain/__init__.py, state_machine.py, progress.py, evaluation.py, replan.py, errors.py
- apps/api/src/workflows/__init__.py, interfaces.py, fake_planning.py, fake_evaluation.py, fake_replanning.py, factory.py
- apps/api/src/jobs/__init__.py, models.py, store.py, memory.py, runner.py, events.py
- tests/domain/, tests/workflows/, tests/jobs/ (test directories)

### Modified
- apps/api/src/config.py (job settings)
- apps/api/src/routes/plans.py, jobs.py, evaluations.py, replans.py (functional)
- apps/api/src/main.py (wiring)
- .env.example
- docs/ (ARCHITECTURE.md, IMPLEMENTATION_PLAN.md, PRIVACY.md)
- README.md

## Acceptance criteria
- 7 state-machine invariants tested
- 10+ evaluation validation rules tested
- 8+ replan validation rules tested
- All workflows deterministic and offline
- Job store supports create/read/complete/fail/expire/clean
- SSE emits correct event stream
- All 5 functional endpoints return correct responses
- Knowledge ingestion remains 501
- All existing 207 tests continue passing
