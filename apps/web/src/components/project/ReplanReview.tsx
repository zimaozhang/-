'use client';

import React from 'react';

interface ProposalData {
  summary?: string;
  retained_tasks?: Array<{ task_id: string; title: string; passed: boolean }>;
  modified_tasks?: Array<{ task_id: string; original_title: string; new_title: string; changes_summary: string }>;
  added_tasks?: Array<{ task_id: string; title: string; stage_id: string; reason: string }>;
  removed_tasks?: Array<{ task_id: string; title: string; reason: string }>;
  dependency_changes?: Array<{ task_id: string; added_dependencies: string[]; removed_dependencies: string[] }>;
}

interface Props {
  proposal: Record<string, unknown> | null;
  onApply: () => void;
  onReject: () => void;
}

function ChangeBadge({ label, color }: { label: string; color: string }) {
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${color}`}>
      {label}
    </span>
  );
}

export default function ReplanReview({ proposal, onApply, onReject }: Props) {
  if (!proposal) return null;

  const p = (proposal.proposal ?? proposal) as ProposalData;

  const hasRetained = (p.retained_tasks?.length ?? 0) > 0;
  const hasModified = (p.modified_tasks?.length ?? 0) > 0;
  const hasAdded = (p.added_tasks?.length ?? 0) > 0;
  const hasRemoved = (p.removed_tasks?.length ?? 0) > 0;
  const hasDepChanges = (p.dependency_changes?.length ?? 0) > 0;

  const noChanges = !hasModified && !hasAdded && !hasRemoved && !hasDepChanges;

  return (
    <div className="space-y-4">
      {p.summary && (
        <p className="rounded-lg bg-aurora-500/10 px-4 py-3 text-sm text-aurora-200">{p.summary}</p>
      )}

      {noChanges && (
        <p className="text-sm text-gray-400">No structural changes proposed. The plan remains as-is.</p>
      )}

      {/* Retained */}
      {hasRetained && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase text-green-400">
            <ChangeBadge label="Unchanged" color="bg-green-500/20 text-green-300" /> {p.retained_tasks!.length} tasks
          </h4>
          <div className="space-y-1">
            {p.retained_tasks!.slice(0, 5).map((t) => (
              <div key={t.task_id} className="flex items-center gap-2 rounded bg-white/5 px-3 py-1.5 text-xs text-gray-400">
                <span className="text-green-400">✓</span> {t.title}
                {t.passed && <span className="ml-auto text-xs text-green-500">passed</span>}
              </div>
            ))}
            {(p.retained_tasks?.length ?? 0) > 5 && (
              <p className="text-xs text-gray-500 pl-5">...and {(p.retained_tasks!.length - 5)} more</p>
            )}
          </div>
        </div>
      )}

      {/* Modified */}
      {hasModified && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase text-yellow-400">
            <ChangeBadge label="Changed" color="bg-yellow-500/20 text-yellow-300" /> {p.modified_tasks!.length} tasks
          </h4>
          <div className="space-y-2">
            {p.modified_tasks!.map((t) => (
              <div key={t.task_id} className="rounded border border-yellow-500/20 bg-yellow-500/5 px-3 py-2 text-xs">
                <div className="flex items-center gap-2 text-gray-400">
                  <span className="line-through">{t.original_title}</span>
                  <span>→</span>
                  <span className="text-yellow-200">{t.new_title}</span>
                </div>
                <p className="mt-1 text-gray-500">{t.changes_summary}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Added */}
      {hasAdded && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase text-blue-400">
            <ChangeBadge label="Added" color="bg-blue-500/20 text-blue-300" /> {p.added_tasks!.length} tasks
          </h4>
          <div className="space-y-2">
            {p.added_tasks!.map((t) => (
              <div key={t.task_id} className="rounded border border-blue-500/20 bg-blue-500/5 px-3 py-2 text-xs">
                <p className="font-medium text-blue-200">{t.title}</p>
                <p className="mt-1 text-gray-500">{t.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Removed */}
      {hasRemoved && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase text-red-400">
            <ChangeBadge label="Removed" color="bg-red-500/20 text-red-300" /> {p.removed_tasks!.length} tasks
          </h4>
          <div className="space-y-1">
            {p.removed_tasks!.map((t) => (
              <div key={t.task_id} className="flex items-center gap-2 rounded bg-red-500/5 px-3 py-1.5 text-xs text-red-300">
                <span>✗</span> {t.title}
                <span className="ml-auto text-xs text-gray-500">{t.reason}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Dependency changes */}
      {hasDepChanges && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase text-purple-400">
            <ChangeBadge label="Dependencies" color="bg-purple-500/20 text-purple-300" /> Updated
          </h4>
          <div className="rounded bg-white/5 px-3 py-2 text-xs text-gray-400">
            {p.dependency_changes!.length} task{p.dependency_changes!.length !== 1 ? 's have' : ' has'} updated dependencies.
          </div>
        </div>
      )}

      <div className="flex gap-3 pt-2">
        <button
          onClick={onApply}
          className="flex-1 rounded-lg bg-aurora-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-aurora-500 focus:outline-none focus:ring-2 focus:ring-aurora-500/50"
        >
          Apply Changes
        </button>
        <button
          onClick={onReject}
          className="flex-1 rounded-lg border border-white/10 px-4 py-2.5 text-sm text-gray-400 hover:text-white hover:bg-white/5 focus:outline-none focus:ring-2 focus:ring-white/20"
        >
          Keep Current Plan
        </button>
      </div>
    </div>
  );
}
