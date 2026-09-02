/**
 * Context-bundle builder for vibe-coding tasks.
 *
 * Turns a product spec + a single task into a self-contained markdown prompt the
 * user pastes into a *fresh* AI-coder session. Keeping each task's prompt scoped
 * to just that task (plus the spec it needs) is the whole point of the feature:
 * it bounds the context the AI coder sees, which reduces token waste, memory
 * drift, and hallucination.
 */

import type { ProductSpec, Task } from '@doneai/contracts/local/project-schema';

export function buildSpecContext(spec: ProductSpec): string {
  const lines: string[] = [];
  lines.push('## Product spec');
  lines.push('');
  lines.push(`**What we are building:** ${spec.problemStatement}`);
  lines.push('');

  if (spec.targetUsers.length > 0) {
    lines.push(`**Target users:** ${spec.targetUsers.join(', ')}`);
    lines.push('');
  }

  if (spec.coreUserFlows.length > 0) {
    lines.push('**Core user flows:**');
    for (const flow of spec.coreUserFlows) lines.push(`- ${flow}`);
    lines.push('');
  }

  if (spec.features.length > 0) {
    lines.push('**Features (MoSCoW):**');
    for (const f of spec.features) {
      lines.push(`- \`${f.priority}\` ${f.name} — ${f.description}`);
    }
    lines.push('');
  }

  if (spec.dataModel.length > 0) {
    lines.push('**Data model:**');
    for (const entity of spec.dataModel) {
      const fields = entity.fields.map((f) => `${f.name} (${f.type})`).join(', ');
      lines.push(`- ${entity.name}: ${fields}`);
      for (const rel of entity.relationships) lines.push(`  - related to ${rel}`);
    }
    lines.push('');
  }

  if (spec.apiContract.length > 0) {
    lines.push('**API contract:**');
    for (const ep of spec.apiContract) {
      lines.push(`- ${ep.method} ${ep.path} — ${ep.description}`);
    }
    lines.push('');
  }

  if (spec.techStack) {
    const stack: string[] = [];
    if (spec.techStack.languages.length > 0) stack.push(spec.techStack.languages.join(', '));
    if (spec.techStack.frontend) stack.push(`frontend: ${spec.techStack.frontend}`);
    if (spec.techStack.backend) stack.push(`backend: ${spec.techStack.backend}`);
    if (spec.techStack.database) stack.push(`database: ${spec.techStack.database}`);
    if (stack.length > 0) {
      lines.push(`**Tech stack:** ${stack.join('; ')}`);
      if (spec.techStack.rationale) lines.push(`_Why:_ ${spec.techStack.rationale}`);
      lines.push('');
    }
  }

  if (spec.nonGoals.length > 0) {
    lines.push('**Non-goals (do NOT build these now):**');
    for (const ng of spec.nonGoals) lines.push(`- ${ng}`);
    lines.push('');
  }

  if (spec.mvpScope) {
    lines.push(`**MVP scope:** ${spec.mvpScope}`);
    lines.push('');
  }

  return lines.join('\n');
}

function renderTaskSlice(task: Task): string {
  const lines: string[] = [];
  lines.push('## Task');
  lines.push('');
  lines.push(`**${task.title}**`);
  lines.push('');
  lines.push(task.description);
  lines.push('');
  lines.push('**Acceptance criteria (all must be met):**');
  for (const ac of task.acceptanceCriteria) lines.push(`- ${ac}`);
  lines.push('');
  lines.push(`**Submission format:** ${task.submissionType}`);
  lines.push('');
  return lines.join('\n');
}

/**
 * Render a self-contained prompt bundle for one task.
 *
 * @param spec The product spec (may be undefined for non-vibe-coding projects).
 * @param task The single task to prompt an AI coder to implement.
 * @returns Markdown to paste into a fresh AI-coder session.
 */
export function buildContextBundle(spec: ProductSpec | undefined, task: Task): string {
  const parts: string[] = [];

  if (spec) parts.push(buildSpecContext(spec));
  parts.push(renderTaskSlice(task));
  parts.push(
    '## Instructions',
    '',
    'Implement exactly this task in a **new session** (do not continue a previous',
    'conversation). Match the spec and the acceptance criteria precisely; do not build',
    'anything outside the task scope or the non-goals above. When done, paste your',
    'output back into the plan to verify it against the acceptance criteria.'
  );

  return parts.join('\n');
}
