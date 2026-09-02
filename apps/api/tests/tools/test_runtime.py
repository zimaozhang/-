"""Tests for runtime ToolResult and Evidence models."""

import pytest
from pydantic import ValidationError

from src.tools.runtime import Evidence, ToolResult


class TestEvidence:
    def test_minimal_evidence(self) -> None:
        e = Evidence(text="chunk text")
        assert e.text == "chunk text"
        assert e.source_id is None

    def test_full_evidence(self) -> None:
        e = Evidence(
            source_id="src1",
            chunk_id="c1",
            title="T",
            url="https://x",
            text="body",
            license="MIT",
        )
        assert e.source_id == "src1"
        assert e.url == "https://x"
        assert e.license == "MIT"


class TestToolResult:
    def test_ok_result(self) -> None:
        r = ToolResult(name="search_knowledge", status="ok", evidence=[Evidence(text="t")])
        assert r.status == "ok"
        assert len(r.evidence) == 1

    def test_unavailable_result(self) -> None:
        r = ToolResult(name="search_knowledge", status="unavailable", error="retriever_unavailable")
        assert r.error == "retriever_unavailable"

    def test_forbids_extra_fields(self) -> None:
        with pytest.raises(ValidationError):
            ToolResult(name="x", status="ok", bogus=1)
