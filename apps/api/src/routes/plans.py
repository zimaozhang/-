"""Plan generation endpoint — functional with fake workflow."""

from fastapi import APIRouter, Request, status

from ..schemas.common import ApiErrorResponse
from ..schemas.plan import CreatePlanAcceptedResponse, CreatePlanRequest

router = APIRouter(prefix="/api/v1", tags=["plans"])


@router.post(
    "/plans",
    response_model=CreatePlanAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Create a plan from a goal",
    description=(
        "Submit a goal description and optional constraints. "
        "The endpoint returns a job identifier for polling plan generation progress. "
        "When the job completes, the generated plan includes ordered stages, "
        "tasks with dependencies, acceptance criteria, evaluation rubrics, "
        "and knowledge citations."
    ),
    responses={
        400: {"description": "Invalid goal or constraints", "model": ApiErrorResponse},
        422: {"description": "Unsupported goal detected", "model": ApiErrorResponse},
        501: {"description": "Not yet implemented", "model": ApiErrorResponse},
    },
    operation_id="create_plan",
)
async def create_plan(request: Request, body: CreatePlanRequest):
    """Create a plan from a goal. Runs the fake planning workflow."""
    runner = request.app.state.job_runner
    job_id = await runner.start_plan_job(body)
    return CreatePlanAcceptedResponse(job_id=job_id, status="pending")
