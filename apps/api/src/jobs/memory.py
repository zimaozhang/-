"""In-memory job store — process-local, bounded, TTL'd."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from .models import JobRecord
from .store import JobStore


class InMemoryJobStore(JobStore):
    """In-memory job store with configurable bounds and TTL."""

    def __init__(
        self,
        max_jobs: int = 1000,
        event_buffer_size: int = 200,
    ) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._max_jobs = max_jobs
        self._event_buffer_size = event_buffer_size
        self._lock = asyncio.Lock()

    async def create(self, job: JobRecord) -> None:
        async with self._lock:
            if len(self._jobs) >= self._max_jobs:
                # Clean expired first, then check again
                await self._clean_expired_locked()
                if len(self._jobs) >= self._max_jobs:
                    raise RuntimeError(
                        f"Job store at capacity ({self._max_jobs}). "
                        "Wait for existing jobs to complete or expire."
                    )
            # Enforce event buffer
            if len(job.events) > self._event_buffer_size:
                job.events = job.events[-self._event_buffer_size:]
            self._jobs[job.job_id] = job

    async def get(self, job_id: str) -> JobRecord | None:
        return self._jobs.get(job_id)

    async def update(self, job: JobRecord) -> None:
        async with self._lock:
            if job.job_id in self._jobs:
                self._jobs[job.job_id] = job

    async def clean_expired(self) -> int:
        async with self._lock:
            return await self._clean_expired_locked()

    async def _clean_expired_locked(self) -> int:
        now = datetime.now(UTC)
        expired_ids = [
            jid for jid, job in self._jobs.items()
            if job.is_expired(now)
        ]
        for jid in expired_ids:
            del self._jobs[jid]
        return len(expired_ids)

    async def count(self) -> int:
        return len(self._jobs)
