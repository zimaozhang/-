# Agent Execution Plans

## When to create an execution plan

Complex milestones from `docs/IMPLEMENTATION_PLAN.md` must be implemented through a **self-contained execution plan** stored in this directory.

A milestone qualifies as "complex" when it:

- Spans more than three files.
- Introduces a new architectural layer or abstraction.
- Has dependencies on other milestones or infrastructure.
- Requires coordinated changes across `apps/web`, `apps/api`, and `packages/contracts`.
- Involves data persistence, schema changes, or migrations.
- Touches the AI provider interface or agent workflow.

## Execution plan format

Create a file named `.agent/M<NN>-<slug>.md` (e.g., `.agent/M01-api-contracts.md`). It must contain:

```markdown
# M<NN>: <Title>

## Status
[PLANNING | IN_PROGRESS | COMPLETE]

## Goal
One paragraph describing what this milestone delivers.

## Dependencies
- Completed milestones this depends on.
- Infrastructure requirements (PostgreSQL, Redis, Qdrant, etc.).

## Affected files
- [ ] path/to/file1.ts — what changes and why
- [ ] path/to/file2.py — what changes and why

## Implementation steps
1. [ ] Step one with specific details.
2. [ ] Step two with specific details.

## Acceptance criteria
- [ ] Criterion 1
- [ ] Criterion 2

## Test plan
- [ ] Unit test for X
- [ ] Integration test for Y

## Decisions made during implementation
- Record decisions as they happen.

## Completion notes
- Fill in after the milestone is done: what worked, what didn't, what changed.
```

## Rules

1. **Read before starting.** Read `AGENTS.md`, `docs/IMPLEMENTATION_PLAN.md`, and the milestone's execution plan before writing code.
2. **State the milestone.** Announce which milestone you are implementing at the start of work.
3. **Update as you go.** Mark steps complete as they are finished. Add decisions and notes in real time.
4. **Keep it scoped.** Do not drift into other milestones. If you discover work that belongs elsewhere, note it in `docs/IMPLEMENTATION_PLAN.md` and stay focused.
5. **Update the parent plan.** When a milestone is complete, update the checkboxes in `docs/IMPLEMENTATION_PLAN.md`.
6. **Report at completion.** List changed files, commands run, test results, unresolved issues, and the next milestone.
7. **Do not commit.** Follow the repository rule: no Git commits unless explicitly requested.
