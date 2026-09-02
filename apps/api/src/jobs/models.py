"""Job data models — internal, never exposed through OpenAPI."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    AWAITING_INPUT = "awaiting_input"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class JobEvent:
    sequence: int
    event_type: str
    timestamp: str
    message: str
    data: dict[str, Any] | None = None


@dataclass
class JobRecord:
    job_id: str
    status: JobStatus = JobStatus.PENDING
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    completed_at: str | None = None
    events: list[JobEvent] = field(default_factory=list)
    result: Any = None
    error: dict[str, Any] | None = None
    ttl_seconds: int = 3600
    # LangGraph thread id, set when a clarify node pauses the run; used to resume.
    thread_id: str | None = None

    def add_event(self, event_type: str, message: str = "", data: dict[str, Any] | None = None) -> JobEvent:
        event = JobEvent(
            sequence=len(self.events) + 1,
            event_type=event_type,
            timestamp=datetime.now(UTC).isoformat(),
            message=message,
            data=data,
        )
        self.events.append(event)
        return event

    def is_expired(self, now: datetime | None = None) -> bool:
        if self.status in (JobStatus.COMPLETED, JobStatus.FAILED):
            ts = datetime.now(UTC) if now is None else now
            created = datetime.fromisoformat(self.created_at)
            return (ts - created).total_seconds() > self.ttl_seconds
        return False
