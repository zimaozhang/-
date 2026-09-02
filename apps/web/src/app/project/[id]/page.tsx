'use client';

import { useEffect, useState, useCallback } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import dynamic from 'next/dynamic';
import { indexedDBRepository } from '@/storage/indexeddb';
import { useProjectStore } from '@/stores/project-store';
import { requestReplan } from '@/api/replans';
import CosmicBackground from '@/components/home/CosmicBackground';
import TaskListView from '@/components/project/TaskListView';
import SpecView from '@/components/project/SpecView';
import ReplanReview from '@/components/project/ReplanReview';
import DeleteDialog from '@/components/home/DeleteDialog';
import type { Project, Task } from '@doneai/contracts/local/project-schema';

const TaskMap = dynamic(() => import('@/components/project/TaskMap'), { ssr: false });

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [project, setProject] = useState<Project | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<'map' | 'list' | 'spec'>('map');
  const [replanOpen, setReplanOpen] = useState(false);
  const [replanLoading, setReplanLoading] = useState(false);
  const [replanResult, setReplanResult] = useState<unknown>(null);
  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const { removeProject, updateProject } = useProjectStore();

  const currentTaskId = useCallback((p: Project) => {
    const tasks = p.plan.tasks;
    return tasks.find((t: Task) => t.status === 'in_progress')?.id
      ?? tasks.find((t: Task) => t.status === 'revise')?.id
      ?? tasks.find((t: Task) => t.status === 'available')?.id
      ?? null;
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const p = await indexedDBRepository.get(params.id);
        if (p) setProject(p);
        else setError('Project not found.');
      } catch { setError('Failed to load project.'); }
      finally { setLoading(false); }
    })();
  }, [params.id]);

  const handleDelete = async () => {
    if (!project) return;
    try {
      await indexedDBRepository.delete(project.id);
      removeProject(project.id);
      router.push('/');
    } catch { setError('Delete failed.'); }
  };

  const handleReplan = async (reason: string, description?: string) => {
    if (!project) return;
    setReplanLoading(true);
    try {
      const result = await requestReplan(project.plan.id, reason, description);
      setReplanResult(result);
    } catch { setError('Replan request failed.'); }
    finally { setReplanLoading(false); }
  };

  const handleApplyReplan = async () => {
    if (!project || !replanResult) return;
    const proposal = (replanResult as Record<string, unknown>).proposal as Record<string, unknown> | undefined;
    if (!proposal) return;
    const updated = structuredClone(project);
    const removedIds = ((proposal.removed_tasks as Array<{ task_id: string }>) ?? []).map((r) => r.task_id);
    updated.plan.tasks = updated.plan.tasks.filter((t) => !removedIds.includes(t.id));
    const depChanges = (proposal.dependency_changes as Array<{ task_id: string; added_dependencies: string[]; removed_dependencies: string[] }>) ?? [];
    for (const dc of depChanges) {
      const t = updated.plan.tasks.find((x) => x.id === dc.task_id);
      if (t) {
        const deps = new Set(t.dependencies);
        for (const d of dc.removed_dependencies) deps.delete(d);
        for (const d of dc.added_dependencies) deps.add(d);
        t.dependencies = [...deps];
      }
    }
    const passedIds = new Set(updated.plan.tasks.filter((t) => t.status === 'passed').map((t) => t.id));
    for (const t of updated.plan.tasks) {
      if (t.status === 'locked' && t.dependencies.every((d) => passedIds.has(d))) t.status = 'available';
    }
    updated.plan.updatedAt = new Date().toISOString();
    updated.updatedAt = new Date().toISOString();
    await indexedDBRepository.update(updated);
    updateProject(updated);
    setProject(updated);
    setReplanOpen(false);
    setReplanResult(null);
  };

  // ── Loading state ──
  if (loading) {
    return (
      <div className="relative flex min-h-[100dvh] items-center justify-center bg-[#040615]">
        <CosmicBackground />
        <div className="relative z-10 space-y-6 w-full max-w-5xl px-6">
          <div className="animate-pulse rounded-2xl border border-[rgba(110,98,182,0.15)] bg-[rgba(12,15,39,0.6)] p-8"><div className="h-8 w-1/2 rounded bg-[rgba(110,98,182,0.08)]" /><div className="mt-3 h-4 w-2/3 rounded bg-[rgba(110,98,182,0.05)]" /></div>
          <div className="animate-pulse rounded-2xl border border-[rgba(110,98,182,0.12)] bg-[rgba(12,15,39,0.4)]" style={{ height: 500 }} />
        </div>
      </div>
    );
  }

  // ── Error / missing state ──
  if (error || !project) {
    return (
      <div className="relative flex min-h-[100dvh] items-center justify-center bg-[#040615]">
        <CosmicBackground />
        <div className="relative z-10 mx-auto max-w-md rounded-2xl border border-[rgba(110,98,182,0.2)] bg-[rgba(12,15,39,0.8)] p-10 text-center">
          <p className="text-[#ff6777]">{error || 'Project not found'}</p>
          <Link href="/" className="mt-4 inline-block text-[#aaa2ff] underline">← Home</Link>
        </div>
      </div>
    );
  }

  const p = project.plan;
  const passedTasks = p.tasks.filter((t) => t.status === 'passed').length;
  const totalTasks = p.tasks.length;
  const pct = Math.round((passedTasks / Math.max(1, totalTasks)) * 100);
  const cid = currentTaskId(project);

  return (
    <div className="relative min-h-[100dvh] bg-[#040615] text-[#f4f2ff]">
      <CosmicBackground />

      <div className="relative z-10 mx-auto w-full max-w-[1480px] px-6 py-5">
        {/* ── Toolbar ── */}
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <Link href="/" className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-[15px] font-medium text-[#9ea0b6] transition-colors hover:text-[#f4f2ff] focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/30">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
            Home
          </Link>
          <div className="flex items-center gap-3">
            <button onClick={() => setReplanOpen(true)} className="flex items-center gap-2 rounded-lg border border-[rgba(110,98,182,0.3)] bg-[rgba(19,20,52,0.7)] px-4 py-2.5 text-[14px] font-medium text-[#f4f2ff] transition-all hover:border-[rgba(158,113,255,0.5)] hover:bg-[rgba(25,26,62,0.8)] focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/30">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M4 21v-7m0-4V3m8 18v-9m0-4V3m8 18v-5m0-4V3M1 14h6m2-6h6m2 8h6"/></svg>
              Adjust Plan
            </button>
            <button onClick={() => setDeleteConfirm(true)} className="flex items-center gap-2 rounded-lg border border-[rgba(255,95,112,0.3)] bg-[rgba(19,20,52,0.7)] px-4 py-2.5 text-[14px] font-medium text-[#ff6777] transition-all hover:border-[rgba(255,95,112,0.5)] hover:bg-[rgba(25,10,15,0.8)] focus:outline-none focus:ring-2 focus:ring-[#ff6777]/30">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2m3 0v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6h14"/></svg>
              Delete Project
            </button>
          </div>
        </div>

        {/* ── Summary panel ── */}
        <div className="mb-5 grid gap-5 rounded-[18px] border border-[rgba(112,102,188,0.22)] p-6 shadow-[0_22px_60px_rgba(0,0,0,0.28),inset_0_1px_rgba(255,255,255,0.025)] md:grid-cols-[120px_minmax(0,1fr)] md:p-8" style={{ background: 'linear-gradient(145deg, rgba(18,19,48,0.88), rgba(7,9,28,0.92))' }}>
          {/* Project visual */}
          <div className="mx-auto flex h-[100px] w-[100px] shrink-0 items-center justify-center rounded-3xl border border-[rgba(141,102,255,0.25)] bg-[rgba(141,102,255,0.06)] shadow-[0_0_32px_rgba(141,102,255,0.12)] md:mx-0">
            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#aaa2ff" strokeWidth="1.5" strokeLinecap="round">
              <path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/>
            </svg>
          </div>

          <div className="min-w-0">
            <h1 className="text-[clamp(1.6rem,2.5vw,2rem)] font-bold leading-tight text-[#f7f5ff]">{p.goal}</h1>
            {p.normalizedGoal && p.normalizedGoal !== p.goal && (
              <p className="mt-1 line-clamp-2 text-[14px] text-[#9ea0b6]">{p.normalizedGoal}</p>
            )}

            {/* Progress */}
            <div className="mt-5">
              <div className="flex items-center justify-between text-[13px]">
                <span className="font-medium text-[#9ea0b6]">Progress</span>
                <span className="tabular-nums text-[#f4f2ff]">{passedTasks}/{totalTasks} tasks · {pct}%</span>
              </div>
              <div className="mt-2 h-2.5 w-full rounded-full bg-[rgba(110,98,182,0.12)]" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
                <div className="h-full rounded-full bg-gradient-to-r from-[#8d66ff] via-[#d45eff] to-[#6386ff] shadow-[0_0_8px_rgba(141,102,255,0.3)] transition-all duration-500" style={{ width: `${pct}%` }} />
              </div>
            </div>

            {/* DoD + view toggle */}
            <div className="mt-4 flex flex-wrap items-end justify-between gap-3">
              <p className="min-w-0 max-w-[600px] text-[13px] text-[#9ea0b6]">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-[#787990]">Definition of done</span>
                <br />{p.definitionOfDone}
              </p>
              <div className="flex shrink-0 rounded-lg border border-[rgba(110,98,182,0.2)] bg-[rgba(19,20,52,0.6)] p-0.5">
                <button onClick={() => setViewMode('map')} className={`rounded-md px-3 py-1.5 text-[12px] font-medium transition-colors ${viewMode === 'map' ? 'bg-[rgba(141,102,255,0.3)] text-[#f4f2ff]' : 'text-[#9ea0b6] hover:text-[#f4f2ff]'}`} aria-pressed={viewMode === 'map'}>Map</button>
                <button onClick={() => setViewMode('list')} className={`rounded-md px-3 py-1.5 text-[12px] font-medium transition-colors ${viewMode === 'list' ? 'bg-[rgba(141,102,255,0.3)] text-[#f4f2ff]' : 'text-[#9ea0b6] hover:text-[#f4f2ff]'}`} aria-pressed={viewMode === 'list'}>List</button>
                <button onClick={() => setViewMode('spec')} className={`rounded-md px-3 py-1.5 text-[12px] font-medium transition-colors ${viewMode === 'spec' ? 'bg-[rgba(141,102,255,0.3)] text-[#f4f2ff]' : 'text-[#9ea0b6] hover:text-[#f4f2ff]'}`} aria-pressed={viewMode === 'spec'}>Spec</button>
              </div>
            </div>
          </div>
        </div>

        {/* ── Task galaxy map / list / spec ── */}
        {viewMode === 'map' ? (
          <div className="mb-5">
            <TaskMap plan={p} onTaskClick={(tid) => router.push(`/project/${params.id}/today?task=${tid}`)} currentTaskId={cid} />
          </div>
        ) : viewMode === 'list' ? (
          <div className="mb-5 rounded-[18px] border border-[rgba(102,91,177,0.2)] bg-[rgba(12,15,39,0.7)] p-6">
            <TaskListView plan={p} onTaskClick={(tid) => router.push(`/project/${params.id}/today?task=${tid}`)} currentTaskId={cid} />
          </div>
        ) : (
          <SpecView spec={project.plan.productSpec} />
        )}

        {/* ── Today CTA ── */}
        <div className="text-center">
          {cid ? (
            <Link
              href={`/project/${params.id}/today`}
              className="inline-flex w-[300px] items-center justify-center gap-2 rounded-[12px] border border-[rgba(158,113,255,0.5)] bg-[rgba(141,102,255,0.08)] px-6 py-4 text-[16px] font-semibold text-[#f4f2ff] shadow-[0_0_20px_rgba(141,102,255,0.1)] transition-all hover:border-[rgba(158,113,255,0.8)] hover:bg-[rgba(141,102,255,0.14)] hover:shadow-[0_0_30px_rgba(141,102,255,0.18)] focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/40"
            >
              ✦ Go to Today&apos;s Task →
            </Link>
          ) : pct >= 100 ? (
            <p className="text-[#4ade80]">Project completed ✓</p>
          ) : (
            <p className="text-[#f2a061]">No task is currently available. <button onClick={() => setReplanOpen(true)} className="underline text-[#aaa2ff]">Adjust Plan</button></p>
          )}
        </div>
      </div>

      {/* ── Replan dialog ── */}
      {replanOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={() => { if (!replanResult) setReplanOpen(false); }} role="dialog" aria-modal="true" aria-label="Adjust plan">
          <div className="mx-4 max-h-[80vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-[rgba(148,128,255,0.4)] bg-[rgba(10,12,38,0.95)] p-6 shadow-[0_20px_60px_rgba(0,0,0,0.5)]" onClick={(e) => e.stopPropagation()}>
            <h2 className="mb-4 text-lg font-bold text-[#f5f4ff]">Adjust Your Plan</h2>
            {!replanResult ? (
              <div className="space-y-3">
                {[
                  { reason: 'user_requested', label: 'I have less time available', desc: 'Reduce effort estimates for future tasks' },
                  { reason: 'user_requested', label: 'Make the plan easier', desc: 'Simplify remaining tasks' },
                  { reason: 'scope_changed', label: 'Replace or skip a future task', desc: 'Remove or change upcoming work' },
                ].map((opt) => (
                  <button key={opt.label} onClick={() => handleReplan(opt.reason, opt.label)} disabled={replanLoading}
                    className="w-full rounded-xl border border-[rgba(130,120,255,0.15)] bg-[rgba(18,21,50,0.6)] px-4 py-3 text-left text-[14px] transition-colors hover:bg-[rgba(25,28,66,0.8)] disabled:opacity-50">
                    <div className="font-medium text-[#f5f4ff]">{opt.label}</div>
                    <div className="text-[12px] text-[#a6a9bd]">{opt.desc}</div>
                  </button>
                ))}
                <button onClick={() => setReplanOpen(false)} className="w-full text-center text-[13px] text-[#a6a9bd] underline">Keep current plan</button>
              </div>
            ) : (
              <ReplanReview proposal={replanResult as Record<string, unknown>} onApply={handleApplyReplan} onReject={() => { setReplanResult(null); setReplanOpen(false); }} />
            )}
            {replanLoading && <p className="mt-4 text-center text-[13px] text-[#a6a9bd]">Generating proposal...</p>}
          </div>
        </div>
      )}

      {/* ── Delete dialog ── */}
      {deleteConfirm && (
        <DeleteDialog title={project.plan.goal} onConfirm={handleDelete} onCancel={() => setDeleteConfirm(false)} />
      )}
    </div>
  );
}
