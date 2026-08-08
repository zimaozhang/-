export default function CosmicBackground() {
  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden" aria-hidden="true">
      {/* Deep space gradients */}
      <div className="absolute inset-0 bg-[#050817]" />
      <div className="absolute inset-0 bg-gradient-to-b from-[#0a0d24] via-transparent to-[#030512]" />

      {/* Central violet nebula */}
      <div className="absolute left-1/2 top-[12%] h-[500px] w-[700px] -translate-x-1/2 rounded-full bg-[radial-gradient(ellipse,rgba(117,105,255,0.12)_0%,transparent_65%)]" />
      <div className="absolute left-1/2 top-[18%] h-[300px] w-[500px] -translate-x-1/2 rounded-full bg-[radial-gradient(ellipse,rgba(96,124,255,0.08)_0%,transparent_60%)]" />

      {/* Sparse stars */}
      <svg className="absolute inset-0 h-full w-full opacity-40" viewBox="0 0 1440 900" fill="none">
        <circle cx="120" cy="80" r="1.2" fill="white" opacity="0.6" />
        <circle cx="340" cy="45" r="0.8" fill="white" opacity="0.4" />
        <circle cx="680" cy="120" r="1" fill="white" opacity="0.3" />
        <circle cx="1020" cy="60" r="1.4" fill="white" opacity="0.5" />
        <circle cx="1300" cy="100" r="0.9" fill="white" opacity="0.35" />
        <circle cx="80" cy="350" r="0.7" fill="white" opacity="0.3" />
        <circle cx="1380" cy="280" r="1.1" fill="white" opacity="0.4" />
        <circle cx="200" cy="600" r="0.8" fill="white" opacity="0.25" />
        <circle cx="1250" cy="550" r="1" fill="white" opacity="0.3" />
        <circle cx="580" cy="720" r="0.7" fill="white" opacity="0.2" />
        <circle cx="900" cy="780" r="1.2" fill="white" opacity="0.25" />
        <circle cx="430" cy="500" r="0.6" fill="white" opacity="0.2" />
        <circle cx="1100" cy="400" r="0.9" fill="white" opacity="0.3" />
        <circle cx="70" cy="780" r="0.8" fill="white" opacity="0.2" />
      </svg>

      {/* Left wave lines */}
      <svg className="absolute left-0 top-[15%] h-[600px] w-[280px] opacity-[0.09]" viewBox="0 0 280 600" fill="none">
        <path d="M-40 100 Q80 200 60 350 T40 600" stroke="#7569ff" strokeWidth="0.8" />
        <path d="M-20 80 Q100 180 80 330 T60 580" stroke="#607cff" strokeWidth="0.6" />
        <path d="M0 120 Q60 220 40 370 T20 620" stroke="#7569ff" strokeWidth="0.5" />
        <path d="M-60 160 Q40 260 20 410 T0 560" stroke="#8b82ff" strokeWidth="0.7" />
      </svg>

      {/* Right arc lines */}
      <svg className="absolute right-0 top-[8%] h-[700px] w-[320px] opacity-[0.08]" viewBox="0 0 320 700" fill="none">
        <path d="M360 50 Q240 180 200 350 T240 700" stroke="#7569ff" strokeWidth="0.9" />
        <path d="M340 80 Q220 200 180 370 T220 680" stroke="#607cff" strokeWidth="0.6" />
        <path d="M350 100 Q260 220 220 380 T260 660" stroke="#8b82ff" strokeWidth="0.5" />
        <path d="M370 30 Q250 150 210 320 T250 720" stroke="#7569ff" strokeWidth="0.7" />
        <circle cx="240" cy="350" r="18" stroke="#7569ff" strokeWidth="0.4" strokeDasharray="2 6" opacity="0.5" />
        <circle cx="240" cy="350" r="32" stroke="#607cff" strokeWidth="0.3" strokeDasharray="1 8" opacity="0.3" />
      </svg>

      {/* Subtle grid */}
      <div
        className="absolute inset-0 opacity-[0.015]"
        style={{
          backgroundImage: 'linear-gradient(rgba(117,105,255,0.3) 1px, transparent 1px), linear-gradient(90deg, rgba(117,105,255,0.3) 1px, transparent 1px)',
          backgroundSize: '64px 64px',
        }}
      />

      {/* Vignette */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_40%,rgba(3,5,18,0.6)_100%)]" />
    </div>
  );
}
