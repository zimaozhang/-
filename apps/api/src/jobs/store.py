"""Job store abstract interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from .models import JobRecord


class JobStore(ABC):
    """Abstract interface for temporary job storage."""

    @abstractmethod
    async def create(self, job: JobRecord) -> None:
        """Store a new job record."""
        ...

    @abstractmethod
    async def get(self, job_id: str) -> JobRecord | None:
        """Retrieve a job by ID. Returns None if unknown."""
        ...

    @abstractmethod
    async def update(self, job: JobRecord) -> None:
        """Update an existing job record."""
        ...

    @abstractmethod
    async def clean_expired(self) -> int:
        """Remove expired jobs. Returns count removed."""
        ...

    @abstractmethod
    async def count(self) -> int:
        """Return the number of currently stored jobs."""
        ...
