"""End-to-end job runner tests for the human-in-the-loop pause/resume protocol.

Uses the real ``AIPlanningWorkflow`` (offline via ``FakeAIProvider``) with
clarification enabled, wired through ``JobRunner`` + ``InMemoryJobStore``. Asserts
that a paused run surfaces an ``awaiting_input`` event and resumes to a finished
plan after the user answers each pending question.
"""

import asyncio
import json

import pytest

from src.ai.fake import FakeAIProvider
from src.jobs.memory import InMemoryJobStore
from src.jobs.models import JobRecord, JobStatus
from src.jobs.runner import JobRunner
from src.schemas.plan import CreatePlanRequest, GoalCategory, GoalIntakeRequest
from src.workflows.planning.workflow import AIPlanningWorkflow

_DRAFT = {
    "definition_of_done": "done",
    "stages": [{"ref": "s1", "title": "S", "description": ""}],
    "tasks": [
        {"ref": "t1", "stage_ref": "s1", "title": "T1", "objective": "Do",
         "instructions": [], "estimated_minutes": 30, "dependency_refs": [],
         "acceptance_criteria": ["A"], "submission_type": "text",
         "rubric": {"dimensions": [{"criterion": "C", "weight": 1.0, "description": "D"}],
                    "pass_score": 0.7}, "required": True},
    ],
    "risks": [],
}

_NORMALIZED = json.dumps({
    "title": "Learn Python", "normalized_goal": "Learn Python",
    "category": "programming", "definition_of_done_candidates": ["done"],
})
_PLANNER = json.dumps({"draft": _DRAFT})
_CRITIC = json.dumps({"findings": []})
_FINALIZER = json.dumps({"draft": _DRAFT})

_ANSWERS = {
    "language": "Python",
    "level": "beginner",
    "hours_per_week": "10",
    "goal_outcome": "do_project",
}


def _request() -> CreatePlanRequest:
    return CreatePlanRequest(
        goal=GoalIntakeRequest(goal="Learn Python", category=GoalCategory.PROGRAMMING)
    )


def _provider() -> FakeAIProvider:
    provider = FakeAIProvider()
    provider.add_custom_contents(_NORMALIZED, _PLANNER, _CRITIC, _FINALIZER)
    return provider


async def _wait_for(store: InMemoryJobStore, job_id: str, statuses: set[JobStatus]) -> JobRecord:
    """Poll the store until the job reaches one of ``statuses`` (or 2s timeout)."""
    for _ in range(200):
        job = await store.get(job_id)
        if job is not None and job.status in statuses:
            return job
        await asyncio.sleep(0.01)
    raise AssertionError(f"Job {job_id} never reached {statuses}")


def _last_event(job: JobRecord, event_type: str):
    for event in reversed(job.events):
        if event.event_type == event_type:
            return event
    return None


class TestJobRunnerClarify:
    async def test_paused_job_awaits_input_then_resumes(self) -> None:
        store = InMemoryJobStore()
        runner = JobRunner(store=store, workflow=AIPlanningWorkflow(
            provider=_provider(), enable_clarification=True,
        ))

        job_id = await runner.start_plan_job(_request())

        # First pause: the programming skill's first param ("language").
        job = await _wait_for(store, job_id, {JobStatus.AWAITING_INPUT, JobStatus.COMPLETED})
        assert job.status == JobStatus.AWAITING_INPUT
        assert job.thread_id
        pause_event = _last_event(job, "awaiting_input")
        assert pause_event is not None
        assert pause_event.data["param_key"] == "language"
        assert pause_event.data["question"]

        # Drain every pending question until the job completes.
        seen: list[str] = []
        while job.status == JobStatus.AWAITING_INPUT:
            param_key = _last_event(job, "awaiting_input").data["param_key"]
            seen.append(param_key)
            await runner.resume_plan_job(job_id, _ANSWERS[param_key])
            job = await _wait_for(store, job_id, {JobStatus.AWAITING_INPUT, JobStatus.COMPLETED})

        assert seen == ["language", "level", "hours_per_week", "goal_outcome"]
        assert job.status == JobStatus.COMPLETED
        assert job.result is not None
        assert len(job.result.tasks) == 1

        await runner.shutdown()

    async def test_resume_plan_job_rejects_non_awaiting_job(self) -> None:
        # Clarification off → the job completes; resuming it must be rejected.
        store = InMemoryJobStore()
        runner = JobRunner(store=store, workflow=AIPlanningWorkflow(provider=_provider()))

        job_id = await runner.start_plan_job(_request())
        job = await _wait_for(store, job_id, {JobStatus.COMPLETED, JobStatus.FAILED})
        assert job.status == JobStatus.COMPLETED

        with pytest.raises(RuntimeError, match="not awaiting input"):
            await runner.resume_plan_job(job_id, "beginner")

        await runner.shutdown()
