/** Evaluation API. */

import { apiRequest } from './client';
import type { paths } from '@doneai/contracts/generated/api';

type EvaluationResponse = paths['/api/v1/evaluations']['post']['responses']['200']['content']['application/json'];

export async function submitEvaluation(
  taskId: string,
  submission: { type: string; content?: string; url?: string; items?: { label: string; completed: boolean }[] },
): Promise<EvaluationResponse> {
  return apiRequest<EvaluationResponse>('POST', '/api/v1/evaluations', {
    body: { task_id: taskId, submission },
    timeoutMs: 15000,
  });
}
