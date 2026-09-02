"""Plan and goal models — canonical API contracts for plan generation."""

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator

from .common import SourceCitation


class GoalCategory(StrEnum):
    """Supported goal categories."""

    LEARNING = "learning"
    WRITING = "writing"
    CONTENT_CREATION = "content_creation"
    PROGRAMMING = "programming"
    PERSONAL_DIGITAL_PROJECT = "personal_digital_project"
    GENERAL_PLANNING = "general_planning"
    VIBE_CODING = "vibe_coding"


class ExperienceLevel(StrEnum):
    """User self-reported experience level for the goal domain."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Intensity(StrEnum):
    """Desired pace / intensity for the project."""

    CASUAL = "casual"
    MODERATE = "moderate"
    INTENSIVE = "intensive"


class BudgetLevel(StrEnum):
    """Budget constraint for the project (time/effort, not money)."""

    MINIMAL = "minimal"
    STANDARD = "standard"
    EXTENSIVE = "extensive"


class TaskStatus(StrEnum):
    """Status of a single task within a plan."""

    LOCKED = "locked"
    AVAILABLE = "available"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    PASSED = "passed"
    REVISE = "revise"
    SKIPPED = "skipped"


class ProjectStatus(StrEnum):
    """Overall project status."""

    DRAFT = "draft"
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class SubmissionType(StrEnum):
    """Types of work a user can submit for a task."""

    TEXT = "text"
    MARKDOWN = "markdown"
    CODE = "code"
    URL = "url"
    CHECKLIST = "checklist"


# ── Goal intake ──────────────────────────────────────────────


class GoalConstraints(BaseModel):
    """Optional constraints for plan generation."""

    experience_level: ExperienceLevel | None = Field(default=None, description="User experience in this domain")
    intensity: Intensity | None = Field(default=None, description="Desired pace")
    budget: BudgetLevel | None = Field(default=None, description="Time/effort budget")
    max_tasks: int | None = Field(default=None, ge=1, le=100, description="Maximum number of tasks")
    deadline: str | None = Field(default=None, description="Optional deadline description")
    additional_notes: str | None = Field(
        default=None, max_length=2000, description="Additional context for planning"
    )


class GoalIntakeRequest(BaseModel):
    """User-submitted goal for plan generation."""

    goal: str = Field(
        min_length=1,
        max_length=5000,
        description="Freeform goal description",
        examples=["Learn Rust and build a small CLI tool for managing dotfiles"],
    )
    category: GoalCategory | None = Field(
        default=None,
        description="Optional category hint; auto-detected when omitted",
    )
    constraints: GoalConstraints | None = Field(default=None, description="Optional planning constraints")


# ── Normalized goal ──────────────────────────────────────────


class NormalizedGoal(BaseModel):
    """AI-normalized goal after category detection and refinement."""

    original: str = Field(description="User's original goal text")
    normalized: str = Field(
        min_length=1,
        description="AI-refined goal statement",
    )
    category: GoalCategory = Field(description="Detected or confirmed category")
    detected_unsupported: bool = Field(
        default=False, description="Whether the goal falls into an unsupported category"
    )
    unsupported_reason: str | None = Field(
        default=None, description="Explanation when goal cannot be supported"
    )


class DefinitionOfDone(BaseModel):
    """Explicit definition of project completion."""

    statement: str = Field(min_length=1, description="Clear definition of what 'done' means")
    measurable_indicators: list[str] = Field(
        default_factory=list, description="Measurable indicators of completion"
    )


# ── Product spec (vibe coding) ────────────────────────────────


class ProductFeature(BaseModel):
    """A single feature in a product spec, prioritized MoSCoW-style."""

    name: str = Field(min_length=1, description="Short feature name")
    priority: str = Field(description="Priority: must | should | could | won't", examples=["must"])
    description: str = Field(min_length=1, description="What the feature does")
    acceptance_criteria: list[str] = Field(
        default_factory=list, description="Verifiable acceptance criteria for this feature"
    )


class DataField(BaseModel):
    """A single field on a data entity."""

    name: str = Field(min_length=1, description="Field name")
    type: str = Field(min_length=1, description="Field type, e.g. string / integer / boolean")
    description: str = Field(default="", description="What the field stores")


class DataEntity(BaseModel):
    """A data entity (table/collection) in the product's data model."""

    name: str = Field(min_length=1, description="Entity name, e.g. Transaction")
    fields: list[DataField] = Field(min_length=1, description="Fields on this entity")
    relationships: list[str] = Field(
        default_factory=list, description="Relationships to other entities"
    )


class ApiEndpoint(BaseModel):
    """A single endpoint in the product's API contract."""

    method: str = Field(description="HTTP method", examples=["POST"])
    path: str = Field(min_length=1, description="Endpoint path", examples=["/api/transactions"])
    description: str = Field(min_length=1, description="What the endpoint does")
    request: str | None = Field(default=None, description="Request body shape")
    response: str | None = Field(default=None, description="Response body shape")


class TechStack(BaseModel):
    """Recommended technology stack with rationale."""

    languages: list[str] = Field(default_factory=list, description="Languages/frameworks")
    frontend: str | None = Field(default=None, description="Frontend stack")
    backend: str | None = Field(default=None, description="Backend stack")
    database: str | None = Field(default=None, description="Data store")
    rationale: str = Field(default="", description="Why this stack fits the goal")


class ProductSpec(BaseModel):
    """A professional product/technical spec for a vibe-coding goal."""

    problem_statement: str = Field(min_length=1, description="What the product does, one paragraph")
    target_users: list[str] = Field(default_factory=list, description="Who the product is for")
    core_user_flows: list[str] = Field(default_factory=list, description="Key user journeys")
    features: list[ProductFeature] = Field(default_factory=list, description="Prioritized features")
    data_model: list[DataEntity] = Field(default_factory=list, description="Entities and fields")
    api_contract: list[ApiEndpoint] = Field(default_factory=list, description="API endpoints")
    tech_stack: TechStack | None = Field(default=None, description="Recommended stack")
    non_goals: list[str] = Field(default_factory=list, description="Explicit scope boundaries")
    mvp_scope: str = Field(default="", description="What is in v1")


# ── Rubric ───────────────────────────────────────────────────

RUBRIC_WEIGHT_TOLERANCE: float = 0.001


class RubricDimension(BaseModel):
    """A single evaluation dimension within a rubric."""

    criterion: str = Field(min_length=1, description="What is being evaluated", examples=["Correctness"])
    weight: float = Field(gt=0.0, le=1.0, description="Relative weight of this dimension (0–1]")
    description: str = Field(min_length=1, description="How this dimension is evaluated")
    pass_threshold: float = Field(
        default=0.6, ge=0.0, le=1.0, description="Minimum score to pass this dimension"
    )


class EvaluationRubric(BaseModel):
    """Scoring rubric for evaluating task submissions."""

    dimensions: list[RubricDimension] = Field(min_length=1, description="Evaluation dimensions")
    pass_score: float = Field(
        ge=0.0, le=1.0, description="Overall weighted score required to pass", examples=[0.7]
    )
    scoring_range: tuple[float, float] = Field(
        default=(0.0, 1.0), description="Minimum and maximum possible scores"
    )

    @model_validator(mode="after")
    def _validate_weights_sum(self) -> "EvaluationRubric":
        total = sum(d.weight for d in self.dimensions)
        if abs(total - 1.0) > RUBRIC_WEIGHT_TOLERANCE:
            raise ValueError(
                f"Rubric dimension weights sum to {total}, expected 1.0 "
                f"(tolerance ±{RUBRIC_WEIGHT_TOLERANCE})"
            )
        return self

    @model_validator(mode="after")
    def _validate_pass_score_range(self) -> "EvaluationRubric":
        lo, hi = self.scoring_range
        if lo >= hi:
            raise ValueError(f"Scoring range low ({lo}) must be less than high ({hi})")
        if not (lo <= self.pass_score <= hi):
            raise ValueError(
                f"Pass score {self.pass_score} is outside scoring range [{lo}, {hi}]"
            )
        return self


# ── Stage ────────────────────────────────────────────────────


class Stage(BaseModel):
    """A stage groups ordered tasks within a plan."""

    id: str = Field(min_length=1, description="Unique stage identifier", examples=["stage_1"])
    title: str = Field(min_length=1, description="Stage title", examples=["Foundations"])
    description: str = Field(default="", description="Stage description")
    order: int = Field(ge=0, description="Deterministic order within the plan")


# ── Task ─────────────────────────────────────────────────────


class TaskDependency(BaseModel):
    """Reference to a task that must be completed before this task."""

    task_id: str = Field(min_length=1, description="ID of the prerequisite task")


class TaskNode(BaseModel):
    """A single actionable task within a plan."""

    id: str = Field(min_length=1, description="Unique task identifier", examples=["task_1"])
    stage_id: str = Field(min_length=1, description="ID of the parent stage")
    title: str = Field(min_length=1, description="Task title", examples=["Install Rust toolchain"])
    description: str = Field(min_length=1, description="Detailed task description")
    dependencies: list[str] = Field(
        default_factory=list,
        description="IDs of tasks that must be completed before this task",
    )
    estimated_effort_minutes: int = Field(gt=0, le=480, description="Estimated effort in minutes (max 8 hours)")
    submission_type: SubmissionType = Field(description="Expected submission format")
    acceptance_criteria: list[str] = Field(min_length=1, description="Non-empty acceptance criteria")
    evaluation_rubric: EvaluationRubric = Field(description="Rubric for evaluating this task")
    status: TaskStatus = Field(default=TaskStatus.LOCKED, description="Current task status")
    citations: list[SourceCitation] = Field(
        default_factory=list,
        description="Knowledge sources cited in task generation",
    )


# ── Plan ─────────────────────────────────────────────────────


class ProjectPlan(BaseModel):
    """A complete structured plan for a goal."""

    id: str = Field(min_length=1, description="Unique plan identifier", examples=["plan_abc123"])
    normalized_goal: NormalizedGoal = Field(description="AI-normalized goal")
    definition_of_done: DefinitionOfDone = Field(description="Definition of project completion")
    stages: list[Stage] = Field(min_length=1, description="Ordered stages")
    tasks: list[TaskNode] = Field(min_length=1, description="All tasks across all stages")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    status: ProjectStatus = Field(default=ProjectStatus.DRAFT)
    product_spec: ProductSpec | None = Field(
        default=None, description="Product/technical spec when the goal is vibe coding"
    )

    @model_validator(mode="after")
    def _validate_structure(self) -> "ProjectPlan":
        self._check_unique_ids()
        self._check_unique_stage_order()
        self._check_task_stage_refs()
        self._check_task_dependency_refs()
        self._check_no_self_dependencies()
        self._check_no_dependency_cycles()
        self._check_at_least_one_available()
        return self

    def _check_unique_ids(self) -> None:
        stage_ids = [s.id for s in self.stages]
        if len(stage_ids) != len(set(stage_ids)):
            raise ValueError("Duplicate stage IDs found")
        task_ids = [t.id for t in self.tasks]
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("Duplicate task IDs found")

    def _check_unique_stage_order(self) -> None:
        orders = [s.order for s in self.stages]
        if len(orders) != len(set(orders)):
            raise ValueError("Duplicate stage orders found")

    def _check_task_stage_refs(self) -> None:
        stage_ids = {s.id for s in self.stages}
        for task in self.tasks:
            if task.stage_id not in stage_ids:
                raise ValueError(f"Task '{task.id}' references unknown stage '{task.stage_id}'")

    def _check_task_dependency_refs(self) -> None:
        task_ids = {t.id for t in self.tasks}
        for task in self.tasks:
            for dep_id in task.dependencies:
                if dep_id not in task_ids:
                    raise ValueError(
                        f"Task '{task.id}' depends on unknown task '{dep_id}'"
                    )

    def _check_no_self_dependencies(self) -> None:
        for task in self.tasks:
            if task.id in task.dependencies:
                raise ValueError(f"Task '{task.id}' cannot depend on itself")

    def _check_no_dependency_cycles(self) -> None:
        task_ids = {t.id for t in self.tasks}
        deps: dict[str, set[str]] = {t.id: set(t.dependencies) for t in self.tasks}

        # Kahn's algorithm for cycle detection
        in_degree: dict[str, int] = {tid: len(deps[tid]) for tid in task_ids}
        queue = [tid for tid, deg in in_degree.items() if deg == 0]
        visited = 0

        while queue:
            node = queue.pop()
            visited += 1
            for tid in task_ids:
                if node in deps[tid]:
                    in_degree[tid] -= 1
                    if in_degree[tid] == 0:
                        queue.append(tid)

        if visited != len(task_ids):
            raise ValueError("Dependency cycle detected in task graph")

    def _check_at_least_one_available(self) -> None:
        if not any(not t.dependencies for t in self.tasks):
            raise ValueError("At least one task must have no dependencies")


# ── API request / response ───────────────────────────────────


class CreatePlanRequest(BaseModel):
    """Request to generate a plan from a goal."""

    goal: GoalIntakeRequest = Field(description="Goal description and constraints")

    model_config = {"extra": "forbid"}


class CreatePlanAcceptedResponse(BaseModel):
    """Response when a plan generation job is accepted."""

    job_id: str = Field(description="Job identifier for polling", examples=["job_abc123"])
    status: str = Field(default="pending", description="Initial job status")


class PlanResultResponse(BaseModel):
    """Response containing a completed plan."""

    job_id: str = Field(description="Job identifier")
    status: str = Field(default="completed")
    plan: ProjectPlan = Field(description="The generated plan")
    citations: list[SourceCitation] = Field(
        default_factory=list,
        description="All knowledge sources cited in the plan",
    )


class AnswerPlanRequest(BaseModel):
    """Request to resume a paused plan job with the user's answer."""

    answer: str = Field(
        min_length=1,
        max_length=2000,
        description="The user's answer to the pending clarification question",
        examples=["beginner"],
    )

    model_config = {"extra": "forbid"}


class AnswerPlanResponse(BaseModel):
    """Response when a paused plan job is resumed with the user's answer."""

    job_id: str = Field(description="Job identifier", examples=["job_abc123"])
    status: str = Field(default="resuming", description="New job status after accepting the answer")
