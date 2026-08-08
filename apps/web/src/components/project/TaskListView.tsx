'use client';

import React from 'react';
import type { Plan } from '@doneai/contracts/local/project-schema';

const STATUS_LABELS: Record<string, string> = {
  locked: 'Locked',
  available: 'Available',
  in_progress: 'In Progress',
  submitted: 'Submitted',
  revise: 'Needs Revision',
  passed: 'Passed',
  skipped: 'Removed',
};

const STATUS_ICONS: Record<string, string> = {
  locked: '🔒',
  available: '○',
  in_progress: '▶',
  submitted: '⏳',
  revise: '↩',
  passed: '✓',
  skipped: '✗',
};

interface TaskListViewProps {
  plan: Plan;
  onTaskClick: (taskId: string) => void;
  currentTaskId: string | null;
}

export default function TaskListView({ plan, onTaskClick, currentTaskId }: TaskListViewProps) {
  return (
    <div className="space-y-4" role="list" aria-label="Task list grouped by stage">
      {plan.stages.map((stage) => {
        const stageTasks = plan.tasks.filter((t) => t.stageId === stage.id);
        const done = stageTasks.filter((t) => t.status === 'passed').length;
        return (
          <div key={stage.id} className="glass-card p-4" role="listitem">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-gray-300">{stage.title}</h3>
              <span className="text-xs text-gray-500">
                {done}/{stageTasks.length} done
              </span>
            </div>
            <div className="space-y-1">
              {stageTasks.map((task) => {
                const isCurrent = task.id === currentTaskId;
                const style = {
                  passed: 'border-l-2 border-green-500 bg-green-500/5',
                  available: 'border-l-2 border-aurora-400 bg-aurora-500/10',
                  in_progress: 'border-l-2 border-aurora-400 bg-aurora-500/10',
                  submitted: 'border-l-2 border-yellow-400 bg-yellow-500/10',
                  revise: 'border-l-2 border-orange-400 bg-orange-500/10',
                  locked: 'border-l-2 border-transparent bg-white/5',
                  skipped: 'border-l-2 border-transparent bg-white/5 opacity-50',
                }[task.status] ?? 'border-l-2 border-transparent';

                return (
                  <button
                    key={task.id}
                    onClick={() => onTaskClick(task.id)}
                    className={`flex w-full items-center gap-3 rounded-r-lg px-3 py-2 text-left text-sm transition-colors hover:bg-white/5 ${style} ${isCurrent ? 'ring-1 ring-aurora-500/30' : ''}`}
                    aria-label={`${task.title} — ${STATUS_LABELS[task.status] ?? task.status}${isCurrent ? ', current task' : ''}`}
                  >
                    <span className="text-xs" aria-hidden="true">{STATUS_ICONS[task.status] ?? '●'}</span>
                    <span className="flex-1">{task.title}</span>
                    <span className="text-xs text-gray-500">
                      {task.dependencies.length > 0 && `${task.dependencies.length} dep${task.dependencies.length > 1 ? 's' : ''} · `}
                      {task.estimatedEffortMinutes}m
                    </span>
                    <span className={`text-xs ${task.status === 'passed' ? 'text-green-400' : task.status === 'revise' ? 'text-orange-400' : 'text-gray-500'}`}>
                      {STATUS_LABELS[task.status] ?? task.status}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
}
