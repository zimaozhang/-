import { describe, it, expect } from 'vitest';
import { buildContextBundle, buildSpecContext } from '../spec';
import type { ProductSpec, Task } from '@doneai/contracts/local/project-schema';

const spec: ProductSpec = {
  problemStatement: 'An app that auto-categorizes expenses with AI.',
  targetUsers: ['Busy professionals'],
  coreUserFlows: ['Add an expense and see its category'],
  features: [
    {
      name: 'Auto-categorize',
      priority: 'must',
      description: 'Categorize each expense automatically.',
      acceptanceCriteria: ['Categorization accuracy above 90%'],
    },
  ],
  dataModel: [
    {
      name: 'Expense',
      fields: [
        { name: 'id', type: 'string', description: 'Unique id' },
        { name: 'amount', type: 'number', description: 'Amount in cents' },
      ],
      relationships: ['Category'],
    },
  ],
  apiContract: [{ method: 'POST', path: '/api/expenses', description: 'Create an expense', request: null, response: null }],
  techStack: {
    languages: ['TypeScript'],
    frontend: 'Next.js',
    backend: 'FastAPI',
    database: 'PostgreSQL',
    rationale: 'Fast to ship, well supported.',
  },
  nonGoals: ['Multi-currency support', 'Mobile apps'],
  mvpScope: 'Web app with one account.',
};

const task: Task = {
  id: 'task_1',
  stageId: 'stage_1',
  title: 'Implement expense ingestion',
  description: 'Create the endpoint that accepts a new expense.',
  dependencies: [],
  estimatedEffortMinutes: 60,
  submissionType: 'code',
  acceptanceCriteria: ['POST /api/expenses returns 201', 'Expense is persisted'],
  evaluationRubric: {
    dimensions: [{ criterion: 'Correctness', weight: 1.0, description: 'Does it work', passThreshold: 0.6 }],
    passScore: 0.7,
    scoringRange: [0, 1],
  },
  status: 'available',
  submission: null,
  evaluation: null,
};

describe('buildSpecContext', () => {
  it('renders problem statement, features, data model, and non-goals', () => {
    const out = buildSpecContext(spec);
    expect(out).toContain('An app that auto-categorizes expenses');
    expect(out).toContain('Auto-categorize');
    expect(out).toContain('Expense');
    expect(out).toContain('Multi-currency support');
    expect(out).toContain('FastAPI');
  });
});

describe('buildContextBundle', () => {
  it('includes the spec slice, task, acceptance criteria, and fresh-session instruction', () => {
    const out = buildContextBundle(spec, task);
    expect(out).toContain('Product spec');
    expect(out).toContain('An app that auto-categorizes expenses');
    expect(out).toContain('Implement expense ingestion');
    expect(out).toContain('POST /api/expenses returns 201');
    expect(out).toContain('new session');
  });

  it('does not leak other tasks', () => {
    const out = buildContextBundle(spec, task);
    expect(out).not.toContain('task_2');
  });

  it('renders a usable bundle without a spec', () => {
    const out = buildContextBundle(undefined, task);
    expect(out).toContain('Implement expense ingestion');
    expect(out).toContain('Acceptance criteria');
    expect(out).not.toContain('Product spec');
  });
});
