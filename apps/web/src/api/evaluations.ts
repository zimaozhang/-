/** Evaluation API. */

import { apiRequest } from './client';
import type { paths } from '@doneai/contracts/generated/api';
import type { EvaluationRubric } from '@doneai/contracts/local/project-schema';

type EvaluationResponse = paths['/api/v1/evaluations']['post']['responses']['200']['content']['application/json'];

export interface SubmitEvaluationInput {
  taskId: string;
  submission: { type: string; content?: string; url?: string; items?: { label: string; completed: boolean }[] };
  /** What the task asked the user to produce (server is stateless). */
  taskDescription?: string;
  /** Verifiable acceptance criteria to judge against. */
  acceptanceCriteria?: string[];
  /** Scoring rubric; when present the result must match it. */
  rubric?: EvaluationRubric;
  /** Product/technical spec slice relevant to this task (vibe-coding). */
  specContext?: string;
}

export async function submitEvaluation(input: SubmitEvaluationInput): Promise<EvaluationResponse> {
  return apiRequest<EvaluationResponse>('POST', '/api/v1/evaluations', {
    body: {
      task_id: input.taskId,
      submission: input.submission,
      task_description: input.taskDescription ?? null,
      acceptance_criteria: input.acceptanceCriteria ?? [],
      rubric: input.rubric
        ? {
            dimensions: input.rubric.dimensions.map((d) => ({
              criterion: d.criterion,
              weight: d.weight,
              description: d.description,
              pass_threshold: d.passThreshold,
            })),
            pass_score: input.rubric.passScore,
            scoring_range: input.rubric.scoringRange,
          }
        : null,
      spec_context: input.specContext ?? null,
    },
    timeoutMs: 15000,
  });
}
