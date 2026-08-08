"""Provider factory — selects FakeAIProvider or OpenAICompatibleProvider."""

from __future__ import annotations

from ..config import Settings
from .compatible import OpenAICompatibleProvider
from .fake import FakeAIProvider
from .logging import log_provider_selected
from .provider import AIProvider


class ProviderConfigError(ValueError):
    """Raised when AI provider configuration is invalid."""


def create_provider(settings: Settings) -> AIProvider:
    """Create an AI provider from validated settings.

    Raises ProviderConfigError if configuration is invalid.
    """
    mode = settings.ai_provider_mode.lower()

    if mode == "fake":
        if not settings.ai_model:
            raise ProviderConfigError("AI_MODEL must be set even in fake mode")
        log_provider_selected("fake", settings.ai_model)
        return FakeAIProvider(default_model=settings.ai_model)

    if mode == "compatible":
        _validate_compatible_config(settings)
        log_provider_selected("compatible", settings.ai_model)
        return OpenAICompatibleProvider(
            base_url=settings.ai_base_url,
            api_key=settings.ai_api_key,
            model=settings.ai_model,
            timeout_seconds=settings.ai_timeout_seconds,
            connect_timeout_seconds=settings.ai_connect_timeout_seconds,
            supports_json_schema=settings.ai_supports_json_schema,
            supports_json_object=settings.ai_supports_json_object,
        )

    raise ProviderConfigError(
        f"Unknown AI_PROVIDER_MODE: {mode!r}. Expected 'fake' or 'compatible'."
    )


def _validate_compatible_config(settings: Settings) -> None:
    """Validate that compatible-mode configuration is present and plausible."""
    errors: list[str] = []

    if not settings.ai_base_url:
        errors.append("AI_BASE_URL is required in compatible mode")
    elif not settings.ai_base_url.startswith(("http://", "https://")):
        errors.append("AI_BASE_URL must start with http:// or https://")

    if not settings.ai_api_key:
        errors.append("AI_API_KEY is required in compatible mode")
    elif settings.ai_api_key == "sk-placeholder":
        errors.append("AI_API_KEY is still set to the placeholder value")

    if not settings.ai_model:
        errors.append("AI_MODEL is required in compatible mode")

    if settings.ai_timeout_seconds < 1 or settings.ai_timeout_seconds > 600:
        errors.append("AI_TIMEOUT_SECONDS must be between 1 and 600")

    if settings.ai_connect_timeout_seconds < 1 or settings.ai_connect_timeout_seconds > 60:
        errors.append("AI_CONNECT_TIMEOUT_SECONDS must be between 1 and 60")

    if settings.ai_max_retries < 0 or settings.ai_max_retries > 5:
        errors.append("AI_MAX_RETRIES must be between 0 and 5")

    if settings.ai_retry_base_delay_seconds < 0.1 or settings.ai_retry_base_delay_seconds > 30:
        errors.append("AI_RETRY_BASE_DELAY_SECONDS must be between 0.1 and 30.0")

    if settings.ai_max_concurrent_requests < 1 or settings.ai_max_concurrent_requests > 50:
        errors.append("AI_MAX_CONCURRENT_REQUESTS must be between 1 and 50")

    if errors:
        raise ProviderConfigError("AI provider configuration errors: " + "; ".join(errors))
