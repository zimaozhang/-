# DoneAI Product Specification

## Product Problem

People have goals they want to accomplish — learning a skill, writing a document, building a project, planning an event — but they struggle with:

- **Decomposition paralysis:** Not knowing how to break a large goal into manageable steps.
- **Accountability drift:** Losing momentum without structured feedback or progress tracking.
- **Plan rigidity:** Plans that don't adapt when circumstances, knowledge, or priorities change.
- **Tool fragmentation:** Switching between task managers, note apps, AI chatbots, and calendars creates friction.

Existing AI chat interfaces are conversational but lack structured planning, task tracking, and evaluation. Existing project management tools lack intelligent decomposition and adaptive replanning.

DoneAI bridges this gap: an AI-powered, structured execution partner that turns goals into plans, guides users task-by-task, evaluates submitted work against rubrics, and adapts the remaining plan — all without requiring an account.

## Target Users

- **Vibe coders** — people who have a fuzzy product idea but not the technical vocabulary to specify it. They use AI coding tools (Cursor, Claude Code) and need help turning a vague requirement into a concrete, professional spec they can hand to the AI.
- **Self-directed learners** working through a curriculum or skill-acquisition goal.
- **Writers and content creators** managing drafting, editing, and publishing workflows.
- **Hobbyist programmers** building personal projects or learning new technologies.
- **Individuals planning personal events or projects** (trips, home projects, fitness goals).
- **Anyone who wants structured guidance** without creating an account or sharing personal data.

## Supported Goals

| Category | Examples |
|----------|----------|
| Learning | "Learn Rust," "Study world history," "Master linear algebra" |
| Writing | "Write a technical blog post," "Draft a short story," "Create documentation" |
| Content creation | "Record a video series," "Build a newsletter," "Create a course outline" |
| Programming | "Build a CLI tool," "Create a personal website," "Contribute to open source" |
| Personal digital projects | "Organize digital photos," "Set up a home lab," "Build a personal knowledge base" |
| Vibe coding | "An app that auto-categorizes my expenses with AI," "A tool that summarizes my notes," "A website to track my workouts" |
| General planning | "Plan a conference trip," "Organize a community event," "Create a fitness plan" |

## Unsupported Goals

DoneAI must refuse or redirect users who submit goals involving:

- Medical diagnosis, treatment recommendations, or health advice
- Legal conclusions, contract interpretation, or legal strategy
- Investment advice, financial planning, or trading recommendations
- Crisis intervention, self-harm, or emergency response
- Automatic purchasing, payment execution, or financial transactions
- Third-party account automation or credential handling
- Private document analysis (resumes, medical records, legal documents)

## Submission Types

| Type | Description | Example |
|------|-------------|---------|
| Plain text | Freeform text response | "I completed Chapter 3 exercises" |
| Markdown | Structured text with formatting | A blog post draft, study notes |
| Source code | Code snippet or repository link | A completed coding exercise |
| Public URL | Link to published work | A deployed site, published article |
| Checklist confirmation | Binary yes/no per item | "Installed tools: yes, Read chapter: yes" |

## Primary User Journey

1. **Landing** — User arrives at the homepage. No sign-up. A clear prompt invites them to describe a goal.
2. **Goal creation** — User enters a goal in natural language. The system normalizes it, confirms the category, and warns about unsupported goal types.
3. **Clarification interview** — For vibe-coding goals, the system asks a few one-question prompts (target user, platform, storage, scope, stack). Each question explains *why* the answer matters, so the user learns the technical thinking while specifying the product.
4. **Spec generation** — For vibe-coding goals, the system writes a professional product spec: problem statement, target users, core flows, prioritized features (MoSCoW), data model, API contract, tech stack (with rationale), non-goals, and MVP scope.
5. **Plan generation** — The AI generates a structured plan from the spec: normalized goal, definition of done, ordered stages, actionable tasks with dependencies, estimated effort, submission types, and evaluation rubrics. User reviews and confirms.
6. **Spec view** — A dedicated tab shows the PRD, data model, API contract, and non-goals for reference.
7. **Task map** — User sees a visual graph of tasks and dependencies. The first available task is highlighted. Completed tasks glow. Locked tasks are visually distinct.
8. **Today's task** — A focused view shows only the current actionable task: description, submission type, acceptance criteria, and the evaluation rubric it will be judged against. For vibe-coding, it also offers a **copyable prompt bundle** — a self-contained markdown prompt (spec slice + task + acceptance criteria + non-goals) meant to be pasted into a *fresh* AI-coder session.
9. **Submission** — User pastes their work (or the AI coder's output) back. The system sends it for evaluation along with the task description, acceptance criteria, rubric, and spec context.
10. **Evaluation** — The AI evaluates the submission against the acceptance criteria and rubric. Result: pass, revise, or skip. Feedback is specific and actionable.
11. **Progress update** — The task map updates. Dependencies are recalculated. Next available tasks are revealed.
12. **Conditional replanning** — If a task fails repeatedly, or if the user requests it, the system regenerates affected future tasks while preserving completed work.
13. **Completion** — When all required tasks are passed and the definition of done is met, the project is marked complete. A summary is shown.
14. **Persistence** — User can close the browser and return. All project data is stored locally in IndexedDB. Nothing is on a server.
15. **Deletion** — User can delete a project at any time. All local data is removed immediately.

## MVP Feature List

### Core Flow
- [ ] Goal input with category detection and unsupported-goal refusal
- [ ] Structured plan generation (stages, tasks, dependencies, rubrics)
- [ ] Interactive task dependency graph (React Flow)
- [ ] Focused "today's task" view
- [ ] Multi-type submission (text, markdown, code, URL, checklist)
- [ ] Rubric-based AI evaluation with streaming event display
- [ ] Progress tracking with visual state on task nodes
- [ ] Conditional replanning (preserve completed, regenerate future)

### Vibe Coding
- [ ] Clarification interview (one question at a time, each with "why this matters")
- [ ] Product spec generation (PRD, features, data model, API contract, tech stack, non-goals)
- [ ] Spec view tab on the project page
- [ ] Self-contained context bundle per task (copyable prompt for a fresh AI-coder session)
- [ ] Verification against acceptance criteria (real AI evaluation of pasted output)

### Data & Persistence
- [ ] IndexedDB-backed project storage with Zod schema validation
- [ ] Schema versioning and migration support
- [ ] Project export (JSON download)
- [ ] Project import (JSON upload)
- [ ] Project deletion

### Interface
- [ ] Dark spatial canvas with aurora gradient background
- [ ] Glass-like task cards
- [ ] Responsive layout (desktop and mobile)
- [ ] Keyboard-accessible interactive elements
- [ ] Motion only where it adds meaningful feedback
- [ ] Reduced-motion support

### Privacy & Safety
- [ ] Privacy notice on landing page
- [ ] PII detection and redaction before AI requests
- [ ] Unsupported goal detection and refusal
- [ ] Clear disclosure about AI provider data handling

### Knowledge (RAG)
- [ ] Curated public knowledge ingestion pipeline
- [ ] Hybrid vector + keyword retrieval
- [ ] Local reranking
- [ ] Source attribution in AI responses
- [ ] Separation of sourced facts from AI recommendations

### Infrastructure
- [ ] Health check endpoints
- [ ] Admin-protected knowledge ingestion
- [ ] Redis-backed temporary job state with TTL
- [ ] PostgreSQL for public knowledge metadata
- [ ] Qdrant for vector search

## Explicit Non-Goals

- User accounts, authentication, or identity management
- Persistent server-side storage of user goals, plans, or submissions
- Real-time collaboration or multi-user features
- Native mobile applications (responsive web only for MVP)
- Image, video, or file upload
- Payment processing or subscription management
- Social features, sharing, or public profiles
- Integration with third-party calendars, email, or task managers
- Autonomous agent loops (all agent behavior is bounded and explicit)
- General-purpose chatbot (every interaction is goal/plan/task scoped)

## Product Success Criteria

1. A user can describe a goal and receive a structured, actionable plan without creating an account.
2. A user can complete a multi-task project end-to-end: create → plan → execute → evaluate → adapt → complete.
3. A user can close the browser mid-project and return to find all progress intact via IndexedDB.
4. A user can delete their project and all local data in one action.
5. No user goal, plan, submission, or evaluation text is persisted on the server.
6. The interface is usable on both desktop and mobile viewports.
7. All interactive elements are keyboard accessible.
8. AI evaluation feedback is rubric-anchored and actionable (not generic encouragement).
9. Replanning preserves completed tasks and only modifies affected future tasks.
10. PII is detected and redacted before any text reaches the AI provider.
