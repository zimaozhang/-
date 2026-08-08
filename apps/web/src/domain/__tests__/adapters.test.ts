import { describe, it, expect } from 'vitest';
import { adaptPlanResult } from '../adapters';

const sampleResult = {
  job_id: 'test-job',
  status: 'completed',
  plan: {
    id: 'plan_test',
    normalized_goal: {
      original: 'Learn Rust',
      normalized: 'Learn Rust programming',
      category: 'programming' as const,
      detected_unsupported: false,
    },
    definition_of_done: { statement: 'Working CLI tool' },
    stages: [
      { id: 'stage_1', title: 'Setup', description: 'Get ready', order: 0 },
    ],
    tasks: [
      {
        id: 'task_1',
        stage_id: 'stage_1',
        title: 'Install Rust',
        description: 'Install toolchain',
        dependencies: [],
        estimated_effort_minutes: 30,
        submission_type: 'checklist',
        acceptance_criteria: ['Rust installed'],
        evaluation_rubric: {
          dimensions: [{ criterion: 'Done', weight: 1.0, description: 'Is it done' }],
          pass_score: 0.7,
          scoring_range: [0, 1],
        },
        status: 'available',
      },
    ],
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    status: 'draft',
  },
};

describe('adaptPlanResult', () => {
  it('converts API plan result to local Project', () => {
    const project = adaptPlanResult(sampleResult, 'my-project');
    expect(project.id).toBe('my-project');
    expect(project.plan.schemaVersion).toBe(1);
    expect(project.plan.stages).toHaveLength(1);
    expect(project.plan.tasks).toHaveLength(1);
    expect(project.plan.tasks[0]!.status).toBe('available');
    expect(project.plan.tasks[0]!.evaluationRubric.passScore).toBe(0.7);
  });

  it('preserves task dependencies', () => {
    const result = JSON.parse(JSON.stringify(sampleResult));
    result.plan.tasks.push({
      id: 'task_2',
      stage_id: 'stage_1',
      title: 'Learn basics',
      description: 'Read the book',
      dependencies: ['task_1'],
      estimated_effort_minutes: 120,
      submission_type: 'text',
      acceptance_criteria: ['Can explain ownership'],
      evaluation_rubric: {
        dimensions: [{ criterion: 'C', weight: 1.0, description: 'D' }],
        pass_score: 0.7,
        scoring_range: [0, 1],
      },
      status: 'locked',
    });
    const project = adaptPlanResult(result, 'my-project');
    expect(project.plan.tasks).toHaveLength(2);
    expect(project.plan.tasks[1]!.dependencies).toEqual(['task_1']);
  });
});
