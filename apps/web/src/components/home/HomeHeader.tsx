import Link from 'next/link';

export default function HomeHeader() {
  return (
    <header className="sticky top-0 z-50 border-b border-[#e5e9e7] bg-white/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-[1400px] items-center justify-between px-6 md:px-10">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-900">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 2L2 7l10 5 10-5-10-5z" /><path d="M2 17l10 5 10-5" /><path d="M2 12l10 5 10-5" />
            </svg>
          </div>
          <span className="text-lg font-bold tracking-tight text-[#161b1f]">DoneAI</span>
        </Link>
        <Link
          href="/privacy"
          className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm text-[#687076] transition-colors hover:bg-gray-100 hover:text-[#161b1f] focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
          隐私政策
        </Link>
      </div>
    </header>
  );
}
