'use client';

import { useState, useMemo, useCallback } from 'react';
import type { Project } from '@doneai/contracts/local/project-schema';
import ProjectCard from './ProjectCard';
import ProjectViewControls from './ProjectViewControls';
import EmptyProjects from './EmptyProjects';
import ProjectSkeleton from './ProjectSkeleton';

interface Props {
  projects: Project[];
  loading: boolean;
  onDelete: (id: string) => void;
}

export default function ProjectDashboard({ projects, loading, onDelete }: Props) {
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [sortBy, setSortBy] = useState('updated');

  const sorted = useMemo(() => {
    const arr = [...projects];
    switch (sortBy) {
      case 'created': arr.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()); break;
      case 'name': arr.sort((a, b) => a.plan.goal.localeCompare(b.plan.goal, 'zh')); break;
      case 'progress': {
        const pct = (p: Project) => p.plan.tasks.length > 0 ? p.plan.tasks.filter((t) => t.status === 'passed').length / p.plan.tasks.length : 0;
        arr.sort((a, b) => pct(b) - pct(a));
        break;
      }
      default: arr.sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()); break;
    }
    return arr;
  }, [projects, sortBy]);

  if (loading) return <ProjectSkeleton />;

  return (
    <section className="mx-auto max-w-[1400px] px-6 pb-16 md:px-10 md:pb-24">
      <div className="mb-6 flex items-center justify-between">
        <h2 className="text-xl font-bold text-[#161b1f]">我的项目</h2>
        <ProjectViewControls viewMode={viewMode} setViewMode={setViewMode} sortBy={sortBy} setSortBy={setSortBy} />
      </div>

      {sorted.length === 0 ? (
        <EmptyProjects />
      ) : viewMode === 'grid' ? (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {sorted.map((p) => (
            <ProjectCard key={p.id} project={p} onDelete={onDelete} />
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {sorted.map((p) => {
            const passed = p.plan.tasks.filter((t) => t.status === 'passed').length;
            const total = p.plan.tasks.length;
            const pct = total > 0 ? Math.round((passed / total) * 100) : 0;
            return (
              <div
                key={p.id}
                className="group flex items-center gap-4 rounded-xl border border-[#e5e9e7] bg-white px-5 py-3.5 shadow-[0_1px_8px_rgba(0,0,0,0.02)] transition-all hover:bg-gray-50/50"
              >
                <a href={`/project/${p.id}`} className="flex min-w-0 flex-1 items-center gap-4 focus:outline-none">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2L2 7l10 5 10-5-10-5z"/></svg>
                  </div>
                  <span className="truncate text-sm font-medium text-[#161b1f]">{p.plan.goal}</span>
                  <span className="shrink-0 text-xs tabular-nums text-[#9ba3a9]">{pct}%</span>
                  <span className="hidden shrink-0 text-xs text-[#9ba3a9] sm:inline">{total} 个任务</span>
                  <span className="hidden shrink-0 text-xs text-[#9ba3a9] lg:inline">
                    {new Date(p.updatedAt).toLocaleDateString('zh-CN')}
                  </span>
                </a>
                <button
                  onClick={() => onDelete(p.id)}
                  className="shrink-0 rounded-lg p-1.5 text-gray-400 opacity-0 transition-all hover:bg-red-50 hover:text-red-500 group-hover:opacity-100 focus:opacity-100"
                  aria-label="删除"
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2m3 0v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6h14"/></svg>
                </button>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
