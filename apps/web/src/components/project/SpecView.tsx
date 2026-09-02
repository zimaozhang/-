'use client';

import type { ProductSpec } from '@doneai/contracts/local/project-schema';

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-[rgba(110,98,182,0.16)] bg-[rgba(15,18,44,0.5)] p-5">
      <h2 className="mb-3 text-[12px] font-semibold uppercase tracking-wider text-[#9ea0b6]">{title}</h2>
      <div className="space-y-2 text-[14px] leading-relaxed text-[#d6d4e6]">{children}</div>
    </section>
  );
}

function List({ items }: { items: string[] }) {
  if (items.length === 0) return <p className="text-[#787990]">—</p>;
  return (
    <ul className="space-y-1.5">
      {items.map((item, i) => (
        <li key={i} className="flex items-start gap-2">
          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#8d66ff]" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

export default function SpecView({ spec }: { spec: ProductSpec | undefined }) {
  if (!spec) {
    return (
      <div className="mb-5 rounded-[18px] border border-[rgba(102,91,177,0.2)] bg-[rgba(12,15,39,0.7)] p-8 text-center text-[#9ea0b6]">
        This project has no product spec. Specs are generated for vibe-coding goals.
      </div>
    );
  }

  return (
    <div className="mb-5 grid gap-4">
      <div className="rounded-[18px] border border-[rgba(102,91,177,0.2)] bg-[rgba(12,15,39,0.7)] p-6">
        <h2 className="text-[16px] font-semibold text-[#f4f2ff]">Product Spec</h2>
        <p className="mt-2 text-[14px] leading-relaxed text-[#c6c4d8]">{spec.problemStatement}</p>
      </div>

      <Section title="Target users">
        <List items={spec.targetUsers} />
      </Section>

      <Section title="Core user flows">
        <List items={spec.coreUserFlows} />
      </Section>

      {spec.features.length > 0 && (
        <Section title="Features">
          <div className="space-y-3">
            {spec.features.map((f, i) => (
              <div key={i} className="rounded-xl border border-[rgba(110,98,182,0.12)] bg-[rgba(10,13,36,0.5)] p-3">
                <div className="flex items-center gap-2">
                  <span className="rounded-md bg-[rgba(141,102,255,0.15)] px-1.5 py-0.5 text-[11px] font-semibold uppercase text-[#aaa2ff]">
                    {f.priority}
                  </span>
                  <span className="font-medium text-[#f4f2ff]">{f.name}</span>
                </div>
                <p className="mt-1.5 text-[#b8b6cc]">{f.description}</p>
                {f.acceptanceCriteria.length > 0 && (
                  <ul className="mt-2 space-y-1">
                    {f.acceptanceCriteria.map((ac, j) => (
                      <li key={j} className="flex items-start gap-2 text-[12px] text-[#9ea0b6]">
                        <span className="mt-1 h-1 w-1 shrink-0 rounded-full bg-[#4ade80]" />
                        {ac}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </Section>
      )}

      {spec.dataModel.length > 0 && (
        <Section title="Data model">
          <div className="space-y-3">
            {spec.dataModel.map((e, i) => (
              <div key={i} className="rounded-xl border border-[rgba(110,98,182,0.12)] bg-[rgba(10,13,36,0.5)] p-3">
                <div className="font-medium text-[#f4f2ff]">{e.name}</div>
                <ul className="mt-1.5 space-y-1">
                  {e.fields.map((f, j) => (
                    <li key={j} className="text-[13px] text-[#b8b6cc]">
                      <span className="font-mono text-[#8d66ff]">{f.name}</span>
                      <span className="text-[#787990]"> ({f.type})</span>
                      {f.description && <span> — {f.description}</span>}
                    </li>
                  ))}
                </ul>
                {e.relationships.length > 0 && (
                  <p className="mt-1.5 text-[12px] text-[#9ea0b6]">Related: {e.relationships.join(', ')}</p>
                )}
              </div>
            ))}
          </div>
        </Section>
      )}

      {spec.apiContract.length > 0 && (
        <Section title="API contract">
          <div className="space-y-1.5">
            {spec.apiContract.map((ep, i) => (
              <div key={i} className="flex items-start gap-2 font-mono text-[13px]">
                <span className="rounded bg-[rgba(74,222,128,0.12)] px-1.5 py-0.5 text-[11px] font-semibold text-[#4ade80]">
                  {ep.method}
                </span>
                <span className="text-[#f4f2ff]">{ep.path}</span>
                <span className="text-[#9ea0b6]">— {ep.description}</span>
              </div>
            ))}
          </div>
        </Section>
      )}

      {spec.techStack && (
        <Section title="Tech stack">
          {spec.techStack.languages.length > 0 && (
            <p><span className="text-[#9ea0b6]">Languages:</span> {spec.techStack.languages.join(', ')}</p>
          )}
          {spec.techStack.frontend && <p><span className="text-[#9ea0b6]">Frontend:</span> {spec.techStack.frontend}</p>}
          {spec.techStack.backend && <p><span className="text-[#9ea0b6]">Backend:</span> {spec.techStack.backend}</p>}
          {spec.techStack.database && <p><span className="text-[#9ea0b6]">Database:</span> {spec.techStack.database}</p>}
          {spec.techStack.rationale && <p className="text-[#b8b6cc]">{spec.techStack.rationale}</p>}
        </Section>
      )}

      <Section title="Non-goals">
        <List items={spec.nonGoals} />
      </Section>

      {spec.mvpScope && (
        <Section title="MVP scope">
          <p>{spec.mvpScope}</p>
        </Section>
      )}
    </div>
  );
}
