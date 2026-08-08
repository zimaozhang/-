"""Shared route dependencies."""

from fastapi import Header, HTTPException, status

from ..config import get_settings
from ..schemas.common import ApiErrorCode, ApiErrorDetail, ApiErrorResponse


def verify_admin_token(x_admin_token: str = Header(..., alias="X-Admin-Token")) -> str:
    """Verify the admin token for protected endpoints.

    Returns the token on success. Raises 401 on failure.
    Never includes the token value in error responses or logs.
    """
    settings = get_settings()
    if not settings.admin_token:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Admin token not configured",
        )
    if x_admin_token != settings.admin_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ApiErrorResponse(
                error=ApiErrorDetail(
                    code=ApiErrorCode.UNAUTHORIZED,
                    message="Invalid or missing admin token.",
                    retryable=False,
                )
            ).model_dump(),
        )
    return x_admin_token
