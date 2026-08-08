from datetime import UTC, datetime

from fastapi import APIRouter

from ..schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=200,
    summary="Health check",
    description="Return service health status. Returns HTTP 200 when the service is running.",
    operation_id="health_check",
)
async def health_check() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(status="ok", timestamp=datetime.now(UTC))
