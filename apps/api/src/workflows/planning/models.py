"""Internal AI planning models — NOT exposed in public OpenAPI.

These models represent the AI-output format at each stage before
deterministic assembly into the public ProjectPlan schema.
"""

from pydantic import BaseModel, Field

from ...schemas.plan import (  # Reuse public rubric models
    EvaluationRubric,
    GoalCategory,
    ProductSpec,
    SubmissionType,
)

# ── Draft plan (AI-internal) ──────────────────────────────────

class DraftTask(BaseModel):
    """A single task as output by the AI planner."""

    ref: str = Field(min_length=1, max_length=20, description="Temporary reference like 't1'")
    stage_ref: str = Field(min_length=1, max_length=20, description="Reference to parent stage")
    title: str = Field(min_length=1, max_length=200, description="Short task title")
    objective: str = Field(min_length=1, max_length=1000, description="What the user should accomplish")
    instructions: list[str] = Field(default_factory=list, max_length=10, description="Step-by-step instructions")
    estimated_minutes: int = Field(ge=1, le=480, description="Estimated effort in minutes")
    dependency_refs: list[str] = Field(default_factory=list, max_length=20, description="References to prerequisite tasks")
    acceptance_criteria: list[str] = Field(min_length=1, max_length=10, description="Verifiable completion criteria")
    submission_type: SubmissionType = Field(description="Expected submission format")
    rubric: EvaluationRubric = Field(description="Scoring rubric")
    required: bool = Field(default=True, description="Whether this task is required for completion")

    model_config = {"extra": "forbid"}


class DraftStage(BaseModel):
    """A logical grouping of tasks."""

    ref: str = Field(min_length=1, max_length=20, description="Temporary reference like 's1'")
    title: str = Field(min_length=1, max_length=200, description="Stage title")
    description: str = Field(default="", max_length=1000, description="Stage description")


class DraftPlan(BaseModel):
    """Complete AI-generated draft before assembly."""

    definition_of_done: str = Field(min_length=1, max_length=2000, description="Concrete definition of project completion")
    stages: list[DraftStage] = Field(min_length=1, max_length=10, description="Ordered stages")
    tasks: list[DraftTask] = Field(min_length=1, max_length=50, description="All tasks")
    risks: list[str] = Field(default_factory=list, max_length=10, description="Identified risks or assumptions")

    model_config = {"extra": "forbid"}


# ── Safety ────────────────────────────────────────────────────

class SafetyDecision(BaseModel):
    """Output of the safety guard."""

    verdict: str = Field(description="allowed | unsupported | unsafe | needs_safe_reframing")
    code: str = Field(description="Machine-readable reason code")
    reason: str = Field(default="", description="Human-readable explanation (no sensitive content)")


# ── Normalizer ────────────────────────────────────────────────

class NormalizedGoalOutput(BaseModel):
    """Output of the goal normalizer."""

    title: str = Field(min_length=1, max_length=200, description="Concise project title")
    normalized_goal: str = Field(min_length=1, max_length=2000, description="Refined goal statement")
    category: GoalCategory = Field(description="Detected or confirmed category")
    definition_of_done_candidates: list[str] = Field(min_length=1, max_length=5, description="Candidate definitions of done")
    assumptions: list[str] = Field(default_factory=list, max_length=10, description="Explicit assumptions")
    missing_info: list[str] = Field(default_factory=list, max_length=10, description="Non-critical missing information")
    scope_boundaries: str = Field(default="", max_length=500, description="What is in scope and out of scope")
    recommended_intensity: str = Field(default="moderate", description="casual | moderate | intensive")

    model_config = {"extra": "forbid"}


# ── Planner ───────────────────────────────────────────────────

class PlannerOutput(BaseModel):
    """Raw planner output before critique."""

    draft: DraftPlan = Field(description="The draft plan")

    model_config = {"extra": "forbid"}


# ── Spec generator ────────────────────────────────────────────

class SpecOutput(BaseModel):
    """Raw spec generator output (vibe coding)."""

    spec: ProductSpec = Field(description="The generated product/technical spec")

    model_config = {"extra": "forbid"}


# ── Critic ────────────────────────────────────────────────────

class CriticFinding(BaseModel):
    """A single finding from the plan critic."""

    code: str = Field(description="Machine-readable finding code")
    severity: str = Field(description="critical | warning | suggestion")
    ref: str = Field(default="", description="Stage or task reference if applicable")
    description: str = Field(description="User-safe description of the finding")


class CriticOutput(BaseModel):
    """Output of the plan critic."""

    findings: list[CriticFinding] = Field(default_factory=list, max_length=30, description="Structured findings")

    model_config = {"extra": "forbid"}


# ── Finalizer ─────────────────────────────────────────────────

class FinalizerOutput(BaseModel):
    """Corrected final draft."""

    draft: DraftPlan = Field(description="The corrected plan")

    model_config = {"extra": "forbid"}
