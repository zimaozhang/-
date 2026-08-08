/** Replanning API. */

import { apiRequest } from './client';
import type { paths } from '@doneai/contracts/generated/api';

type ReplanResponse = paths['/api/v1/replans']['post']['responses']['200']['content']['application/json'];

export async function requestReplan(planId: string, reason: string, description?: string): Promise<ReplanResponse> {
  return apiRequest<ReplanResponse>('POST', '/api/v1/replans', {
    body: { plan_id: planId, reason, description },
    timeoutMs: 15000,
  });
}
