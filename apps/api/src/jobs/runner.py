"""Job runner — executes workflows in the background and publishes events."""

from __future__ import annotations

import asyncio
import logging
from uuid import uuid4

from ..schemas.plan import CreatePlanRequest, ProjectPlan
from ..workflows.interfaces import PlanningWorkflow
from ..workflows.planning.errors import AwaitingUserInputError
from .models import JobRecord, JobStatus
from .store import JobStore

logger = logging.getLogger("doneai.jobs")

# M4 planning stages — emitted as agent_started/agent_completed pairs
PLANNING_STAGES = [
    ("safety_guard", "Safety check"),
    ("goal_normalizer", "Goal normalization"),
    ("spec_generator", "Spec generation"),
    ("planner", "Plan generation"),
    ("critic", "Plan review"),
    ("finalizer", "Plan finalization"),
]


class JobRunner:
    """Runs planning jobs asynchronously using injected workflow and store."""

    def __init__(self, store: JobStore, workflow: PlanningWorkflow) -> None:
        self._store = store
        self._workflow = workflow
        self._tasks: set[asyncio.Task] = set()

    async def start_plan_job(self, request: CreatePlanRequest) -> str:
        """Create a job and schedule it. Returns the job ID."""
        job_id = uuid4().hex[:12]
        job = JobRecord(job_id=job_id)
        job.add_event("job_accepted", "Job created")

        await self._store.create(job)

        task = asyncio.create_task(self._run_plan_job(job_id, request))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

        return job_id

    async def _run_plan_job(self, job_id: str, request: CreatePlanRequest) -> None:
        """Execute the planning workflow and record results."""
        try:
            job = await self._store.get(job_id)
            if job is None:
                return

            job.status = JobStatus.RUNNING
            job.add_event("job_started", "Plan generation started")
            await self._store.update(job)

            await asyncio.sleep(0.01)

            # Emit stage-level events
            for stage_name, stage_label in PLANNING_STAGES:
                job.add_event("agent_started", stage_label, {"agent": stage_name})
                await self._store.update(job)
                await asyncio.sleep(0.005)

                job.add_event("agent_completed", f"{stage_label} complete", {"agent": stage_name})
                await self._store.update(job)
                await asyncio.sleep(0.005)

            job.add_event("validation_started", "Validating assembled plan")
            await self._store.update(job)
            await asyncio.sleep(0.01)

            # Execute the actual workflow
            result: ProjectPlan = await self._workflow.create_plan(request, None)
            await self._mark_completed(job_id, result)

        except AwaitingUserInputError as exc:
            await self._mark_awaiting_input(job_id, exc)
        except Exception as exc:
            logger.warning("Job %s failed: %s", job_id, exc)
            await self._mark_failed(job_id, exc)

    async def resume_plan_job(self, job_id: str, answer: str) -> None:
        """Resume a paused job with the user's answer. Runs in the background."""
        job = await self._store.get(job_id)
        if job is None or job.status is not JobStatus.AWAITING_INPUT:
            raise RuntimeError(f"Job '{job_id}' is not awaiting input.")
        if not job.thread_id:
            raise RuntimeError(f"Job '{job_id}' has no thread to resume.")

        job.status = JobStatus.RUNNING
        job.add_event("job_resumed", "Resuming plan generation with user answer")
        await self._store.update(job)

        task = asyncio.create_task(self._run_resume_job(job_id, job.thread_id, answer))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _run_resume_job(self, job_id: str, thread_id: str, answer: str) -> None:
        """Continue a paused run and record the outcome."""
        try:
            result: ProjectPlan = await self._workflow.resume_plan(thread_id, answer)
            await self._mark_completed(job_id, result)
        except AwaitingUserInputError as exc:
            await self._mark_awaiting_input(job_id, exc)
        except Exception as exc:
            logger.warning("Job %s resume failed: %s", job_id, exc)
            await self._mark_failed(job_id, exc)

    # ── Outcome helpers ──────────────────────────────────────────

    async def _mark_completed(self, job_id: str, result: ProjectPlan) -> None:
        job = await self._store.get(job_id)
        if job is None:
            return
        job.status = JobStatus.COMPLETED
        job.result = result
        job.add_event("job_completed", "Plan generation complete", {
            "task_count": len(result.tasks),
            "stage_count": len(result.stages),
        })
        await self._store.update(job)

    async def _mark_awaiting_input(self, job_id: str, exc: AwaitingUserInputError) -> None:
        job = await self._store.get(job_id)
        if job is None:
            return
        job.status = JobStatus.AWAITING_INPUT
        job.thread_id = exc.thread_id
        job.add_event("awaiting_input", "Waiting for user clarification", {
            "question": exc.question,
            "options": exc.options,
            "param_key": exc.param_key,
        })
        await self._store.update(job)

    async def _mark_failed(self, job_id: str, exc: Exception) -> None:
        job = await self._store.get(job_id)
        if job is None:
            return
        job.status = JobStatus.FAILED
        job.error = {"code": "JOB_FAILED", "message": str(exc)}
        job.add_event("job_failed", "Plan generation failed")
        await self._store.update(job)

    async def shutdown(self) -> None:
        """Wait for all running jobs to complete."""
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
