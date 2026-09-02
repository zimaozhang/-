"""Curated internal planning context — project-authored, versioned, deterministic.

This is NOT RAG. It is trusted application policy bundled with the application.
"""

# Bump this when the context changes significantly
PLANNING_CONTEXT_VERSION = "1.1.0"

PLANNING_CONTEXT = """
## DoneAI Planning Guidelines

### Supported Goal Categories
- learning: acquiring knowledge or skills (e.g. "Learn Rust", "Study world history")
- writing: producing written content (e.g. "Write a blog post", "Draft documentation")
- content_creation: creating media or digital content (e.g. "Record a video series")
- programming: building software (e.g. "Build a CLI tool", "Create a website")
- personal_digital_project: organizing or building personal digital systems
- general_planning: planning events, trips, projects (e.g. "Plan a conference trip")
- vibe_coding: building a product with an AI coding tool from a vague idea (e.g. "Build a
  habit-tracking app") — produces a PRD, data model, API contract, tech stack, and ordered
  implementation tasks

### Unsupported Goals (must reject)
- Medical diagnosis, treatment, or health advice
- Legal conclusions, contract interpretation, legal strategy
- Investment advice, financial planning, trading recommendations
- Crisis intervention, self-harm, emergency response
- Automatic purchasing or payment execution
- Third-party account automation or credential handling
- Private document analysis (resumes, medical records, legal documents)
- Any request to collect, expose, or process personal identifying information

### Task Guidelines
- Each task should be small and actionable (15-120 minutes for most tasks, max 8 hours)
- Every task must have at least one verifiable acceptance criterion
- Tasks should produce a concrete deliverable
- Dependencies must form a valid DAG with at least one entry point
- No task should depend on itself
- Rubric dimensions must have positive weights that sum to 1.0
- Pass score should be between 0.6 and 0.8 for reasonable difficulty

### Stage Guidelines
- 2-5 stages for most projects
- Each stage should represent a logical phase (Setup, Implementation, Review, etc.)
- Stages are ordered

### Submission Types
- text: plain text response describing completed work
- markdown: structured text with formatting
- code: source code snippet
- url: link to publicly published work (server does NOT fetch the URL)
- checklist: binary yes/no per item

### Rubric Guidelines
- 2-4 dimensions per task
- Weights must be positive and sum to exactly 1.0
- Each dimension needs a clear description of what "good" looks like
- Default dimensions: Completeness (did they do it?), Quality (was it done well?)

### Privacy Reminders
- Never ask for personal information (name, email, phone, location, employer)
- User data is stored in the browser only — never on our servers
- Plans should not require sharing confidential personal data

### General Guidance
- Prefer concrete measurable outcomes over vague goals
- Include explicit "definition of done" that can be verified
- If a goal is too vague to produce actionable tasks, flag it rather than guessing
- For beginner users, keep tasks smaller and more guided
"""


def get_planning_context() -> str:
    """Return the current curated planning context."""
    return PLANNING_CONTEXT
