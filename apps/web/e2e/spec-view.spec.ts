import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:3000';

/**
 * Seeds a Project (with a vibe-coding productSpec) directly into IndexedDB,
 * bypassing the backend so the Spec tab + copy-prompt UI can be verified
 * without any AI call. The backend is stateless and never reads this data.
 */
async function seedProject(page: import('@playwright/test').Page, id: string) {
  const project = {
    id,
    plan: {
      schemaVersion: 1,
      id: 'plan_test',
      goal: 'An app that auto-categorizes my expenses',
      normalizedGoal: 'Build an expense auto-categorization app',
      category: 'vibe_coding',
      definitionOfDone: 'A working web app that categorizes expenses.',
      stages: [{ id: 'stage_1', title: 'Foundations', description: '', order: 0 }],
      tasks: [
        {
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
        },
      ],
      status: 'in_progress',
      createdAt: '2026-01-01T00:00:00.000Z',
      updatedAt: '2026-01-01T00:00:00.000Z',
      completedAt: null,
      productSpec: {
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
            relationships: [],
          },
        ],
        apiContract: [{ method: 'POST', path: '/api/expenses', description: 'Create an expense', request: null, response: null }],
        techStack: {
          languages: ['TypeScript'],
          frontend: 'Next.js',
          backend: 'FastAPI',
          database: 'PostgreSQL',
          rationale: 'Fast to ship.',
        },
        nonGoals: ['Mobile apps', 'Multi-currency support'],
        mvpScope: 'Web app with one account.',
      },
    },
    createdAt: '2026-01-01T00:00:00.000Z',
    updatedAt: '2026-01-01T00:00:00.000Z',
  };

  await page.evaluate((p) => {
    return new Promise<void>((resolve, reject) => {
      const req = indexedDB.open('doneai_projects', 1);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains('projects')) db.createObjectStore('projects', { keyPath: 'id' });
      };
      req.onsuccess = () => {
        const db = req.result;
        const tx = db.transaction('projects', 'readwrite');
        tx.objectStore('projects').put(p);
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      };
      req.onerror = () => reject(req.error);
    });
  }, project);
}

test.describe('Spec view & copy prompt', () => {
  test('renders the spec tab and a copyable prompt for a vibe-coding project', async ({ page }) => {
    test.setTimeout(30000);

    // Establish the app origin and its empty IndexedDB (fresh context per test).
    await page.goto(BASE_URL);
    await seedProject(page, 'proj_spec');

    // Project page → Spec tab
    await page.goto(`${BASE_URL}/project/proj_spec`);
    await page.getByRole('button', { name: 'Spec' }).click();
    await expect(page.getByText('An app that auto-categorizes expenses with AI.')).toBeVisible();
    await expect(page.getByText('Auto-categorize', { exact: true })).toBeVisible();
    await expect(page.getByText('Mobile apps', { exact: true })).toBeVisible();

    // Today page → copy prompt block
    await page.goto(`${BASE_URL}/project/proj_spec/today`);
    await expect(page.getByRole('button', { name: /copy prompt/i })).toBeVisible();
    await expect(page.getByText(/acceptance criteria/i).first()).toBeVisible();
  });
});
