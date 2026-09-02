/**
 * IndexedDB-local project persistence schemas.
 *
 * These Zod schemas validate durable browser-local project data.
 * They are NOT API contracts — see src/generated/api.ts for HTTP types.
 *
 * Local schemas may import generated enum/scalar types when useful,
 * but must not couple IndexedDB migrations to transient HTTP response shapes.
 */

import { z } from 'zod';

// ── Schema versioning ────────────────────────────────────────

export const CURRENT_SCHEMA_VERSION = 1;

export const SchemaVersion = z.literal(CURRENT_SCHEMA_VERSION);
export type SchemaVersion = z.infer<typeof SchemaVersion>;

// ── Enums (local, not API-coupled) ───────────────────────────

export const TaskStatus = z.enum([
  'locked',
  'available',
  'in_progress',
  'submitted',
  'passed',
  'revise',
  'skipped',
]);
export type TaskStatus = z.infer<typeof TaskStatus>;

export const SubmissionType = z.enum(['text', 'markdown', 'code', 'url', 'checklist']);
export type SubmissionType = z.infer<typeof SubmissionType>;

export const GoalCategory = z.enum([
  'learning',
  'writing',
  'content_creation',
  'programming',
  'personal_digital_project',
  'general_planning',
  'vibe_coding',
]);
export type GoalCategory = z.infer<typeof GoalCategory>;

export const ProjectStatus = z.enum(['draft', 'planning', 'in_progress', 'completed', 'abandoned']);
export type ProjectStatus = z.infer<typeof ProjectStatus>;

// ── Evaluation rubric ────────────────────────────────────────

export const RubricDimension = z.object({
  criterion: z.string().min(1),
  weight: z.number().gt(0).lte(1),
  description: z.string().min(1),
  passThreshold: z.number().min(0).max(1).default(0.6),
});
export type RubricDimension = z.infer<typeof RubricDimension>;

export const EvaluationRubric = z
  .object({
    dimensions: z.array(RubricDimension).min(1),
    passScore: z.number().min(0).max(1),
    scoringRange: z.tuple([z.number(), z.number()]).default([0, 1] as [number, number]),
  })
  .refine(
    (r) => {
      const total = r.dimensions.reduce((sum, d) => sum + d.weight, 0);
      return Math.abs(total - 1.0) < 0.001;
    },
    { message: 'Rubric dimension weights must sum to 1.0' }
  )
  .refine(
    (r) => {
      const [lo, hi] = r.scoringRange;
      return lo < hi && r.passScore >= lo && r.passScore <= hi;
    },
    { message: 'Pass score must be within scoring range' }
  );
export type EvaluationRubric = z.infer<typeof EvaluationRubric>;

// ── Task ─────────────────────────────────────────────────────

export const Task = z.object({
  id: z.string().min(1),
  stageId: z.string().min(1),
  title: z.string().min(1),
  description: z.string(),
  dependencies: z.array(z.string()),
  estimatedEffortMinutes: z.number().int().positive().max(480),
  submissionType: SubmissionType,
  acceptanceCriteria: z.array(z.string().min(1)).min(1),
  evaluationRubric: EvaluationRubric,
  status: TaskStatus,
  submission: z.string().nullable(),
  evaluation: z
    .object({
      verdict: z.enum(['pass', 'revise', 'skip']),
      overallScore: z.number().min(0).max(1),
      dimensions: z.array(
        z.object({
          criterion: z.string(),
          score: z.number().min(0).max(1),
          weight: z.number().gt(0).lte(1),
          feedback: z.string(),
        })
      ),
      strengths: z.array(z.string()),
      issues: z.array(
        z.object({
          severity: z.enum(['blocker', 'major', 'minor', 'suggestion']),
          description: z.string(),
          suggestion: z.string().nullable(),
        })
      ),
      revisionInstructions: z.string().nullable(),
      nextAction: z.string(),
      confidence: z.number().min(0).max(1),
      evaluatedAt: z.string(),
    })
    .nullable(),
});
export type Task = z.infer<typeof Task>;

// ── Stage ────────────────────────────────────────────────────

export const Stage = z.object({
  id: z.string().min(1),
  title: z.string().min(1),
  description: z.string().default(''),
  order: z.number().int().nonnegative(),
});
export type Stage = z.infer<typeof Stage>;

// ── Product spec (vibe coding) ───────────────────────────────

export const ProductFeature = z.object({
  name: z.string().min(1),
  priority: z.string().min(1),
  description: z.string().min(1),
  acceptanceCriteria: z.array(z.string()).default([]),
});
export type ProductFeature = z.infer<typeof ProductFeature>;

export const DataField = z.object({
  name: z.string().min(1),
  type: z.string().min(1),
  description: z.string().default(''),
});
export type DataField = z.infer<typeof DataField>;

export const DataEntity = z.object({
  name: z.string().min(1),
  fields: z.array(DataField).min(1),
  relationships: z.array(z.string()).default([]),
});
export type DataEntity = z.infer<typeof DataEntity>;

export const ApiEndpoint = z.object({
  method: z.string().min(1),
  path: z.string().min(1),
  description: z.string().min(1),
  request: z.string().nullable().default(null),
  response: z.string().nullable().default(null),
});
export type ApiEndpoint = z.infer<typeof ApiEndpoint>;

export const TechStack = z.object({
  languages: z.array(z.string()).default([]),
  frontend: z.string().nullable().default(null),
  backend: z.string().nullable().default(null),
  database: z.string().nullable().default(null),
  rationale: z.string().default(''),
});
export type TechStack = z.infer<typeof TechStack>;

export const ProductSpec = z.object({
  problemStatement: z.string().min(1),
  targetUsers: z.array(z.string()).default([]),
  coreUserFlows: z.array(z.string()).default([]),
  features: z.array(ProductFeature).default([]),
  dataModel: z.array(DataEntity).default([]),
  apiContract: z.array(ApiEndpoint).default([]),
  techStack: TechStack.nullable().default(null),
  nonGoals: z.array(z.string()).default([]),
  mvpScope: z.string().default(''),
});
export type ProductSpec = z.infer<typeof ProductSpec>;

// ── Plan ─────────────────────────────────────────────────────

export const Plan = z
  .object({
    schemaVersion: SchemaVersion,
    id: z.string().min(1),
    goal: z.string().min(1),
    normalizedGoal: z.string().min(1),
    category: GoalCategory,
    definitionOfDone: z.string().min(1),
    stages: z.array(Stage).min(1),
    tasks: z.array(Task).min(1),
    status: ProjectStatus,
    createdAt: z.string().datetime({ offset: true }).or(z.string().regex(/^\d{4}-\d{2}-\d{2}T/)),
    updatedAt: z.string().datetime({ offset: true }).or(z.string().regex(/^\d{4}-\d{2}-\d{2}T/)),
    completedAt: z.string().nullable(),
    productSpec: ProductSpec.optional(),
  })
  .refine(
    (plan) => {
      const stageIds = plan.stages.map((s) => s.id);
      return new Set(stageIds).size === stageIds.length;
    },
    { message: 'Duplicate stage IDs' }
  )
  .refine(
    (plan) => {
      const taskIds = plan.tasks.map((t) => t.id);
      return new Set(taskIds).size === taskIds.length;
    },
    { message: 'Duplicate task IDs' }
  )
  .refine(
    (plan) => {
      const stageIds = new Set(plan.stages.map((s) => s.id));
      return plan.tasks.every((t) => stageIds.has(t.stageId));
    },
    { message: 'Every task must reference an existing stage' }
  )
  .refine(
    (plan) => {
      const taskIds = new Set(plan.tasks.map((t) => t.id));
      return plan.tasks.every((t) =>
        t.dependencies.every((depId) => taskIds.has(depId))
      );
    },
    { message: 'Every dependency must reference an existing task' }
  )
  .refine(
    (plan) => {
      return plan.tasks.every((t) => !t.dependencies.includes(t.id));
    },
    { message: 'A task cannot depend on itself' }
  )
  .refine(
    (plan) => {
      // Check for dependency cycles using Kahn's algorithm
      const taskIds = plan.tasks.map((t) => t.id);
      const deps: Record<string, Set<string>> = {};
      for (const t of plan.tasks) {
        deps[t.id] = new Set(t.dependencies);
      }
      const inDegree: Record<string, number> = {};
      for (const tid of taskIds) {
        inDegree[tid] = deps[tid]?.size ?? 0;
      }
      const queue = taskIds.filter((tid) => inDegree[tid] === 0);
      let visited = 0;
      while (queue.length > 0) {
        const node = queue.pop()!;
        visited++;
        for (const tid of taskIds) {
          if (deps[tid]?.has(node)) {
            inDegree[tid]!--;
            if (inDegree[tid] === 0) queue.push(tid);
          }
        }
      }
      return visited === taskIds.length;
    },
    { message: 'Dependency cycle detected' }
  )
  .refine(
    (plan) => {
      return plan.tasks.some((t) => t.dependencies.length === 0);
    },
    { message: 'At least one task must have no dependencies' }
  );
export type Plan = z.infer<typeof Plan>;

// ── Project ──────────────────────────────────────────────────

export const Project = z.object({
  id: z.string().min(1),
  plan: Plan,
  createdAt: z.string().datetime({ offset: true }).or(z.string().regex(/^\d{4}-\d{2}-\d{2}T/)),
  updatedAt: z.string().datetime({ offset: true }).or(z.string().regex(/^\d{4}-\d{2}-\d{2}T/)),
});
export type Project = z.infer<typeof Project>;

// ── Schema version migration helper ──────────────────────────

/**
 * Detect the schema version of persisted data.
 * Returns 0 for unversioned data, or the numeric version.
 */
export function detectSchemaVersion(data: Record<string, unknown>): number {
  if (data && typeof data === 'object' && 'schemaVersion' in data) {
    const v = (data as { schemaVersion: unknown }).schemaVersion;
    if (typeof v === 'number') return v;
  }
  // Check nested plan for version
  if (data && typeof data === 'object' && 'plan' in data) {
    const plan = data.plan as Record<string, unknown>;
    if (plan && typeof plan === 'object' && 'schemaVersion' in plan) {
      const v = plan.schemaVersion;
      if (typeof v === 'number') return v;
    }
  }
  return 0;
}
