import { describe, it, expect } from 'vitest';
import { readFileSync } from 'fs';
import { resolve } from 'path';
import {
  Project,
  Plan,
  Task,
  detectSchemaVersion,
  CURRENT_SCHEMA_VERSION,
} from './project-schema';

function loadFixture(name: string): unknown {
  const path = resolve(__dirname, '../../fixtures', name);
  return JSON.parse(readFileSync(path, 'utf-8'));
}

describe('Project schema', () => {
  it('validates a valid project fixture', () => {
    const data = loadFixture('valid-project.json');
    const result = Project.safeParse(data);
    expect(result.success).toBe(true);
  });

  it('rejects missing required fields', () => {
    const data = loadFixture('invalid-project-missing-fields.json');
    const result = Project.safeParse(data);
    expect(result.success).toBe(false);
    if (!result.success) {
      // Should catch missing definitionOfDone, empty stages/tasks
      expect(result.error.issues.length).toBeGreaterThan(0);
    }
  });

  it('rejects duplicate task IDs', () => {
    const data = loadFixture('invalid-project-duplicate-ids.json');
    const result = Project.safeParse(data);
    expect(result.success).toBe(false);
    if (!result.success) {
      const messages = result.error.issues.map((i) => i.message).join(' ');
      expect(messages).toContain('Duplicate task IDs');
    }
  });

  it('rejects cyclic dependencies', () => {
    const data = loadFixture('invalid-project-cyclic-deps.json');
    const result = Project.safeParse(data);
    expect(result.success).toBe(false);
    if (!result.success) {
      const messages = result.error.issues.map((i) => i.message).join(' ');
      expect(messages).toContain('Dependency cycle detected');
    }
  });
});

describe('Plan validation', () => {
  const makeTask = (id: string, deps: string[] = []): Record<string, unknown> => ({
    id,
    stageId: 'stage_1',
    title: `Task ${id}`,
    description: 'Description',
    dependencies: deps,
    estimatedEffortMinutes: 30,
    submissionType: 'text',
    acceptanceCriteria: ['Do it'],
    evaluationRubric: {
      dimensions: [
        { criterion: 'Done', weight: 1.0, description: 'Is it done', passThreshold: 0.6 },
      ],
      passScore: 0.7,
      scoringRange: [0, 1],
    },
    status: 'available',
    submission: null,
    evaluation: null,
  });

  const basePlan: Record<string, unknown> = {
    schemaVersion: CURRENT_SCHEMA_VERSION,
    id: 'plan_test',
    goal: 'Test goal',
    normalizedGoal: 'Test goal',
    category: 'general_planning',
    definitionOfDone: 'Tests pass',
    stages: [{ id: 'stage_1', title: 'Stage 1', description: '', order: 0 }],
    status: 'draft',
    createdAt: '2026-07-16T10:30:00Z',
    updatedAt: '2026-07-16T10:30:00Z',
    completedAt: null,
  };

  it('rejects a plan with no tasks having zero dependencies', () => {
    const plan = {
      ...basePlan,
      tasks: [makeTask('task_1', ['task_2']), makeTask('task_2', ['task_1'])],
    };
    const result = Plan.safeParse(plan);
    expect(result.success).toBe(false);
    if (!result.success) {
      const messages = result.error.issues.map((i) => i.message).join(' ');
      // Both cycle and no-available-task errors
      expect(messages).toContain('Dependency cycle detected');
    }
  });

  it('accepts a valid linear plan', () => {
    const plan = {
      ...basePlan,
      tasks: [
        makeTask('task_1', []),
        makeTask('task_2', ['task_1']),
        makeTask('task_3', ['task_2']),
      ],
    };
    const result = Plan.safeParse(plan);
    expect(result.success).toBe(true);
  });

  it('rejects missing dependency reference', () => {
    const plan = {
      ...basePlan,
      tasks: [makeTask('task_1', ['nonexistent_task'])],
    };
    const result = Plan.safeParse(plan);
    expect(result.success).toBe(false);
    if (!result.success) {
      const messages = result.error.issues.map((i) => i.message).join(' ');
      expect(messages).toContain('Every dependency must reference an existing task');
    }
  });

  it('rejects self-dependency', () => {
    const plan = {
      ...basePlan,
      tasks: [makeTask('task_1', ['task_1'])],
    };
    const result = Plan.safeParse(plan);
    expect(result.success).toBe(false);
    if (!result.success) {
      const messages = result.error.issues.map((i) => i.message).join(' ');
      expect(messages).toContain('A task cannot depend on itself');
    }
  });

  it('rejects invalid rubric weights that do not sum to 1.0', () => {
    const task = makeTask('task_1');
    (task.evaluationRubric as Record<string, unknown>).dimensions = [
      { criterion: 'A', weight: 0.3, description: 'A', passThreshold: 0.6 },
      { criterion: 'B', weight: 0.3, description: 'B', passThreshold: 0.6 },
    ];
    const plan = { ...basePlan, tasks: [task] };
    const result = Plan.safeParse(plan);
    expect(result.success).toBe(false);
    if (!result.success) {
      const messages = result.error.issues.map((i) => i.message).join(' ');
      expect(messages).toContain('Rubric dimension weights must sum to 1.0');
    }
  });

  it('rejects empty definition of done', () => {
    const plan = {
      ...basePlan,
      definitionOfDone: '',
      tasks: [makeTask('task_1')],
    };
    const result = Plan.safeParse(plan);
    expect(result.success).toBe(false);
  });

  it('rejects invalid schema version', () => {
    const plan = {
      ...basePlan,
      schemaVersion: 99,
      tasks: [makeTask('task_1')],
    };
    const result = Plan.safeParse(plan);
    expect(result.success).toBe(false);
  });
});

describe('Task validation', () => {
  it('rejects invalid enum value for status', () => {
    const result = Task.safeParse({
      id: 'task_1',
      stageId: 'stage_1',
      title: 'Test',
      description: 'Test',
      dependencies: [],
      estimatedEffortMinutes: 30,
      submissionType: 'text',
      acceptanceCriteria: ['Done'],
      evaluationRubric: {
        dimensions: [
          { criterion: 'Done', weight: 1.0, description: 'Done', passThreshold: 0.6 },
        ],
        passScore: 0.7,
        scoringRange: [0, 1],
      },
      status: 'nonexistent_status',
      submission: null,
      evaluation: null,
    });
    expect(result.success).toBe(false);
  });

  it('rejects estimated effort over max', () => {
    const result = Task.safeParse({
      id: 'task_1',
      stageId: 'stage_1',
      title: 'Test',
      description: 'Test',
      dependencies: [],
      estimatedEffortMinutes: 999,
      submissionType: 'text',
      acceptanceCriteria: ['Done'],
      evaluationRubric: {
        dimensions: [
          { criterion: 'Done', weight: 1.0, description: 'Done', passThreshold: 0.6 },
        ],
        passScore: 0.7,
        scoringRange: [0, 1],
      },
      status: 'available',
      submission: null,
      evaluation: null,
    });
    expect(result.success).toBe(false);
  });
});

describe('detectSchemaVersion', () => {
  it('returns CURRENT_SCHEMA_VERSION for a valid project', () => {
    const data = loadFixture('valid-project.json') as Record<string, unknown>;
    expect(detectSchemaVersion(data)).toBe(CURRENT_SCHEMA_VERSION);
  });

  it('returns 0 for unversioned data', () => {
    expect(detectSchemaVersion({ foo: 'bar' })).toBe(0);
  });

  it('returns 0 for empty object', () => {
    expect(detectSchemaVersion({})).toBe(0);
  });
});
