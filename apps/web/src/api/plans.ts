/** Plan creation API. */

import { apiRequest } from './client';
import type { paths } from '@doneai/contracts/generated/api';

type CreatePlanResponse = paths['/api/v1/plans']['post']['responses']['202']['content']['application/json'];

export async function createPlan(goal: string): Promise<CreatePlanResponse> {
  return apiRequest<CreatePlanResponse>('POST', '/api/v1/plans', {
    body: { goal: { goal } },
  });
}
