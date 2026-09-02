"""Evaluation models — submission types and evaluation contracts."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field, HttpUrl, model_validator

from .plan import EvaluationRubric


class SubmissionType(StrEnum):
    """Type of submission."""

    TEXT = "text"
    MARKDOWN = "markdown"
    CODE = "code"
    URL = "url"
    CHECKLIST = "checklist"


# ── Submission discriminated union ───────────────────────────


class TextSubmission(BaseModel):
    """Plain text submission."""

    type: Literal[SubmissionType.TEXT] = SubmissionType.TEXT
    content: str = Field(min_length=1, max_length=50000, description="Plain text content")


class MarkdownSubmission(BaseModel):
    """Markdown-formatted submission."""

    type: Literal[SubmissionType.MARKDOWN] = SubmissionType.MARKDOWN
    content: str = Field(min_length=1, max_length=50000, description="Markdown content")


class CodeSubmission(BaseModel):
    """Source code submission."""

    type: Literal[SubmissionType.CODE] = SubmissionType.CODE
    content: str = Field(min_length=1, max_length=100000, description="Source code content")
    language: str | None = Field(default=None, description="Programming language hint", examples=["rust"])


class PublicURLSubmission(BaseModel):
    """Public URL submission.

    The server does NOT fetch or inspect the URL. It is passed as-is to the AI provider.
    """

    type: Literal[SubmissionType.URL] = SubmissionType.URL
    url: HttpUrl = Field(description="Public URL to submitted work")
    description: str | None = Field(
        default=None, max_length=2000, description="Optional description of what the URL contains"
    )


class ChecklistItem(BaseModel):
    """A single checklist item."""

    label: str = Field(min_length=1, description="Item label")
    completed: bool = Field(default=False, description="Whether the item is confirmed complete")


class ChecklistSubmission(BaseModel):
    """Checklist submission."""

    type: Literal[SubmissionType.CHECKLIST] = SubmissionType.CHECKLIST
    items: list[ChecklistItem] = Field(min_length=1, description="Checklist items")
    notes: str | None = Field(default=None, max_length=5000, description="Optional notes")


SubmissionUnion = Annotated[
    TextSubmission | MarkdownSubmission | CodeSubmission | PublicURLSubmission | ChecklistSubmission,
    Field(discriminator="type"),
]


# ── Evaluation request ───────────────────────────────────────


class EvaluationRequest(BaseModel):
    """Request to evaluate a task submission.

    The server is stateless, so the client must send what to judge against:
    the task description, acceptance criteria, and rubric (plus an optional
    product-spec slice for vibe-coding tasks). These fields are optional so the
    existing fake evaluator and older clients remain valid.
    """

    task_id: str = Field(min_length=1, description="Task being evaluated", examples=["task_1"])
    submission: SubmissionUnion = Field(description="User's submission to evaluate")
    task_description: str | None = Field(
        default=None, max_length=2000, description="What the task asked the user to produce"
    )
    acceptance_criteria: list[str] = Field(
        default_factory=list, description="Verifiable acceptance criteria to judge against"
    )
    rubric: EvaluationRubric | None = Field(
        default=None, description="Scoring rubric; when present the result must match it"
    )
    spec_context: str | None = Field(
        default=None, max_length=20000, description="Product/technical spec slice relevant to this task"
    )

    model_config = {"extra": "forbid"}


# ── Evaluation result ────────────────────────────────────────


class EvaluationVerdict(StrEnum):
    """Final evaluation verdict."""

    PASS = "pass"
    REVISE = "revise"
    SKIP = "skip"


class EvaluationDimension(BaseModel):
    """Score and feedback for a single rubric dimension."""

    criterion: str = Field(description="Rubric dimension being scored")
    score: float = Field(ge=0.0, le=1.0, description="Score for this dimension")
    weight: float = Field(gt=0.0, le=1.0, description="Weight of this dimension")
    feedback: str = Field(description="Specific actionable feedback for this dimension")


class EvaluationIssue(BaseModel):
    """A single issue found during evaluation."""

    severity: Literal["blocker", "major", "minor", "suggestion"] = Field(description="Issue severity")
    description: str = Field(description="Issue description")
    suggestion: str | None = Field(default=None, description="How to fix the issue")


class EvaluationResult(BaseModel):
    """Evaluation result for a task submission."""

    verdict: EvaluationVerdict = Field(description="Pass, revise, or skip")
    overall_score: float = Field(ge=0.0, le=1.0, description="Weighted overall score")
    dimensions: list[EvaluationDimension] = Field(description="Per-dimension scores and feedback")
    strengths: list[str] = Field(default_factory=list, description="What was done well")
    issues: list[EvaluationIssue] = Field(default_factory=list, description="Issues found")
    revision_instructions: str | None = Field(
        default=None, description="What to revise when verdict is 'revise'"
    )
    next_action: str = Field(description="Suggested next action", examples=["Proceed to task_4"])
    confidence: float = Field(
        ge=0.0, le=1.0, description="AI confidence in the evaluation", examples=[0.85]
    )

    @model_validator(mode="after")
    def _validate_dimension_weights(self) -> "EvaluationResult":
        total = sum(d.weight for d in self.dimensions)
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"Dimension weights sum to {total}, expected 1.0")
        return self

    @model_validator(mode="after")
    def _validate_revision_when_revise(self) -> "EvaluationResult":
        if self.verdict == EvaluationVerdict.REVISE and not self.revision_instructions:
            raise ValueError("revision_instructions is required when verdict is 'revise'")
        return self


class EvaluationLimitations(BaseModel):
    """Known limitations of the evaluation."""

    automated: bool = Field(default=True, description="Whether evaluation was automated")
    limitations: list[str] = Field(
        default_factory=list,
        description="Known limitations of this evaluation",
    )


class EvaluationResponse(BaseModel):
    """Response containing an evaluation result."""

    evaluation_id: str = Field(description="Unique evaluation identifier", examples=["eval_abc123"])
    task_id: str = Field(description="Task that was evaluated")
    result: EvaluationResult = Field(description="The evaluation result")
    limitations: EvaluationLimitations | None = Field(default=None, description="Known evaluation limitations")
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
