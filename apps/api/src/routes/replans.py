"""Replanning endpoint — functional with fake workflow."""

from fastapi import APIRouter, Request

from ..schemas.common import ApiErrorResponse
from ..schemas.replan import ReplanRequest, ReplanResponse

router = APIRouter(prefix="/api/v1", tags=["replans"])


@router.post(
    "/replans",
    response_model=ReplanResponse,
    summary="Request a plan revision",
    description=(
        "Regenerate affected future tasks while preserving completed work. "
        "Returns a replan proposal showing retained, modified, added, and removed tasks. "
        "Completed/passed tasks are never modified. "
        "The user must review and accept the proposal before changes take effect."
    ),
    responses={
        400: {"description": "Invalid replan request", "model": ApiErrorResponse},
        409: {"description": "Plan state conflict", "model": ApiErrorResponse},
        422: {"description": "Validation failed in replan proposal", "model": ApiErrorResponse},
        501: {"description": "Not yet implemented", "model": ApiErrorResponse},
    },
    operation_id="request_replan",
)
async def request_replan(request: Request, body: ReplanRequest):
    """Request a plan revision using the fake replanning workflow."""
    workflows = request.app.state.workflows
    result = await workflows.replanning.propose_replan(body, None)
    return result
