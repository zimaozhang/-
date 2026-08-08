"""Evaluation endpoint — functional with fake workflow."""

from fastapi import APIRouter, Request

from ..schemas.common import ApiErrorResponse
from ..schemas.evaluation import EvaluationRequest, EvaluationResponse

router = APIRouter(prefix="/api/v1", tags=["evaluations"])


@router.post(
    "/evaluations",
    response_model=EvaluationResponse,
    summary="Evaluate a task submission",
    description=(
        "Submit work for rubric-based AI evaluation. "
        "The evaluation includes per-dimension scores, strengths, issues, "
        "and a final verdict (pass, revise, or skip). "
        "Supports text, markdown, code, URL, and checklist submissions "
        "via a discriminated union on the `type` field."
    ),
    responses={
        400: {"description": "Invalid submission", "model": ApiErrorResponse},
        422: {"description": "Validation error in submission", "model": ApiErrorResponse},
        501: {"description": "Not yet implemented", "model": ApiErrorResponse},
    },
    operation_id="evaluate_submission",
)
async def evaluate_submission(request: Request, body: EvaluationRequest):
    """Evaluate a task submission using the fake evaluation workflow."""
    workflows = request.app.state.workflows
    result = await workflows.evaluation.evaluate(body, None)
    return result
