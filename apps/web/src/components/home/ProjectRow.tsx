import Link from 'next/link';
import ProgressRing from './ProgressRing';
import type { Project } from '@doneai/contracts/local/project-schema';

const STATUS_LABELS: Record<string, string> = {
  draft: 'Draft', planning: 'Planning', in_progress: 'In Progress', completed: 'Completed', abandoned: 'Archived',
};

interface Props { project: Project; onDelete: (id: string) => void }

export default function ProjectRow({ project, onDelete }: Props) {
  const p = project.plan;
  const passed = p.tasks.filter((t) => t.status === 'passed').length;
  const total = p.tasks.length;
  const pct = total > 0 ? Math.round((passed / total) * 100) : 0;

  return (
    <div className="group relative flex items-center gap-4 rounded-[11px] border border-[rgba(130,120,255,0.2)] bg-[rgba(18,21,50,0.68)] px-4 py-3 transition-all hover:border-[rgba(145,132,255,0.4)] hover:shadow-[0_2px_16px_rgba(117,105,255,0.06)]">
      <Link href={`/project/${project.id}`} className="flex min-w-0 flex-1 items-center gap-4 focus:outline-none focus-visible:ring-1 focus-visible:ring-[#aaa2ff]/40 rounded-lg">
        <ProgressRing pct={pct} size={52} />
        <div className="min-w-0">
          <p className="truncate text-[15px] font-medium text-[#f5f4ff]">{p.goal}</p>
          <p className="mt-0.5 text-[12px] text-[#a6a9bd]">
            {pct}% complete · {total} task{total !== 1 ? 's' : ''}{p.status ? ` · ${STATUS_LABELS[p.status] ?? p.status}` : ''}
          </p>
        </div>
      </Link>
      <button
        onClick={(e) => { e.preventDefault(); e.stopPropagation(); onDelete(project.id); }}
        className="shrink-0 rounded-lg px-3 py-1.5 text-[12px] text-[#ff6777] opacity-0 transition-all hover:bg-[rgba(255,103,119,0.08)] group-hover:opacity-100 focus:opacity-100 focus:outline-none focus:ring-1 focus:ring-[#ff6777]/30"
        aria-label={`Delete project: ${p.goal}`}
      >
        Delete
      </button>
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#a6a9bd" strokeWidth="2" strokeLinecap="round" className="shrink-0 opacity-40 group-hover:opacity-70"><path d="M9 18l6-6-6-6"/></svg>
    </div>
  );
}
