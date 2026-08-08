'use client';

export default function HeroVisual() {
  return (
    <div className="relative flex h-[420px] w-full items-center justify-center" aria-hidden="true">
      {/* Ambient background glow */}
      <div className="absolute inset-0 bg-gradient-to-br from-emerald-100/40 via-transparent to-sky-100/30" />

      {/* Circuit-like SVG background */}
      <svg className="absolute inset-0 h-full w-full opacity-[0.07]" viewBox="0 0 600 420" fill="none">
        <path d="M80 300 L200 300 L250 250 L350 250" stroke="#15513e" strokeWidth="1.5" />
        <path d="M300 200 L300 150 L400 150 L400 100" stroke="#15513e" strokeWidth="1.5" />
        <path d="M150 180 L150 120 L250 120" stroke="#15513e" strokeWidth="1.5" />
        <path d="M400 300 L450 300 L500 250" stroke="#15513e" strokeWidth="1" />
        <path d="M500 150 L500 200 L450 250" stroke="#15513e" strokeWidth="1" />
        <circle cx="200" cy="300" r="3" fill="#15513e" />
        <circle cx="350" cy="250" r="3" fill="#15513e" />
        <circle cx="250" cy="120" r="3" fill="#15513e" />
        <circle cx="400" cy="150" r="3" fill="#15513e" />
        <circle cx="400" cy="100" r="2.5" fill="#15513e" />
        <circle cx="500" cy="150" r="2.5" fill="#15513e" />
        <circle cx="450" cy="300" r="2.5" fill="#15513e" />
        <circle cx="150" cy="180" r="2.5" fill="#15513e" />
      </svg>

      {/* Layered glass cards */}
      {/* Back layer left */}
      <div className="absolute left-[15%] top-[18%] h-[180px] w-[240px] rounded-2xl border border-emerald-100/50 bg-white/40 backdrop-blur-sm shadow-[0_8px_40px_rgba(0,0,0,0.04)]" />
      {/* Back layer right */}
      <div className="absolute right-[10%] top-[12%] h-[200px] w-[220px] rounded-2xl border border-sky-100/60 bg-white/30 backdrop-blur-sm shadow-[0_8px_40px_rgba(0,0,0,0.03)]" />

      {/* Middle card — small */}
      <div className="absolute left-[22%] top-[35%] z-10 h-[130px] w-[200px] rounded-2xl border border-emerald-200/60 bg-white/70 backdrop-blur-md shadow-[0_12px_50px_rgba(16,63,48,0.06)]">
        <div className="flex h-full flex-col justify-between p-4">
          <div className="h-3 w-3/4 rounded-full bg-emerald-100" />
          <div className="space-y-2">
            <div className="h-2 w-full rounded bg-gray-100" />
            <div className="h-2 w-2/3 rounded bg-gray-100" />
          </div>
          <div className="flex gap-2">
            <div className="h-1.5 w-8 rounded-full bg-emerald-200" />
            <div className="h-1.5 w-12 rounded-full bg-gray-100" />
          </div>
        </div>
      </div>

      {/* Center platform — dark green main card */}
      <div className="absolute z-20 h-[220px] w-[260px] rounded-3xl bg-gradient-to-br from-emerald-800 via-[#15513e] to-emerald-950 shadow-[0_20px_70px_rgba(16,63,48,0.2),0_0_0_1px_rgba(255,255,255,0.1)_inset]">
        {/* Glow ring */}
        <div className="absolute inset-1 rounded-[22px] border border-emerald-400/30" />
        <div className="flex h-full flex-col items-center justify-center gap-3 p-6">
          {/* DoneAI logo */}
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white/15 ring-1 ring-white/20">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 2L2 7l10 5 10-5-10-5z" /><path d="M2 17l10 5 10-5" /><path d="M2 12l10 5 10-5" />
            </svg>
          </div>
          {/* Task preview lines */}
          <div className="w-full space-y-1.5">
            <div className="flex items-center gap-2">
              <div className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              <div className="h-1.5 flex-1 rounded-full bg-white/20" />
              <div className="h-1 rounded-full bg-white/10 w-8" />
            </div>
            <div className="flex items-center gap-2">
              <div className="h-1.5 w-1.5 rounded-full bg-emerald-400/40" />
              <div className="h-1.5 w-3/4 rounded-full bg-white/10" />
            </div>
            <div className="flex items-center gap-2">
              <div className="h-1.5 w-1.5 rounded-full bg-white/20" />
              <div className="h-1.5 w-1/2 rounded-full bg-white/10" />
            </div>
          </div>
        </div>
      </div>

      {/* Floating node dots */}
      <div className="absolute left-[50%] top-[10%] h-2.5 w-2.5 rounded-full bg-emerald-400 shadow-[0_0_12px_rgba(52,211,153,0.4)]" />
      <div className="absolute right-[22%] top-[58%] h-2 w-2 rounded-full bg-emerald-400/60 shadow-[0_0_8px_rgba(52,211,153,0.2)]" />
      <div className="absolute left-[12%] bottom-[25%] h-3 w-3 rounded-full border border-emerald-300 bg-white shadow-[0_0_16px_rgba(52,211,153,0.15)]" />
      <div className="absolute right-[30%] top-[30%] h-1.5 w-1.5 rounded-full bg-sky-400/60" />
      <div className="absolute left-[35%] bottom-[15%] h-2 w-2 rounded-full border border-emerald-200 bg-white/80" />
    </div>
  );
}
