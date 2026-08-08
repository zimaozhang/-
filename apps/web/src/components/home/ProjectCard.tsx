import Link from 'next/link';
import type { Project } from '@doneai/contracts/local/project-schema';

const STATUS_LABELS: Record<string, string> = {
  draft: '草稿', planning: '规划中', in_progress: '进行中', completed: '已完成', abandoned: '已归档',
};

const STATUS_COLORS: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-600', planning: 'bg-emerald-50 text-emerald-700',
  in_progress: 'bg-sky-50 text-sky-700', completed: 'bg-emerald-100 text-emerald-800',
  abandoned: 'bg-gray-100 text-gray-500',
};

function relativeTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return '刚刚';
  if (mins < 60) return `${mins} 分钟前`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs} 小时前`;
  const days = Math.floor(hrs / 24);
  if (days < 30) return `${days} 天前`;
  return new Date(iso).toLocaleDateString('zh-CN');
}

interface Props {
  project: Project;
  onDelete: (id: string) => void;
}

export default function ProjectCard({ project, onDelete }: Props) {
  const p = project.plan;
  const passed = p.tasks.filter((t) => t.status === 'passed').length;
  const total = p.tasks.length;
  const pct = total > 0 ? Math.round((passed / total) * 100) : 0;
  const status = p.status ?? 'draft';

  return (
    <div className="group relative overflow-hidden rounded-2xl border border-[#e5e9e7] bg-white shadow-[0_2px_16px_rgba(0,0,0,0.03)] transition-all hover:-translate-y-0.5 hover:shadow-[0_4px_24px_rgba(0,0,0,0.06)]">
      <Link href={`/project/${project.id}`} className="block p-5 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-emerald-500/30 rounded-2xl">
        <div className="flex items-start gap-3">
          {/* Category icon */}
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/></svg>
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2">
              <h3 className="truncate text-[15px] font-semibold text-[#161b1f]">{p.goal}</h3>
              {/* Overflow delete button — stops navigation */}
              <button
                onClick={(e) => { e.preventDefault(); e.stopPropagation(); onDelete(project.id); }}
                className="shrink-0 rounded-lg p-1.5 text-gray-400 opacity-0 transition-all hover:bg-red-50 hover:text-red-500 group-hover:opacity-100 focus:opacity-100 focus:outline-none focus:ring-2 focus:ring-red-300"
                aria-label="删除项目"
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2m3 0v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6h14"/></svg>
              </button>
            </div>
            <p className="mt-0.5 text-xs text-[#9ba3a9]">{relativeTime(project.updatedAt)}</p>
            {p.normalizedGoal && p.normalizedGoal !== p.goal && (
              <p className="mt-1.5 line-clamp-1 text-[13px] text-[#9ba3a9]">{p.normalizedGoal}</p>
            )}
          </div>
        </div>

        {/* Progress bar */}
        <div className="mt-4 flex items-center gap-3">
          <span className="text-xs font-semibold tabular-nums text-[#687076]">{pct}%</span>
          <div className="h-1.5 flex-1 rounded-full bg-gray-100">
            <div className="h-full rounded-full bg-emerald-600 transition-all" style={{ width: `${pct}%` }} />
          </div>
          <span className="text-xs tabular-nums text-[#9ba3a9]">{total} 个任务</span>
        </div>

        {/* Stage chips */}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {p.stages.slice(0, 5).map((s, i) => {
            const stageTasks = p.tasks.filter((t) => t.stageId === s.id);
            const done = stageTasks.filter((t) => t.status === 'passed').length;
            const allDone = done === stageTasks.length && stageTasks.length > 0;
            return (
              <span key={s.id} className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${allDone ? 'bg-emerald-50 text-emerald-700' : 'bg-gray-100 text-gray-500'}`}>
                {allDone && <span className="h-1 w-1 rounded-full bg-emerald-500" />}
                P{i + 1}
              </span>
            );
          })}
          {p.stages.length > 5 && <span className="text-[11px] text-[#9ba3a9]">+{p.stages.length - 5}</span>}
        </div>

        {/* Status badge */}
        <div className="mt-3 flex items-center justify-between">
          <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-medium ${STATUS_COLORS[status] ?? STATUS_COLORS.draft}`}>
            {STATUS_LABELS[status] ?? status}
          </span>
        </div>
      </Link>
    </div>
  );
}
