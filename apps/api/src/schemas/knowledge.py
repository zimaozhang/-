"""Knowledge ingestion models — admin-protected public knowledge management."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field, HttpUrl


class KnowledgeSourceManifest(BaseModel):
    """Metadata for a single curated public knowledge source."""

    source_id: str = Field(
        min_length=1,
        description="Stable unique identifier for this source",
        examples=["rust_book_ch1"],
    )
    title: str = Field(min_length=1, description="Source title", examples=["The Rust Programming Language"])
    publisher: str | None = Field(default=None, description="Publisher or author")
    url: HttpUrl | None = Field(default=None, description="Public URL of the source")
    publication_date: str | None = Field(
        default=None, description="Publication date when known (ISO 8601 date or year)"
    )
    retrieval_date: str = Field(
        description="Date the source was retrieved (ISO 8601 date)", examples=["2026-07-16"]
    )
    category: str = Field(default="general", description="Content category for filtering")
    language: str = Field(default="en", description="ISO 639-1 language code", examples=["en", "zh"])
    license_note: str | None = Field(default=None, description="License or usage note")
    content_hash: str = Field(
        min_length=1,
        description="Hash of the source content (SHA-256 hex)",
        examples=["abc123def456..."],
    )

    model_config = {"extra": "forbid"}


class IngestionRequest(BaseModel):
    """Request to ingest public knowledge sources."""

    sources: list[KnowledgeSourceManifest] = Field(
        min_length=1, max_length=100, description="Sources to ingest"
    )

    model_config = {"extra": "forbid"}


class IngestionAcceptedResponse(BaseModel):
    """Response when an ingestion job is accepted."""

    job_id: str = Field(description="Ingestion job identifier", examples=["ingest_abc123"])
    sources_count: int = Field(description="Number of sources submitted for ingestion")
    status: str = Field(default="accepted")


class IngestionErrorItem(BaseModel):
    """Error for a single source during ingestion."""

    source_id: str = Field(description="Source that failed")
    error: str = Field(description="Error description")


class IngestionResult(BaseModel):
    """Result of a knowledge ingestion job."""

    job_id: str = Field(description="Ingestion job identifier")
    status: str = Field(description="Job status")
    sources_ingested: int = Field(description="Number of sources successfully ingested")
    sources_failed: int = Field(default=0, description="Number of sources that failed")
    errors: list[IngestionErrorItem] = Field(
        default_factory=list, description="Per-source errors when partial failure"
    )
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
