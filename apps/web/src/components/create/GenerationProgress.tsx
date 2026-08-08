import type { GenerationStage, GenerationState } from '@/stores/project-store';

const STAGE_LABELS: Record<GenerationStage, string> = {
  safety_guard: 'Safety check',
  goal_normalizer: 'Clarifying the goal',
  planner: 'Building the task path',
  critic: 'Checking for gaps',
  finalizer: 'Finalizing the plan',
  validation: 'Validating dependencies',
};

interface Props {
  generation: GenerationState;
  onCancel: () => void;
}

export default function GenerationProgress({ generation, onCancel }: Props) {
  return (
    <div className="space-y-3" role="status" aria-live="polite">
      <h2 className="text-[20px] font-semibold text-[#f5f4ff]">Creating your plan...</h2>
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
