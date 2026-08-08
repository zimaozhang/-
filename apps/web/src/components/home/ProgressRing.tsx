interface Props { pct: number; size?: number }

export default function ProgressRing({ pct, size = 56 }: Props) {
  const clamped = Math.max(0, Math.min(100, pct));
  const r = (size - 6) / 2;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - clamped / 100);

  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="progressbar" aria-valuenow={clamped} aria-valuemin={0} aria-valuemax={100} aria-label={`${clamped}% complete`}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(130,120,255,0.12)" strokeWidth="3" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#7569ff" strokeWidth="3" strokeDasharray={circ} strokeDashoffset={offset} strokeLinecap="round" transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-[11px] font-semibold tabular-nums text-[#f5f4ff]">{clamped}%</span>
    </div>
  );
}
