"""Job status and event endpoints — functional SSE and result retrieval."""

import asyncio
import json

from fastapi import APIRouter, Request, Response, status
from fastapi.responses import StreamingResponse

from ..jobs.events import build_sse_event
from ..jobs.models import JobStatus
from ..schemas.common import ApiErrorCode, ApiErrorDetail, ApiErrorResponse
from ..schemas.plan import AnswerPlanRequest, AnswerPlanResponse, PlanResultResponse

router = APIRouter(prefix="/api/v1", tags=["jobs"])


@router.get(
    "/jobs/{job_id}/events",
    response_model=None,
    summary="Stream job progress events",
    description=(
        "Server-Sent Events stream for job progress.\n\n"
        "Allowed event names: `job_accepted`, `job_started`, `agent_started`, "
        "`agent_completed`, `validation_started`, `awaiting_input`, `job_resumed`, "
        "`job_completed`, `job_failed`.\n\n"
        "Chain-of-thought, hidden reasoning, raw prompts, and full model output "
        "are never exposed through this stream."
    ),
    responses={
        200: {
            "description": "SSE event stream of AgentProgressEvent payloads",
            "content": {"text/event-stream": {}},
        },
        404: {"description": "Job not found", "model": ApiErrorResponse},
        410: {"description": "Job expired", "model": ApiErrorResponse},
        501: {"description": "Not yet implemented", "model": ApiErrorResponse},
    },
    operation_id="stream_job_events",
)
async def stream_job_events(job_id: str, request: Request):
    """Stream job progress events via SSE."""
    store = request.app.state.job_store

    async def event_generator():
        emitted = 0
        while True:
            job = await store.get(job_id)
            if job is None:
                # Job unknown — emit error and stop
                error_data = json.dumps({"error": "JOB_NOT_FOUND", "message": "Unknown job"})
                yield f"event: error\ndata: {error_data}\n\n"
                return

            # Emit new events since last check
            while emitted < len(job.events):
                event = job.events[emitted]
                yield build_sse_event(event) + "\n"
                emitted += 1

            # Terminal states — close stream
            if job.status in (JobStatus.COMPLETED, JobStatus.FAILED):
                return

            await asyncio.sleep(0.1)  # Poll interval

    job = await store.get(job_id)
    if job is None:
        return ApiErrorResponse(
            error=ApiErrorDetail(
                code=ApiErrorCode.NOT_FOUND,
                message=f"Job '{job_id}' not found.",
                retryable=False,
            )
        ).model_dump()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.get(
    "/jobs/{job_id}/result",
    response_model=PlanResultResponse,
    summary="Get job result",
    description=(
        "Retrieve the result of a completed job. "
        "Returns the generated plan when the job has completed successfully. "
        "Returns a structured error when the job is still pending, running, or has failed."
    ),
    responses={
        404: {"description": "Job not found", "model": ApiErrorResponse},
        409: {"description": "Job not yet ready", "model": ApiErrorResponse},
        410: {"description": "Job expired", "model": ApiErrorResponse},
        501: {"description": "Not yet implemented", "model": ApiErrorResponse},
    },
    operation_id="get_job_result",
)
async def get_job_result(job_id: str, request: Request):
    """Get job result."""
    store = request.app.state.job_store
    job = await store.get(job_id)

    if job is None:
        return Response(
            content=ApiErrorResponse(
                error=ApiErrorDetail(
                    code=ApiErrorCode.NOT_FOUND,
                    message=f"Job '{job_id}' not found.",
                    retryable=False,
                )
            ).model_dump_json(),
            media_type="application/json",
            status_code=404,
        )

    if job.status in (JobStatus.PENDING, JobStatus.RUNNING, JobStatus.AWAITING_INPUT):
        return Response(
            content=ApiErrorResponse(
                error=ApiErrorDetail(
                    code=ApiErrorCode.JOB_NOT_READY,
                    message=f"Job '{job_id}' is {job.status.value}.",
                    retryable=True,
                )
            ).model_dump_json(),
            media_type="application/json",
            status_code=409,
        )

    if job.status == JobStatus.FAILED:
        return Response(
            content=ApiErrorResponse(
                error=ApiErrorDetail(
                    code=ApiErrorCode.JOB_FAILED,
                    message=job.error.get("message", "Job failed") if job.error else "Job failed",
                    retryable=False,
                )
            ).model_dump_json(),
            media_type="application/json",
            status_code=500,
        )

    return PlanResultResponse(
        job_id=job_id,
        status="completed",
        plan=job.result,
    )


@router.post(
    "/jobs/{job_id}/answer",
    response_model=AnswerPlanResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Answer a pending clarification question",
    description=(
        "Resume a plan job that paused waiting for user clarification. "
        "The body carries the user's answer to the pending question; the job "
        "continues in the background and its progress streams as usual.\n\n"
        "Use the `awaiting_input` SSE event (emitted when the job pauses) to "
        "learn the pending question and its options before answering."
    ),
    responses={
        202: {"description": "Answer accepted, job resuming", "model": AnswerPlanResponse},
        404: {"description": "Job not found", "model": ApiErrorResponse},
        409: {"description": "Job not awaiting input", "model": ApiErrorResponse},
        501: {"description": "Not yet implemented", "model": ApiErrorResponse},
    },
    operation_id="answer_plan_job",
)
async def answer_plan_job(job_id: str, body: AnswerPlanRequest, request: Request):
    """Resume a paused job with the user's answer."""
    store = request.app.state.job_store
    runner = request.app.state.job_runner

    job = await store.get(job_id)
    if job is None:
        return Response(
            content=ApiErrorResponse(
                error=ApiErrorDetail(
                    code=ApiErrorCode.NOT_FOUND,
                    message=f"Job '{job_id}' not found.",
                    retryable=False,
                )
            ).model_dump_json(),
            media_type="application/json",
            status_code=404,
        )

    if job.status != JobStatus.AWAITING_INPUT:
        return Response(
            content=ApiErrorResponse(
                error=ApiErrorDetail(
                    code=ApiErrorCode.JOB_NOT_READY,
                    message=f"Job '{job_id}' is {job.status.value}, not awaiting input.",
                    retryable=False,
                )
            ).model_dump_json(),
            media_type="application/json",
            status_code=409,
        )

    await runner.resume_plan_job(job_id, body.answer)
    return AnswerPlanResponse(job_id=job_id, status="resuming")
