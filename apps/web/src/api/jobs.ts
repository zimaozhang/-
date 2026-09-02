/** Job status and result polling API. */

import { apiRequest } from './client';
import type { paths } from '@doneai/contracts/generated/api';

type PlanResultResponse = paths['/api/v1/jobs/{job_id}/result']['get']['responses']['200']['content']['application/json'];

export async function getJobResult(jobId: string): Promise<PlanResultResponse | null> {
  try {
    return await apiRequest<PlanResultResponse>('GET', `/api/v1/jobs/${jobId}/result`, { timeoutMs: 5000 });
  } catch (err) {
    // 409 = not ready, 404 = unknown
    return null;
  }
}

/** Resume a paused plan job with the user's answer to a clarification question. */
export async function answerPlanJob(jobId: string, answer: string): Promise<void> {
  await apiRequest('POST', `/api/v1/jobs/${jobId}/answer`, {
    body: { answer },
    timeoutMs: 10000,
  });
}
