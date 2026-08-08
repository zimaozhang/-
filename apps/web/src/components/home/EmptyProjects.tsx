import Link from 'next/link';

export default function EmptyProjects() {
  return (
    <div className="flex flex-col items-center rounded-xl border border-dashed border-[rgba(130,120,255,0.2)] bg-[rgba(18,21,50,0.35)] py-14">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-[rgba(130,120,255,0.15)] bg-[rgba(117,105,255,0.06)] text-[#aaa2ff]">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
          <path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/>
        </svg>
      </div>
      <p className="mt-4 text-[15px] font-medium text-[#f5f4ff]">No projects yet</p>
      <p className="mt-1 text-[13px] text-[#a6a9bd]">Start with a goal you genuinely want to complete.</p>
      <Link
        href="/create"
        className="mt-5 inline-flex items-center gap-2 rounded-[10px] bg-gradient-to-r from-[#7569ff] to-[#607cff] px-5 py-2.5 text-[14px] font-medium text-white shadow-[0_2px_12px_rgba(117,105,255,0.2)] transition-all hover:-translate-y-0.5 focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/50"
      >
        Start your first project →
      </Link>
    </div>
  );
}
