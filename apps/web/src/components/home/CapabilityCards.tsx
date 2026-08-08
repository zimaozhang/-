const cards = [
  {
    num: '01', title: 'Plan', subtitle: '规划',
    desc: 'AI 帮你拆解目标，生成清晰的执行路径、任务依赖和验收标准。',
    icon: <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><circle cx="12" cy="12" r="3"/><path d="M12 2v4m0 12v4M2 12h4m12 0h4"/><path d="M6.3 6.3l2.8 2.8m5.6 5.6 2.8 2.8M6.3 17.7l2.8-2.8m5.6-5.6 2.8-2.8"/></svg>,
  },
  {
    num: '02', title: 'Execute', subtitle: '执行',
    desc: '一次专注完成一个任务，保存成果，持续推进，不再停留在计划阶段。',
    icon: <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M5 12l4 4L19 6"/><circle cx="12" cy="12" r="10"/></svg>,
  },
  {
    num: '03', title: 'Improve', subtitle: '改进',
    desc: '根据验收反馈调整后续任务，让计划随着实际进展持续优化。',
    icon: <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M3 17l6-6 4 4 8-8"/><path d="M17 7h4v4"/></svg>,
  },
];

export default function CapabilityCards() {
  return (
    <section className="mx-auto max-w-[1400px] px-6 pb-20 md:px-10 md:pb-24">
      <div className="grid gap-5 md:grid-cols-3">
        {cards.map((c) => (
          <div
            key={c.num}
            className="group relative overflow-hidden rounded-2xl border border-emerald-100 bg-white p-6 shadow-[0_2px_16px_rgba(0,0,0,0.03)] transition-all hover:-translate-y-0.5 hover:shadow-[0_4px_24px_rgba(0,0,0,0.06)]"
          >
            <div className="pointer-events-none absolute -bottom-6 -right-6 h-24 w-24 rounded-full bg-gradient-to-tl from-emerald-100/50 to-transparent" />
            <div className="relative z-10 flex items-start gap-4">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                {c.icon}
              </div>
              <div>
                <div className="flex items-baseline gap-2">
                  <span className="text-xs font-semibold text-[#9ba3a9]">{c.num}</span>
                  <span className="text-sm font-bold text-emerald-700">{c.title}</span>
                  <span className="text-sm font-medium text-[#687076]">{c.subtitle}</span>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-[#687076]">{c.desc}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
