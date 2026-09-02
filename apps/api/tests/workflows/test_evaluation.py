"""Tests for the real AI evaluation workflow."""

import json

import pytest

from src.ai.fake import FakeAIProvider
from src.domain.errors import InvalidEvaluationResultError
from src.schemas.evaluation import EvaluationRequest, TextSubmission
from src.schemas.plan import EvaluationRubric, RubricDimension
from src.workflows.ai_evaluation import AIEvaluationWorkflow


@pytest.fixture
def provider() -> FakeAIProvider:
    return FakeAIProvider()


def _rubric() -> EvaluationRubric:
    return EvaluationRubric(
        dimensions=[
            RubricDimension(criterion="Correctness", weight=0.6, description="Does it work"),
            RubricDimension(criterion="Completeness", weight=0.4, description="All criteria met"),
        ],
        pass_score=0.7,
    )


def _request(**overrides) -> EvaluationRequest:
    kwargs = {
        "task_id": "task_1",
        "submission": TextSubmission(content="fn main() {}"),
        "task_description": "Implement a hello-world program",
        "acceptance_criteria": ["program compiles", "prints hello"],
        "rubric": _rubric(),
    }
    kwargs.update(overrides)
    return EvaluationRequest(**kwargs)


_PASS_RESULT = json.dumps({
    "verdict": "pass",
    "overall_score": 0.85,
    "dimensions": [
        {"criterion": "Correctness", "score": 0.9, "weight": 0.6, "feedback": "Compiles and runs"},
        {"criterion": "Completeness", "score": 0.8, "weight": 0.4, "feedback": "All criteria met"},
    ],
    "strengths": ["Clear implementation"],
    "issues": [],
    "next_action": "Proceed to the next task",
    "confidence": 0.9,
})

_REVISE_RESULT = json.dumps({
    "verdict": "revise",
    "overall_score": 0.4,
    "dimensions": [
        {"criterion": "Correctness", "score": 0.4, "weight": 0.6, "feedback": "Does not compile"},
        {"criterion": "Completeness", "score": 0.4, "weight": 0.4, "feedback": "Missing output"},
    ],
    "strengths": [],
    "issues": [{"severity": "major", "description": "program does not compile"}],
    "revision_instructions": "Fix the compile error and resubmit.",
    "next_action": "Revise and resubmit",
    "confidence": 0.85,
})

# Dimensions do NOT match the rubric criteria → must be rejected.
_INVALID_RESULT = json.dumps({
    "verdict": "pass",
    "overall_score": 0.9,
    "dimensions": [
        {"criterion": "Whatever", "score": 0.9, "weight": 1.0, "feedback": "n/a"},
    ],
    "strengths": [],
    "issues": [],
    "next_action": "Proceed",
    "confidence": 0.9,
})


class TestEvaluationRequestExtension:
    def test_extended_fields_parse(self) -> None:
        req = _request(spec_context="Build a CLI that prints hello")
        assert req.task_description == "Implement a hello-world program"
        assert req.acceptance_criteria == ["program compiles", "prints hello"]
        assert req.rubric is not None
        assert req.spec_context == "Build a CLI that prints hello"

    def test_fields_optional_backward_compatible(self) -> None:
        req = EvaluationRequest(task_id="t1", submission=TextSubmission(content="x"))
        assert req.task_description is None
        assert req.acceptance_criteria == []
        assert req.rubric is None
        assert req.spec_context is None


class TestAIEvaluationWorkflow:
    async def test_pass(self, provider) -> None:
        provider.add_custom_contents(_PASS_RESULT)
        workflow = AIEvaluationWorkflow(provider)
        resp = await workflow.evaluate(_request(), None)
        assert resp.result.verdict.value == "pass"
        assert resp.result.overall_score == 0.85
        assert workflow.call_count == 1

    async def test_revise(self, provider) -> None:
        provider.add_custom_contents(_REVISE_RESULT)
        workflow = AIEvaluationWorkflow(provider)
        resp = await workflow.evaluate(_request(), None)
        assert resp.result.verdict.value == "revise"
        assert resp.result.revision_instructions

    async def test_rubric_mismatch_rejected(self, provider) -> None:
        provider.add_custom_contents(_INVALID_RESULT)
        workflow = AIEvaluationWorkflow(provider)
        with pytest.raises(InvalidEvaluationResultError):
            await workflow.evaluate(_request(), None)

    async def test_no_rubric_skips_validation(self, provider) -> None:
        provider.add_custom_contents(_PASS_RESULT)
        workflow = AIEvaluationWorkflow(provider)
        resp = await workflow.evaluate(_request(rubric=None), None)
        assert resp.result.verdict.value == "pass"
