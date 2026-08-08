const features = [
  {
    title: 'Plan',
    desc: 'AI breaks your goal into actionable steps with clear dependencies.',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <circle cx="12" cy="12" r="3"/><path d="M12 2v4m0 12v4M2 12h4m12 0h4"/><path d="M6.3 6.3l2.8 2.8m5.6 5.6 2.8 2.8M6.3 17.7l2.8-2.8m5.6-5.6 2.8-2.8"/>
      </svg>
    ),
  },
  {
    title: 'Execute',
    desc: 'Focus on one task at a time. Submit work in text, code, or links.',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <path d="M5 12l4 4L19 6"/><circle cx="12" cy="12" r="10"/>
      </svg>
    ),
  },
  {
    title: 'Improve',
    desc: 'Use rubric-based evaluation to refine your work and keep progressing.',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <path d="M3 17l6-6 4 4 8-8"/><path d="M17 7h4v4"/>
      </svg>
    ),
  },
];

export default function FeatureCards() {
  return (
    <div className="mx-auto mt-8 grid max-w-[1040px] gap-4 px-6 md:grid-cols-3">
      {features.map((f) => (
        <div
          key={f.title}
          className="group relative rounded-xl border border-[rgba(130,120,255,0.2)] bg-[rgba(18,21,50,0.68)] p-5 shadow-[0_2px_16px_rgba(0,0,0,0.2),inset_0_1px_0_rgba(170,162,255,0.04)] transition-all hover:border-[rgba(145,132,255,0.4)] hover:shadow-[0_4px_24px_rgba(117,105,255,0.1)]"
        >
          <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl border border-[rgba(130,120,255,0.15)] bg-[rgba(117,105,255,0.08)] text-[#aaa2ff]">
            {f.icon}
          </div>
          <h3 className="mb-1 text-[20px] font-semibold text-[#f5f4ff]">{f.title}</h3>
          <p className="text-[15px] leading-relaxed text-[#a6a9bd]">{f.desc}</p>
        </div>
      ))}
    </div>
  );
}
