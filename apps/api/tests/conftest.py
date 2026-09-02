"""Shared test fixtures for the DoneAI API."""

import os

# Tests must never call paid/external AI APIs (AGENTS.md). The developer's local
# `.env` may set WORKFLOW_MODE=ai, so force fake mode *before* `src.main` builds
# the app and caches settings. Env vars take precedence over `.env` in pydantic-settings.
os.environ["WORKFLOW_MODE"] = "fake"
os.environ["AI_PROVIDER_MODE"] = "fake"

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


@pytest.fixture
async def client() -> AsyncClient:
    """Async HTTP client for testing the FastAPI app."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
