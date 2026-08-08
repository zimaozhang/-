"""Provider-neutral AI provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from pydantic import BaseModel

from .models import AIRequest, AIResponse, ProviderCapabilities, StructuredAIRequest


class AIProvider(ABC):
    """Abstract interface for AI model providers.

    Domain and Agent code must depend on this interface, never on concrete
    implementations or provider-specific types.
    """

    @abstractmethod
    async def generate(self, request: AIRequest) -> AIResponse:
        """Send a generation request and return the raw response."""
        ...

    @abstractmethod
    async def generate_structured(
        self,
        request: StructuredAIRequest,
        output_model: type[BaseModel],
    ) -> BaseModel:
        """Send a generation request and return a validated Pydantic model."""
        ...

    @abstractmethod
    async def generate_stream(
        self,
        request: AIRequest,
    ) -> AsyncIterator[str]:
        """Stream response tokens as they arrive."""
        ...

    @property
    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        """Return this provider's advertised capabilities."""
        ...

    @abstractmethod
    async def close(self) -> None:
        """Release any held resources (e.g. HTTP client sessions)."""
        ...
