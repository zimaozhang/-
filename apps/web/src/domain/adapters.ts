/** Adapter: converts API plan result → browser-local Project. */

import type { paths } from '@doneai/contracts/generated/api';
import type { Project, Plan } from '@doneai/contracts/local/project-schema';

type PlanResultBody = paths['/api/v1/jobs/{job_id}/result']['get']['responses']['200']['content']['application/json'];

export function adaptPlanResult(result: PlanResultBody, projectId: string): Project {
  const now = new Date().toISOString();
  return {
    id: projectId,
    plan: {
      schemaVersion: 1,
      id: result.plan.id,
      goal: result.plan.normalized_goal?.original ?? '',
      normalizedGoal: result.plan.normalized_goal?.normalized ?? '',
      category: (result.plan.normalized_goal?.category ?? 'general_planning') as Plan['category'],
      definitionOfDone: result.plan.definition_of_done?.statement ?? '',
      stages: (result.plan.stages ?? []).map((s) => ({
        id: s.id,
        title: s.title,
        description: s.description ?? '',
        order: s.order,
      })),
      tasks: (result.plan.tasks ?? []).map((t) => ({
        id: t.id,
        stageId: t.stage_id,
        title: t.title,
        description: t.description,
        dependencies: t.dependencies ?? [],
        estimatedEffortMinutes: t.estimated_effort_minutes,
        submissionType: (t.submission_type ?? 'text') as Plan['tasks'][0]['submissionType'],
        acceptanceCriteria: t.acceptance_criteria ?? [],
        evaluationRubric: {
          dimensions: (t.evaluation_rubric?.dimensions ?? []).map((d) => ({
            criterion: d.criterion,
            weight: d.weight,
            description: d.description,
            passThreshold: d.pass_threshold ?? 0.6,
          })),
          passScore: t.evaluation_rubric?.pass_score ?? 0.7,
          scoringRange: (t.evaluation_rubric?.scoring_range ?? [0, 1]) as [number, number],
        },
        status: (t.status ?? 'locked') as Plan['tasks'][0]['status'],
        submission: null,
        evaluation: null,
      })),
      status: (result.plan.status ?? 'draft') as Plan['status'],
      createdAt: result.plan.created_at ?? now,
      updatedAt: result.plan.updated_at ?? now,
      completedAt: null,
      productSpec: result.plan.product_spec
        ? {
            problemStatement: result.plan.product_spec.problem_statement,
            targetUsers: result.plan.product_spec.target_users ?? [],
            coreUserFlows: result.plan.product_spec.core_user_flows ?? [],
            features: (result.plan.product_spec.features ?? []).map((f) => ({
              name: f.name,
              priority: f.priority,
              description: f.description,
              acceptanceCriteria: f.acceptance_criteria ?? [],
            })),
            dataModel: (result.plan.product_spec.data_model ?? []).map((e) => ({
              name: e.name,
              fields: (e.fields ?? []).map((f) => ({
                name: f.name,
                type: f.type,
                description: f.description ?? '',
              })),
              relationships: e.relationships ?? [],
            })),
            apiContract: (result.plan.product_spec.api_contract ?? []).map((a) => ({
              method: a.method,
              path: a.path,
              description: a.description,
              request: a.request ?? null,
              response: a.response ?? null,
            })),
            techStack: result.plan.product_spec.tech_stack
              ? {
                  languages: result.plan.product_spec.tech_stack.languages ?? [],
                  frontend: result.plan.product_spec.tech_stack.frontend ?? null,
                  backend: result.plan.product_spec.tech_stack.backend ?? null,
                  database: result.plan.product_spec.tech_stack.database ?? null,
                  rationale: result.plan.product_spec.tech_stack.rationale ?? '',
                }
              : null,
            nonGoals: result.plan.product_spec.non_goals ?? [],
            mvpScope: result.plan.product_spec.mvp_scope ?? '',
          }
        : undefined,
    },
    createdAt: now,
    updatedAt: now,
  };
}
