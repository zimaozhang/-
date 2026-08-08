"""Knowledge ingestion endpoint — admin-protected contract stub."""

from fastapi import APIRouter, Depends, Response, status

from ..schemas.common import ApiErrorCode, ApiErrorDetail, ApiErrorResponse
from ..schemas.knowledge import IngestionAcceptedResponse, IngestionRequest
from .dependencies import verify_admin_token

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.post(
    "/knowledge/ingest",
    response_model=IngestionAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest curated public knowledge sources",
    description=(
        "Admin-protected endpoint for ingesting curated public knowledge sources. "
        "Sources are chunked, embedded, and stored in the vector database "
        "for retrieval during plan generation. "
        "Requires a valid admin token in the `X-Admin-Token` header."
    ),
    responses={
        400: {"description": "Invalid manifest", "model": ApiErrorResponse},
        401: {"description": "Missing or invalid admin token", "model": ApiErrorResponse},
        501: {"description": "Not yet implemented", "model": ApiErrorResponse},
    },
    operation_id="ingest_knowledge",
)
async def ingest_knowledge(
    _body: IngestionRequest,
    _token: str = Depends(verify_admin_token),
):
    """Ingest curated public knowledge sources. Not yet implemented."""
    return Response(
        content=ApiErrorResponse(
            error=ApiErrorDetail(
                code=ApiErrorCode.NOT_IMPLEMENTED,
                message="Knowledge ingestion is not yet implemented. "
                "This endpoint accepts the contract but does not perform real ingestion.",
                retryable=False,
            )
        ).model_dump_json(),
        media_type="application/json",
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
    )
