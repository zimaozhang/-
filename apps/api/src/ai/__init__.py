"""DoneAI AI provider abstraction.

Public API surface. Domain code imports from here — never from individual modules.
"""

from .concurrency import ConcurrencyGuard
from .errors import (
    AIAuthenticationError,
    AIAuthorizationError,
    AIConnectionError,
    AIInvalidRequestError,
    AIInvalidResponseError,
    AIProviderError,
    AIRateLimitError,
    AIRetryExhaustedError,
    AIStructuredOutputError,
    AITimeoutError,
    AIUnavailableError,
)
from .factory import ProviderConfigError, create_provider
from .fake import FakeAIProvider
from .logging import (
    log_provider_selected,
    log_request_completed,
    log_request_failed,
    log_request_started,
)
from .models import (
    AIRequest,
    AIResponse,
    Message,
    MessageRole,
    ProviderCapabilities,
    StructuredAIRequest,
    TokenUsage,
    ToolCall,
    ToolDefinition,
)
from .provider import AIProvider
from .retry import RetryPolicy
from .structured import generate_structured

__all__ = [
    # Provider interface
    "AIProvider",
    "FakeAIProvider",
    # Models
    "AIRequest",
    "AIResponse",
    "Message",
    "MessageRole",
    "ProviderCapabilities",
    "StructuredAIRequest",
    "TokenUsage",
    "ToolCall",
    "ToolDefinition",
    # Errors
    "AIAuthenticationError",
    "AIAuthorizationError",
    "AIConnectionError",
    "AIInvalidRequestError",
    "AIInvalidResponseError",
    "AIProviderError",
    "AIRateLimitError",
    "AIRetryExhaustedError",
    "AIStructuredOutputError",
    "AITimeoutError",
    "AIUnavailableError",
    # Factory
    "create_provider",
    "ProviderConfigError",
    # Infrastructure
    "ConcurrencyGuard",
    "RetryPolicy",
    "generate_structured",
    # Logging
    "log_provider_selected",
    "log_request_completed",
    "log_request_failed",
    "log_request_started",
]
