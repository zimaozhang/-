import Link from 'next/link';

export default function HeroSection() {
  return (
    <div className="flex flex-col items-center text-center">
      <h2 className="mx-auto mt-7 max-w-[740px] font-serif text-[clamp(2.7rem,5vw,4.2rem)] font-medium leading-[0.98] tracking-[-0.035em] text-[#f5f4ff]">
        Turn any goal into an<br />
        <span
          className="bg-gradient-to-r from-[#9e98ff] via-[#c1b9ff] to-[#8f9cff] bg-clip-text text-transparent"
        >
          executable plan.
        </span>
      </h2>
      <p className="mx-auto mt-5 max-w-[520px] text-[clamp(1rem,1.5vw,1.2rem)] leading-relaxed text-[#a6a9bd]">
        Complete one task at a time. Get AI-powered evaluation.
        <br />
        All without an account.
      </p>
      <Link
        href="/create"
        className="group relative mt-7 inline-flex h-[54px] min-w-[310px] max-w-[360px] items-center justify-center gap-2 rounded-[11px] bg-gradient-to-r from-[#7569ff] to-[#607cff] text-[15px] font-medium text-white shadow-[0_4px_24px_rgba(117,105,255,0.25),0_0_0_1px_rgba(170,162,255,0.2)_inset] transition-all hover:-translate-y-0.5 hover:shadow-[0_6px_32px_rgba(117,105,255,0.35)] active:translate-y-0 focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/50"
      >
        Start a project
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
      </Link>
    </div>
  );
}
