# M04: Real Planning Agent Workflow

## Status
COMPLETE

## Goal
Implement a bounded, provider-neutral 6-stage planning workflow:
1. Safety guard 2. Goal normalization 3. Plan generation 4. Plan critique 5. Plan finalization 6. Domain assembly

## Verified M3 state
- 219 tests passing
- All modules in place (domain, jobs, workflows, routes)
- Fake workflows operational
- Job runner + SSE functional
- No missing infrastructure

## Scope
- Internal planning models (AI-internal, not public)
- Curated planning context (versioned, bundled)
- Prompt templates for safety/normalizer/planner/critic/finalizer
- Deterministic assembler (internal → public ProjectPlan)
- Updated JobRunner for staging + event emission
- Updated factory for WORKFLOW_MODE=ai
- Configuration: PLANNING_MAX_STAGES/TASKS/CALLS/CONTEXT_VERSION

## Non-goals
- RAG, Qdrant, PostgreSQL, Redis
- AI evaluation, AI replanning
- Frontend integration
- URL fetching, code execution

## Architecture
```
Plan route → JobRunner → AIPlanningWorkflow
  → AIProvider (via structured output)
  → Safety/Normalizer/Planner/Critic/Finalizer (each a bounded call)
  → DeterministicAssembler → public ProjectPlan
```

## Call budget
- Safety: 0-1 calls (0 for deterministic blocks)
- Normalizer: 1 call
- Planner: 1 call
- Critic: 1 call
- Finalizer: 1 call
Max 5 calls per planning job. No loops.

## Expected files
- src/workflows/planning/__init__.py, models.py, context.py
- src/workflows/planning/prompts.py, safety.py, normalizer.py
- src/workflows/planning/planner.py, critic.py, finalizer.py
- src/workflows/planning/assembler.py, workflow.py, errors.py
- tests/workflows/planning/test_*.py
- Modified: config.py, jobs/runner.py, workflows/factory.py, .env.example
