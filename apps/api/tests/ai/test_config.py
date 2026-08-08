"""Tests for AI provider configuration validation."""

import pytest

from src.ai.factory import ProviderConfigError, create_provider
from src.config import Settings


def _settings(**overrides) -> Settings:
    """Build a Settings object with test-safe defaults."""
    defaults = {
        "ai_provider_mode": "compatible",
        "ai_base_url": "https://api.example.com/v1",
        "ai_api_key": "test-key-12345",
        "ai_model": "test-model",
        "ai_timeout_seconds": 120,
        "ai_connect_timeout_seconds": 10,
        "ai_max_retries": 2,
        "ai_retry_base_delay_seconds": 1.0,
        "ai_max_concurrent_requests": 5,
        "ai_supports_json_schema": True,
        "ai_supports_json_object": True,
        "admin_token": "dev-test-token",
    }
    defaults.update(overrides)
    # Bypass env/file loading for pure unit tests
    return Settings.model_validate(defaults)


class TestValidFakeConfig:
    def test_fake_mode_creates_fake_provider(self) -> None:
        s = _settings(ai_provider_mode="fake", ai_model="test-model", ai_api_key="")
        provider = create_provider(s)
        from src.ai.fake import FakeAIProvider

        assert isinstance(provider, FakeAIProvider)

    def test_fake_mode_does_not_require_api_key(self) -> None:
        s = _settings(ai_provider_mode="fake", ai_api_key="")
        provider = create_provider(s)
        assert provider is not None

    def test_fake_mode_requires_model(self) -> None:
        s = _settings(ai_provider_mode="fake", ai_model="")
        with pytest.raises(ProviderConfigError, match="AI_MODEL"):
            create_provider(s)


class TestValidCompatibleConfig:
    def test_valid_compatible_config(self) -> None:
        provider = create_provider(_settings())
        assert provider is not None

    def test_missing_api_key(self) -> None:
        s = _settings(ai_api_key="")
        with pytest.raises(ProviderConfigError, match="AI_API_KEY"):
            create_provider(s)

    def test_placeholder_api_key(self) -> None:
        s = _settings(ai_api_key="sk-placeholder")
        with pytest.raises(ProviderConfigError, match="placeholder"):
            create_provider(s)

    def test_invalid_base_url(self) -> None:
        s = _settings(ai_base_url="not-a-url")
        with pytest.raises(ProviderConfigError, match="http"):
            create_provider(s)

    def test_empty_base_url(self) -> None:
        s = _settings(ai_base_url="")
        with pytest.raises(ProviderConfigError, match="AI_BASE_URL"):
            create_provider(s)

    def test_invalid_timeout(self) -> None:
        s = _settings(ai_timeout_seconds=0)
        with pytest.raises(ProviderConfigError, match="AI_TIMEOUT_SECONDS"):
            create_provider(s)
        s2 = _settings(ai_timeout_seconds=601)
        with pytest.raises(ProviderConfigError, match="AI_TIMEOUT_SECONDS"):
            create_provider(s2)

    def test_invalid_connect_timeout(self) -> None:
        s = _settings(ai_connect_timeout_seconds=0)
        with pytest.raises(ProviderConfigError, match="AI_CONNECT_TIMEOUT"):
            create_provider(s)

    def test_invalid_max_retries(self) -> None:
        s = _settings(ai_max_retries=6)
        with pytest.raises(ProviderConfigError, match="AI_MAX_RETRIES"):
            create_provider(s)

    def test_invalid_retry_delay(self) -> None:
        s = _settings(ai_retry_base_delay_seconds=0.05)
        with pytest.raises(ProviderConfigError, match="AI_RETRY_BASE_DELAY"):
            create_provider(s)

    def test_invalid_concurrency(self) -> None:
        s = _settings(ai_max_concurrent_requests=0)
        with pytest.raises(ProviderConfigError, match="AI_MAX_CONCURRENT"):
            create_provider(s)
        s2 = _settings(ai_max_concurrent_requests=51)
        with pytest.raises(ProviderConfigError, match="AI_MAX_CONCURRENT"):
            create_provider(s2)


class TestUnknownMode:
    def test_unknown_mode_raises(self) -> None:
        s = _settings(ai_provider_mode="unknown")
        with pytest.raises(ProviderConfigError, match="AI_PROVIDER_MODE"):
            create_provider(s)


class TestSecretNotInRepr:
    def test_secret_not_in_error_message(self) -> None:
        # Verify that API key does NOT appear in repr
        provider = create_provider(_settings(ai_api_key="sk-secret-abc"))
        r = repr(provider)
        assert "sk-secret" not in r
