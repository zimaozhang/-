"""Provider-neutral AI exceptions.

Every exception carries safe metadata only. Never include:
- API keys
- Authorization headers
- Full prompts
- Full responses
- User goals or submissions
- Stack traces (in user-facing data)
"""

from __future__ import annotations


class AIProviderError(Exception):
    """Base exception for all AI provider errors."""

    def __init__(
        self,
        code: str,
        message: str = "",
        *,
        retryable: bool = False,
        status_code: int | None = None,
        provider_request_id: str | None = None,
    ) -> None:
        super().__init__(message or code)
        self.code = code
        self.message = message or code
        self.retryable = retryable
        self.status_code = status_code
        self.provider_request_id = provider_request_id

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(code={self.code!r}, retryable={self.retryable!r}, "
            f"status_code={self.status_code!r})"
        )


class AIAuthenticationError(AIProviderError):
    """HTTP 401 — invalid or missing API key."""

    def __init__(self, message: str = "Authentication failed", **kwargs) -> None:
        super().__init__(code="AI_AUTHENTICATION_ERROR", message=message, retryable=False, status_code=401, **kwargs)


class AIAuthorizationError(AIProviderError):
    """HTTP 403 — valid key but insufficient permissions."""

    def __init__(self, message: str = "Authorization failed", **kwargs) -> None:
        super().__init__(code="AI_AUTHORIZATION_ERROR", message=message, retryable=False, status_code=403, **kwargs)


class AIRateLimitError(AIProviderError):
    """HTTP 429 — rate limited. Retryable."""

    def __init__(self, message: str = "Rate limited", **kwargs) -> None:
        super().__init__(code="AI_RATE_LIMIT_ERROR", message=message, retryable=True, status_code=429, **kwargs)


class AITimeoutError(AIProviderError):
    """Request timed out. Retryable."""

    def __init__(self, message: str = "Request timed out", **kwargs) -> None:
        super().__init__(code="AI_TIMEOUT_ERROR", message=message, retryable=True, **kwargs)


class AIConnectionError(AIProviderError):
    """Connection failed. Retryable."""

    def __init__(self, message: str = "Connection failed", **kwargs) -> None:
        super().__init__(code="AI_CONNECTION_ERROR", message=message, retryable=True, **kwargs)


class AIUnavailableError(AIProviderError):
    """HTTP 502/503/504 — provider temporarily unavailable. Retryable."""

    def __init__(self, message: str = "Provider unavailable", status_code: int = 503, **kwargs) -> None:
        super().__init__(
            code="AI_UNAVAILABLE_ERROR", message=message, retryable=True, status_code=status_code, **kwargs
        )


class AIInvalidRequestError(AIProviderError):
    """HTTP 400 — malformed request. Not retryable."""

    def __init__(self, message: str = "Invalid request", **kwargs) -> None:
        super().__init__(code="AI_INVALID_REQUEST_ERROR", message=message, retryable=False, status_code=400, **kwargs)


class AIInvalidResponseError(AIProviderError):
    """Provider returned a response that could not be parsed."""

    def __init__(self, message: str = "Invalid response", **kwargs) -> None:
        super().__init__(code="AI_INVALID_RESPONSE_ERROR", message=message, retryable=False, **kwargs)


class AIStructuredOutputError(AIProviderError):
    """Structured output validation failed and repair was exhausted or disabled."""

    def __init__(self, message: str = "Structured output failed", **kwargs) -> None:
        super().__init__(code="AI_STRUCTURED_OUTPUT_ERROR", message=message, retryable=False, **kwargs)


class AIRetryExhaustedError(AIProviderError):
    """All retry attempts were exhausted."""

    def __init__(self, message: str = "Retries exhausted", attempts: int = 0, **kwargs) -> None:
        super().__init__(code="AI_RETRY_EXHAUSTED_ERROR", message=message, retryable=False, **kwargs)
        self.attempts = attempts
