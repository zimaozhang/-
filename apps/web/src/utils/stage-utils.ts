/** Pure stage derivation utilities — no React, no IndexedDB, deterministic. */

import type { Plan, Task } from '@doneai/contracts/local/project-schema';

export type StageStatus = 'passed' | 'active' | 'partial' | 'locked' | 'revision' | 'empty';

export interface StageInfo {
  id: string;
  index: number;
  title: string;
  description: string;
  order: number;
  tasks: Task[];
  status: StageStatus;
  passedCount: number;
  totalCount: number;
  effortMinutes: number;
}

export function deriveStageInfos(plan: Plan): StageInfo[] {
  return plan.stages.map((stage, i) => {
    const tasks = plan.tasks.filter((t) => t.stageId === stage.id);
    const passedCount = tasks.filter((t) => t.status === 'passed').length;
    const totalCount = tasks.length;
    const effortMinutes = tasks.reduce((s, t) => s + t.estimatedEffortMinutes, 0);

    let status: StageStatus;
    if (totalCount === 0) {
      status = 'empty';
    } else if (tasks.some((t) => t.status === 'revise')) {
      status = 'revision';
    } else if (tasks.every((t) => t.status === 'passed')) {
      status = 'passed';
    } else if (
      tasks.some((t) => t.status === 'in_progress' || t.status === 'available' || t.status === 'submitted')
    ) {
      const isCurrentStage = plan.stages.findIndex(
        (s) => s.id === stage.id
      ) === findCurrentStageIndex(plan);
      status = isCurrentStage ? 'active' : 'partial';
    } else if (tasks.every((t) => t.status === 'locked')) {
      status = 'locked';
    } else {
      status = 'partial';
    }

    return {
      id: stage.id,
      index: i,
      title: stage.title,
      description: stage.description ?? '',
      order: stage.order,
      tasks,
      status,
      passedCount,
      totalCount,
      effortMinutes,
    };
  });
}

export function findCurrentStageIndex(plan: Plan): number {
  let bestIdx = 0;
  const priority: Record<string, number> = { in_progress: 0, revise: 1, submitted: 2, available: 3 };
  let bestPriority = 99;

  for (let i = 0; i < plan.stages.length; i++) {
    const tasks = plan.tasks.filter((t) => t.stageId === plan.stages[i]!.id);
    for (const t of tasks) {
      const p = priority[t.status] ?? 99;
      if (p < bestPriority) {
        bestPriority = p;
        bestIdx = i;
      }
    }
  }
  return bestIdx;
}

export interface StageEdge {
  source: string;
  target: string;
  hasPassedTarget: boolean;
}

export function deriveStageEdges(plan: Plan): StageEdge[] {
  const taskMap = new Map(plan.tasks.map((t) => [t.id, t]));
  const dedup = new Set<string>();
  const edges: StageEdge[] = [];

  for (const task of plan.tasks) {
    for (const depId of task.dependencies) {
      const dep = taskMap.get(depId);
      if (!dep || dep.stageId === task.stageId) continue;
      const key = `${dep.stageId}->${task.stageId}`;
      if (dedup.has(key)) continue;
      dedup.add(key);
      edges.push({
        source: dep.stageId,
        target: task.stageId,
        hasPassedTarget: dep.status === 'passed',
      });
    }
  }
  return edges;
}
