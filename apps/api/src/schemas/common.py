"""Common API models shared across all endpoints."""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field


class JobStatus(StrEnum):
    """Status of an asynchronous job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class HealthResponse(BaseModel):
    """Health-check response."""

    status: str = Field(default="ok", examples=["ok"])
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ApiErrorCode(StrEnum):
    """Machine-readable error codes."""

    # General
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"

    # Plan
    PLAN_NOT_READY = "PLAN_NOT_READY"
    PLAN_VALIDATION_FAILED = "PLAN_VALIDATION_FAILED"
    UNSUPPORTED_GOAL = "UNSUPPORTED_GOAL"
    PII_DETECTED = "PII_DETECTED"

    # Job
    JOB_NOT_FOUND = "JOB_NOT_FOUND"
    JOB_NOT_READY = "JOB_NOT_READY"
    JOB_FAILED = "JOB_FAILED"

    # Evaluation
    EVALUATION_FAILED = "EVALUATION_FAILED"
    EVALUATION_TIMEOUT = "EVALUATION_TIMEOUT"

    # Replan
    REPLAN_FAILED = "REPLAN_FAILED"
    REPLAN_VALIDATION_FAILED = "REPLAN_VALIDATION_FAILED"

    # Knowledge
    INGESTION_FAILED = "INGESTION_FAILED"
    INGESTION_PARTIAL = "INGESTION_PARTIAL"

    # Auth
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"

    # Not implemented
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"


class ValidationIssue(BaseModel):
    """A single validation problem."""

    field: str = Field(description="JSON path or field name that failed validation", examples=["stages[0].title"])
    code: str = Field(description="Machine-readable issue code", examples=["missing_field"])
    message: str = Field(description="Human-readable description", examples=["Stage title is required."])


class ApiErrorDetail(BaseModel):
    """Structured error detail."""

    code: ApiErrorCode = Field(description="Machine-readable error code")
    message: str = Field(description="Human-readable error message")
    retryable: bool = Field(default=False, description="Whether the request can be retried")
    details: list[ValidationIssue] = Field(
        default_factory=list,
        description="Per-field validation issues when applicable",
    )


class ApiErrorResponse(BaseModel):
    """Standard error response envelope."""

    error: ApiErrorDetail
    request_id: str = Field(
        default_factory=lambda: uuid4().hex[:12],
        description="Unique request identifier for debugging",
        examples=["a1b2c3d4e5f6"],
    )


class JobIdentifier(BaseModel):
    """Reference to an asynchronous job."""

    job_id: str = Field(description="Unique job identifier", examples=["job_abc123"])
    status: JobStatus = Field(description="Current job status")
    created_at: datetime = Field(description="When the job was created")


class SourceCitation(BaseModel):
    """Citation for a knowledge source used in a plan or evaluation."""

    source_id: str = Field(description="Stable source identifier")
    title: str = Field(description="Source title")
    publisher: str | None = Field(default=None, description="Publisher or author name")
    url: str | None = Field(default=None, description="Public URL of the source")
    publication_date: str | None = Field(default=None, description="Publication date when known")
    retrieval_date: str = Field(description="Date the source was retrieved")
    license_note: str | None = Field(default=None, description="License or usage note")
    content_hash: str | None = Field(default=None, description="Hash of the source content at retrieval time")
    excerpt: str | None = Field(default=None, description="Relevant excerpt from the source")


class AgentProgressEvent(BaseModel):
    """A single progress event emitted during agent work.

    This is the documented SSE event payload model. Each SSE event carries
    a JSON-encoded instance of this model.
    """

    event: str = Field(
        description="Event name",
        examples=["job_started", "agent_started", "agent_completed", "job_completed", "job_failed", "heartbeat"],
    )
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    message: str | None = Field(default=None, description="Human-readable progress message")
    data: dict | None = Field(
        default=None,
        description="Optional event-specific payload (never contains prompts, model output, or secrets)",
    )
