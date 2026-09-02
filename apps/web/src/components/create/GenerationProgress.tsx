'use client';

import { useState } from 'react';
import type { GenerationStage, GenerationState } from '@/stores/project-store';

const STAGE_LABELS: Record<GenerationStage, string> = {
  safety_guard: 'Safety check',
  goal_normalizer: 'Clarifying the goal',
  spec_generator: 'Writing the product spec',
  planner: 'Building the task path',
  critic: 'Checking for gaps',
  finalizer: 'Finalizing the plan',
  validation: 'Validating dependencies',
};

interface Props {
  generation: GenerationState;
  onCancel: () => void;
  onAnswer: (answer: string) => void;
}

export default function GenerationProgress({ generation, onCancel, onAnswer }: Props) {
  const [textAnswer, setTextAnswer] = useState('');
  const question = generation.pendingQuestion;

  return (
    <div className="space-y-3" role="status" aria-live="polite">
      <h2 className="text-[20px] font-semibold text-[#f5f4ff]">Creating your plan...</h2>

      {question && (
        <div className="rounded-2xl border border-[rgba(170,162,255,0.35)] bg-[rgba(15,18,48,0.55)] p-5">
          <p className="mb-1 text-[12px] font-semibold uppercase tracking-wide text-[#aaa2ff]">
            Quick clarification
          </p>
          <p className="text-[16px] leading-relaxed text-[#f4f2ff]">{question.question}</p>

          {question.options.length > 0 ? (
            <div className="mt-4 grid gap-2">
              {question.options.map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => onAnswer(option)}
                  className="rounded-xl border border-[rgba(126,108,230,0.4)] bg-[rgba(126,108,230,0.08)] px-4 py-3 text-left text-[15px] text-[#f4f2ff] transition-colors hover:border-[#aaa2ff] hover:bg-[rgba(126,108,230,0.16)] focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/50"
                >
                  {option}
                </button>
              ))}
            </div>
          ) : (
            <form
              className="mt-4 flex gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                if (textAnswer.trim()) onAnswer(textAnswer.trim());
              }}
            >
              <input
                autoFocus
                value={textAnswer}
                onChange={(e) => setTextAnswer(e.target.value)}
                placeholder="Type your answer..."
                className="flex-1 rounded-xl border border-[rgba(126,108,230,0.46)] bg-[rgba(7,9,31,0.64)] px-4 py-3 text-[15px] text-[#f4f2ff] placeholder-[rgba(165,154,220,0.65)] focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/50"
              />
              <button
                type="submit"
                disabled={!textAnswer.trim()}
                className="rounded-xl px-5 text-[15px] font-semibold text-white transition-opacity disabled:opacity-40"
                style={{ background: 'linear-gradient(135deg, #6654f6 0%, #5432ef 100%)' }}
              >
                Send
              </button>
            </form>
          )}
        </div>
      )}

      {generation.stageHistory.map((s) => (
        <div
          key={s.stage}
          className={`flex items-center gap-3 rounded-xl px-4 py-2.5 text-[14px] transition-colors ${
            s.status === 'completed'
              ? 'bg-[rgba(52,211,153,0.06)] text-[#4ade80]'
              : s.status === 'active'
                ? 'bg-[rgba(117,105,255,0.1)] text-[#aaa2ff]'
                : 'bg-[rgba(18,21,50,0.4)] text-[#a6a9bd]'
          }`}
        >
          <span
            className={`h-2 w-2 shrink-0 rounded-full ${
              s.status === 'completed'
                ? 'bg-[#4ade80]'
                : s.status === 'active'
                  ? 'animate-pulse bg-[#7569ff]'
                  : 'bg-[rgba(130,120,255,0.2)]'
            }`}
          />
          {STAGE_LABELS[s.stage] ?? s.stage}
          {s.status === 'active' && <span className="ml-auto text-xs text-[#aaa2ff]">in progress</span>}
        </div>
      ))}

      <button
        onClick={onCancel}
        className="text-[13px] text-[#a6a9bd] underline underline-offset-4 hover:text-[#f5f4ff]"
      >
        Cancel
      </button>
    </div>
  );
}
