'use client';

import { useState, useCallback, useEffect, useRef } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { createPlan } from '@/api/plans';
import { answerPlanJob, getJobResult } from '@/api/jobs';
import { createSSEConnection } from '@/api/client';
import { adaptPlanResult } from '@/domain/adapters';
import { useProjectStore } from '@/stores/project-store';
import { indexedDBRepository } from '@/storage/indexeddb';
import type { GenerationStage } from '@/stores/project-store';
import CosmicBackground from '@/components/home/CosmicBackground';
import GenerationProgress from '@/components/create/GenerationProgress';
import PlanningPreferences from '@/components/create/PlanningPreferences';

const STAGE_LABELS: Record<GenerationStage, string> = {
  safety_guard: 'Safety check',
  goal_normalizer: 'Goal normalization',
  spec_generator: 'Spec generation',
  planner: 'Plan generation',
  critic: 'Plan review',
  finalizer: 'Plan finalization',
  validation: 'Validation',
};

const MAX_CHARS = 5000;

export default function CreatePage() {
  const router = useRouter();
  const [goal, setGoal] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [warning, setWarning] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [experience, setExperience] = useState('');
  const [intensity, setIntensity] = useState('');
  const [time, setTime] = useState('');
  const [date, setDate] = useState('');
  const [budget, setBudget] = useState('');
  const sseRef = useRef<{ close: () => void } | null>(null);

  const {
    generation,
    setJobId: storeSetJobId,
    setStage,
    setGenerationStatus,
    setPendingQuestion,
    resetGeneration,
    addProject,
  } = useProjectStore();

  // Warn about sensitive content
  useEffect(() => {
    const sensitivePatterns = /(medical|diagnos|legal|invest|financ|password|secret)/i;
    if (sensitivePatterns.test(goal)) {
      setWarning('Do not enter private, confidential, medical, legal, or financial information.');
    } else {
      setWarning(null);
    }
  }, [goal]);

  const pollResult = useCallback(
    async (jobId: string) => {
      for (let i = 0; i < 30; i++) {
        await new Promise((r) => setTimeout(r, 1000));
        const result = await getJobResult(jobId);
        if (result && result.status === 'completed') {
          const projectId = `proj_${Date.now().toString(36)}`;
          const project = adaptPlanResult(result, projectId);
          await indexedDBRepository.create(project);
          addProject(project);
          setGenerationStatus('completed');
          setSubmitting(false);
          router.push(`/project/${projectId}`);
          return;
        }
        if (result === null && i > 5) break;
      }
      setGenerationStatus('failed');
      setError('Could not retrieve plan result. The job may have expired.');
      setSubmitting(false);
    },
    [addProject, setGenerationStatus, router],
  );

  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      const trimmed = goal.trim();

      if (!trimmed) {
        setValidationError('Please describe your goal.');
        return;
      }
      if (trimmed.length > MAX_CHARS) {
        setValidationError(`Goal must be under ${MAX_CHARS} characters.`);
        return;
      }
      if (submitting) return;

      setValidationError(null);
      setSubmitting(true);
      setError(null);
      resetGeneration();

      try {
        const { job_id } = await createPlan(goal.trim());
        storeSetJobId(job_id);

        sseRef.current?.close();

        let lastSequence = 0;
        const sse = createSSEConnection(
          `/api/v1/jobs/${job_id}/events`,
          {
            onEvent: (_eventType, data: unknown) => {
              const d = data as {
                type?: string;
                agent?: string;
                sequence?: number;
                question?: string;
                options?: string[];
                param_key?: string;
              };
              if (d.sequence && d.sequence <= lastSequence) return;
              if (d.sequence) lastSequence = d.sequence;

              if (d.type === 'agent_completed' || d.type === 'agent_started') {
                const agent = d.agent as GenerationStage | undefined;
                if (agent && STAGE_LABELS[agent]) setStage(agent);
              }
              if (d.type === 'awaiting_input') {
                // Pause for the clarification interview — do NOT poll (polling treats
                // AWAITING_INPUT as failure). Render the question and wait for an answer.
                setPendingQuestion({
                  question: d.question ?? '',
                  options: d.options ?? [],
                  paramKey: d.param_key ?? null,
                });
              }
              if (d.type === 'job_completed') {
                setGenerationStatus('completed');
                sse.close();
                pollResult(job_id);
              }
              if (d.type === 'job_failed') {
                setGenerationStatus('failed');
                setError('Plan generation failed. Please try again.');
                sse.close();
              }
            },
            onError: () => pollResult(job_id),
          },
        );
        sseRef.current = sse;
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to create plan');
        setSubmitting(false);
      }
    },
    [goal, submitting, storeSetJobId, setStage, setGenerationStatus, setPendingQuestion, resetGeneration, pollResult],
  );

  const handleCancel = () => {
    sseRef.current?.close();
    resetGeneration();
    setSubmitting(false);
  };

  const handleAnswer = useCallback(
    async (answer: string) => {
      const jobId = generation.jobId;
      if (!jobId) return;
      // Clear the question immediately; the still-open SSE stream will resume
      // with the next stage once the job continues in the background.
      setPendingQuestion(null);
      try {
        await answerPlanJob(jobId, answer);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to submit your answer.');
      }
    },
    [generation.jobId, setPendingQuestion],
  );

  const goalLen = goal.trim().length;
  const nearLimit = goalLen > MAX_CHARS * 0.85;

  return (
    <div className="relative flex min-h-[100dvh] flex-col items-center justify-center px-6 py-12">
      <CosmicBackground />

      <div className="relative z-10 w-full" style={{ maxWidth: 920 }}>
        <Link
          href="/"
          className="mb-6 inline-flex items-center gap-1.5 text-[16px] font-medium text-[#a6a9bd] transition-colors hover:text-[#f5f4ff] focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/30 rounded-lg px-1 py-1"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
          Back
        </Link>

        {/* Glass panel */}
        <div
          className="relative overflow-hidden rounded-[26px] border border-[rgba(148,128,255,0.68)] px-8 py-12 shadow-[0_0_0_1px_rgba(117,95,255,0.12),0_0_28px_rgba(103,76,255,0.32),0_30px_80px_rgba(0,0,0,0.45)] md:px-16 md:py-16"
          style={{
            background: 'linear-gradient(145deg, rgba(40,33,91,0.72), rgba(9,12,38,0.90) 32%, rgba(8,11,34,0.94))',
            backdropFilter: 'blur(24px)',
          }}
        >
          {/* Subtle top highlight */}
          <div className="pointer-events-none absolute inset-x-4 top-0 h-px bg-gradient-to-r from-transparent via-[rgba(170,162,255,0.3)] to-transparent" />

          {generation.status === 'running' ? (
            <GenerationProgress
              generation={generation}
              onCancel={handleCancel}
              onAnswer={handleAnswer}
            />
          ) : (
            <form onSubmit={handleSubmit} noValidate>
              <h1 className="text-[clamp(2rem,4vw,3.2rem)] font-bold leading-[1.08] tracking-[-0.035em] text-[#f6f4ff]">
                Describe the product you want to build.
              </h1>
              <p className="mt-3 max-w-[720px] text-[clamp(1rem,1.6vw,1.15rem)] leading-relaxed text-[rgba(205,204,225,0.76)]">
                You don&apos;t need to know the technical details yet. Give us a rough idea —
                even one sentence — and we&apos;ll interview you, write a professional spec,
                and turn it into a step-by-step build plan you can hand to your AI coder.
              </p>

              {/* Error banner */}
              {error && (
                <div className="mt-5 flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/5 px-4 py-3 text-[14px] text-red-400">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" className="mt-0.5 shrink-0"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>
                  <span>{error}</span>
                </div>
              )}

              {/* Textarea */}
              <div className="mt-7">
                <label htmlFor="goal-input" className="mb-2 block text-[13px] font-semibold text-[#f5f4ff]">
                  Your product idea
                </label>
                <textarea
                  id="goal-input"
                  className="w-full resize-y rounded-[16px] border px-6 py-6 text-[17px] leading-relaxed text-[#f4f2ff] placeholder-[rgba(165,154,220,0.65)] transition-all focus:outline-none focus:ring-2"
                  style={{
                    minHeight: 200,
                    maxHeight: 360,
                    background: 'rgba(7,9,31,0.64)',
                    borderColor: validationError ? 'rgba(255,95,112,0.5)' : 'rgba(126,108,230,0.46)',
                    boxShadow: validationError ? '0 0 0 3px rgba(255,95,112,0.08)' : 'none',
                  }}
                  rows={6}
                  value={goal}
                  onChange={(e) => { setGoal(e.target.value); setValidationError(null); }}
                  onKeyDown={(e) => {
                    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') handleSubmit(e);
                  }}
                  placeholder="e.g., An app that auto-categorizes my expenses using AI..."
                  disabled={submitting}
                  aria-invalid={!!validationError}
                  aria-describedby={validationError ? 'goal-error' : warning ? 'goal-warning' : undefined}
                />
                <div className="mt-1.5 flex items-center justify-between text-[12px]">
                  {validationError ? (
                    <span id="goal-error" className="text-[#ff6777]" role="alert">{validationError}</span>
                  ) : warning ? (
                    <span id="goal-warning" className="flex items-center gap-1.5 text-[#c4a540]">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                      {warning}
                    </span>
                  ) : (
                    <span className="text-[#a6a9bd]">
                      Do not enter private, confidential, medical, legal, or financial information.
                      <span className="ml-2 text-[#787990]">Your completed project will be stored in this browser.</span>
                    </span>
                  )}
                  {nearLimit && (
                    <span className={`shrink-0 tabular-nums ${goalLen > MAX_CHARS ? 'text-[#ff6777]' : 'text-[#a6a9bd]'}`}>
                      {goalLen}/{MAX_CHARS}
                    </span>
                  )}
                </div>
              </div>

              {/* Planning preferences */}
              <PlanningPreferences
                experience={experience} setExperience={setExperience}
                intensity={intensity} setIntensity={setIntensity}
                time={time} setTime={setTime}
                date={date} setDate={setDate}
                budget={budget} setBudget={setBudget}
                disabled={submitting}
              />

              {/* Submit button */}
              <button
                type="submit"
                disabled={!goal.trim() || submitting}
                className="group relative mt-7 flex h-[62px] w-full items-center justify-center gap-2 rounded-[14px] text-[19px] font-bold text-white transition-all focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/50 disabled:cursor-not-allowed disabled:opacity-40"
                style={{
                  background: 'linear-gradient(135deg, #6654f6 0%, #5432ef 58%, #6348f7 100%)',
                  boxShadow: '0 0 0 1px rgba(170,162,255,0.2) inset, 0 4px 24px rgba(103,76,255,0.35)',
                }}
                aria-busy={submitting}
              >
                {submitting ? (
                  <>
                    <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="rgba(255,255,255,0.2)" strokeWidth="3"/><path d="M12 2a10 10 0 019.95 9" stroke="white" strokeWidth="3" strokeLinecap="round"/></svg>
                    Creating your plan...
                  </>
                ) : (
                  'Generate Plan'
                )}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
