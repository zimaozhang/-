"""Tests for knowledge ingestion models."""

import pytest
from pydantic import ValidationError

from src.schemas.knowledge import (
    IngestionAcceptedResponse,
    IngestionErrorItem,
    IngestionRequest,
    IngestionResult,
    KnowledgeSourceManifest,
)


class TestKnowledgeSourceManifest:
    def test_valid(self) -> None:
        source = KnowledgeSourceManifest(
            source_id="rust_book_ch1",
            title="The Rust Programming Language - Chapter 1",
            publisher="Rust Foundation",
            url="https://doc.rust-lang.org/book/ch01-00-getting-started.html",
            retrieval_date="2026-07-16",
            content_hash="abc123def456",
        )
        assert source.source_id == "rust_book_ch1"
        assert source.language == "en"

    def test_missing_required(self) -> None:
        with pytest.raises(ValidationError):
            KnowledgeSourceManifest(source_id="", title="", retrieval_date="", content_hash="")

    def test_extra_fields_rejected(self) -> None:
        with pytest.raises(ValidationError):
            KnowledgeSourceManifest(
                source_id="s1",
                title="T",
                retrieval_date="2026-07-16",
                content_hash="abc",
                unknown=True,
            )

    def test_optional_fields(self) -> None:
        source = KnowledgeSourceManifest(
            source_id="s1",
            title="T",
            retrieval_date="2026-07-16",
            content_hash="abc",
            publisher=None,
            url=None,
            publication_date=None,
            license_note="CC-BY-4.0",
        )
        assert source.publisher is None


class TestIngestionRequest:
    def test_valid(self) -> None:
        source = KnowledgeSourceManifest(
            source_id="s1", title="T", retrieval_date="2026-07-16", content_hash="abc"
        )
        req = IngestionRequest(sources=[source])
        assert len(req.sources) == 1

    def test_empty_sources_rejected(self) -> None:
        with pytest.raises(ValidationError):
            IngestionRequest(sources=[])

    def test_too_many_sources_rejected(self) -> None:
        source = KnowledgeSourceManifest(
            source_id="s1", title="T", retrieval_date="2026-07-16", content_hash="abc"
        )
        with pytest.raises(ValidationError):
            IngestionRequest(sources=[source] * 101)

    def test_extra_fields_rejected(self) -> None:
        with pytest.raises(ValidationError):
            IngestionRequest(
                sources=[
                    KnowledgeSourceManifest(
                        source_id="s1", title="T", retrieval_date="2026-07-16", content_hash="abc"
                    )
                ],
                extra=True,
            )


class TestIngestionAcceptedResponse:
    def test_response(self) -> None:
        resp = IngestionAcceptedResponse(job_id="ingest_1", sources_count=5)
        assert resp.job_id == "ingest_1"
        assert resp.sources_count == 5
        assert resp.status == "accepted"


class TestIngestionResult:
    def test_full_result(self) -> None:
        result = IngestionResult(
            job_id="ingest_1",
            status="completed",
            sources_ingested=3,
            sources_failed=1,
            errors=[IngestionErrorItem(source_id="s2", error="Fetch failed")],
        )
        assert result.sources_ingested == 3
        assert result.sources_failed == 1
        assert len(result.errors) == 1
