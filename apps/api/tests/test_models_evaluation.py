"""Tests for evaluation models."""

import pytest
from pydantic import ValidationError

from src.schemas.evaluation import (
    ChecklistItem,
    ChecklistSubmission,
    CodeSubmission,
    EvaluationDimension,
    EvaluationLimitations,
    EvaluationRequest,
    EvaluationResponse,
    EvaluationResult,
    EvaluationVerdict,
    PublicURLSubmission,
    TextSubmission,
)


class TestTextSubmission:
    def test_valid(self) -> None:
        sub = TextSubmission(content="I completed the task.")
        assert sub.type == "text"
        assert sub.content == "I completed the task."

    def test_empty_content_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TextSubmission(content="")


class TestCodeSubmission:
    def test_valid(self) -> None:
        sub = CodeSubmission(content="fn main() {}", language="rust")
        assert sub.type == "code"
        assert sub.language == "rust"

    def test_language_optional(self) -> None:
        sub = CodeSubmission(content="fn main() {}")
        assert sub.language is None


class TestPublicURLSubmission:
    def test_valid_url(self) -> None:
        sub = PublicURLSubmission(url="https://example.com/my-project")
        assert sub.type == "url"
        assert str(sub.url) == "https://example.com/my-project"

    def test_invalid_url_rejected(self) -> None:
        with pytest.raises(ValidationError):
            PublicURLSubmission(url="not-a-url")


class TestChecklistSubmission:
    def test_valid(self) -> None:
        sub = ChecklistSubmission(
            items=[
                ChecklistItem(label="Install Rust", completed=True),
                ChecklistItem(label="Run hello world", completed=False),
            ]
        )
        assert len(sub.items) == 2
        assert sub.type == "checklist"

    def test_empty_items_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ChecklistSubmission(items=[])


class TestEvaluationRequest:
    def test_discriminated_union_text(self) -> None:
        req = EvaluationRequest(
            task_id="task_1",
            submission=TextSubmission(content="My answer"),
        )
        assert req.task_id == "task_1"
        assert isinstance(req.submission, TextSubmission)

    def test_discriminated_union_code(self) -> None:
        req = EvaluationRequest(
            task_id="task_1",
            submission=CodeSubmission(content="fn main() {}", language="rust"),
        )
        assert isinstance(req.submission, CodeSubmission)

    def test_invalid_discriminator_rejected(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationRequest(
                task_id="task_1",
                submission={"type": "unknown_type", "content": "x"},
            )

    def test_extra_fields_rejected(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationRequest(
                task_id="task_1",
                submission=TextSubmission(content="x"),
                extra=True,
            )


class TestEvaluationResult:
    def test_pass_result(self) -> None:
        result = EvaluationResult(
            verdict=EvaluationVerdict.PASS,
            overall_score=0.85,
            dimensions=[
                EvaluationDimension(
                    criterion="Correctness",
                    score=0.9,
                    weight=0.6,
                    feedback="Good",
                ),
                EvaluationDimension(
                    criterion="Completeness",
                    score=0.75,
                    weight=0.4,
                    feedback="Adequate",
                ),
            ],
            strengths=["Well-structured"],
            confidence=0.9,
            next_action="Proceed to task_2",
        )
        assert result.verdict == EvaluationVerdict.PASS
        assert len(result.dimensions) == 2

    def test_revise_requires_instructions(self) -> None:
        with pytest.raises(ValidationError) as exc:
            EvaluationResult(
                verdict=EvaluationVerdict.REVISE,
                overall_score=0.5,
                dimensions=[
                    EvaluationDimension(
                        criterion="C", score=0.5, weight=1.0, feedback="Needs work"
                    ),
                ],
                confidence=0.8,
                next_action="Revise and resubmit",
            )
        assert "revision_instructions" in str(exc.value).lower()

    def test_revise_with_instructions(self) -> None:
        result = EvaluationResult(
            verdict=EvaluationVerdict.REVISE,
            overall_score=0.5,
            dimensions=[
                EvaluationDimension(
                    criterion="C", score=0.5, weight=1.0, feedback="Needs work"
                ),
            ],
            revision_instructions="Add more detail to the answer.",
            confidence=0.8,
            next_action="Revise and resubmit",
        )
        assert result.revision_instructions == "Add more detail to the answer."

    def test_dimension_weights_must_sum_to_one(self) -> None:
        with pytest.raises(ValidationError) as exc:
            EvaluationResult(
                verdict=EvaluationVerdict.PASS,
                overall_score=0.8,
                dimensions=[
                    EvaluationDimension(
                        criterion="A", score=0.8, weight=0.5, feedback="OK"
                    ),
                    EvaluationDimension(
                        criterion="B", score=0.8, weight=0.3, feedback="OK"
                    ),
                ],
                confidence=0.9,
                next_action="Done",
            )
        assert "expected 1.0" in str(exc.value)

    def test_score_out_of_range(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationResult(
                verdict=EvaluationVerdict.PASS,
                overall_score=1.5,
                dimensions=[
                    EvaluationDimension(
                        criterion="C", score=0.5, weight=1.0, feedback="OK"
                    ),
                ],
                confidence=0.9,
                next_action="Done",
            )


class TestEvaluationResponse:
    def test_full_response(self) -> None:
        result = EvaluationResult(
            verdict=EvaluationVerdict.PASS,
            overall_score=0.9,
            dimensions=[
                EvaluationDimension(
                    criterion="C", score=0.9, weight=1.0, feedback="Great"
                ),
            ],
            confidence=0.9,
            next_action="Done",
        )
        resp = EvaluationResponse(
            evaluation_id="eval_1",
            task_id="task_1",
            result=result,
            limitations=EvaluationLimitations(limitations=["Automated evaluation"]),
        )
        assert resp.evaluation_id == "eval_1"
        assert resp.result.verdict == EvaluationVerdict.PASS
