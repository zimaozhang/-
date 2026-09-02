'use client';

import { useEffect, useState, useCallback } from 'react';
import { useParams, useSearchParams } from 'next/navigation';
import { indexedDBRepository } from '@/storage/indexeddb';
import { submitEvaluation } from '@/api/evaluations';
import { buildContextBundle, buildSpecContext } from '@/domain/spec';
import { useProjectStore } from '@/stores/project-store';
import type { Project, Plan } from '@doneai/contracts/local/project-schema';

type Task = Plan['tasks'][0];

function selectCurrentTask(tasks: Task[]): Task | null {
  const inProgress = tasks.find((t) => t.status === 'in_progress');
  if (inProgress) return inProgress;
  const revise = tasks.find((t) => t.status === 'revise');
  if (revise) return revise;
  const available = tasks.find((t) => t.status === 'available');
  return available ?? null;
}

export default function TodayPage() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const [project, setProject] = useState<Project | null>(null);
  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(true);
  const [submissionText, setSubmissionText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const { updateProject } = useProjectStore();

  const loadProject = useCallback(async () => {
    try {
      const p = await indexedDBRepository.get(params.id);
      if (p) {
        setProject(p);
        const taskId = searchParams.get('task');
        const t = taskId
          ? p.plan.tasks.find((t) => t.id === taskId) ?? selectCurrentTask(p.plan.tasks)
          : selectCurrentTask(p.plan.tasks);
        setTask(t ?? null);
      }
    } catch {
      setError('Failed to load project');
    } finally {
      setLoading(false);
    }
  }, [params.id, searchParams]);

  useEffect(() => {
    loadProject();
  }, [loadProject]);

  const handleStart = async () => {
    if (!project || !task) return;
    const updated = structuredClone(project);
    const t = updated.plan.tasks.find((t) => t.id === task.id);
    if (t && t.status === 'available') {
      t.status = 'in_progress';
      updated.updatedAt = new Date().toISOString();
      await indexedDBRepository.update(updated);
      updateProject(updated);
      setProject(updated);
      setTask(t);
    }
  };

  const handleCopyPrompt = async () => {
    if (!project || !task) return;
    const prompt = buildContextBundle(project.plan.productSpec, task);
    try {
      await navigator.clipboard.writeText(prompt);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError('Could not copy to clipboard.');
    }
  };

  const handleSubmit = async () => {
    if (!project || !task || !submissionText.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    setFeedback(null);

    try {
      // Mark as submitted locally
      const updated = structuredClone(project);
      const t = updated.plan.tasks.find((t) => t.id === task.id);
      if (t) {
        t.status = 'submitted';
        t.submission = submissionText;
        updated.updatedAt = new Date().toISOString();
        await indexedDBRepository.update(updated);
        updateProject(updated);
        setProject(updated);
        setTask(t);
      }

      // Send to API for evaluation
      const result = await submitEvaluation({
        taskId: task.id,
        submission: { type: task.submissionType, content: submissionText },
        taskDescription: task.description,
        acceptanceCriteria: task.acceptanceCriteria,
        rubric: task.evaluationRubric,
        specContext: project.plan.productSpec ? buildSpecContext(project.plan.productSpec) : undefined,
      });

      // Apply evaluation locally
      const afterEval = structuredClone(updated);
      const te = afterEval.plan.tasks.find((t) => t.id === task.id);
      if (te) {
        const verdict = result.result?.verdict ?? 'pass';
        te.status = verdict === 'pass' ? 'passed' : 'revise';
        te.evaluation = {
          verdict: verdict as 'pass' | 'revise' | 'skip',
          overallScore: result.result?.overall_score ?? 0.85,
          dimensions:
            result.result?.dimensions?.map((d) => ({
              criterion: d.criterion,
              score: d.score,
              weight: d.weight,
              feedback: d.feedback,
            })) ?? [],
          strengths: result.result?.strengths ?? [],
          issues:
            result.result?.issues?.map((i: Record<string,unknown>) => ({
              severity: (i.severity ?? 'minor') as 'blocker' | 'major' | 'minor' | 'suggestion',
              description: i.description as string ?? '',
              suggestion: (i.suggestion ?? null) as string | null,
            })) ?? [],
          revisionInstructions: result.result?.revision_instructions ?? null,
          nextAction: result.result?.next_action ?? '',
          confidence: result.result?.confidence ?? 0.9,
          evaluatedAt: new Date().toISOString(),
        };

        // Unlock next tasks if passed
        if (verdict === 'pass') {
          for (const dt of afterEval.plan.tasks) {
            if (dt.status === 'locked' && dt.dependencies.every((d) =>
              afterEval.plan.tasks.find((x) => x.id === d)?.status === 'passed'
            )) {
              dt.status = 'available';
            }
          }
        }

        afterEval.updatedAt = new Date().toISOString();
        await indexedDBRepository.update(afterEval);
        updateProject(afterEval);
        setProject(afterEval);
        setTask(afterEval.plan.tasks.find((t) => t.id === task.id) ?? null);
        setFeedback(verdict === 'pass' ? '✓ Task passed! Great work.' : '↩ Revision requested. See feedback below.');
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Evaluation failed');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <main className="flex min-h-screen items-center justify-center"><p className="text-gray-400">Loading...</p></main>;
  }

  if (!project || !task) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-16">
        <a href={`/project/${params.id}`} className="mb-8 inline-flex items-center gap-2 text-sm text-gray-400 hover:text-white">← Project</a>
        <div className="glass-card p-8 text-center">
          <p className="text-gray-400">No actionable task available. All tasks may be completed or blocked.</p>
        </div>
      </main>
    );
  }

  const rubric = task.evaluationRubric;

  return (
    <main className="mx-auto max-w-2xl px-4 py-8">
      <a href={`/project/${params.id}`} className="mb-8 inline-flex items-center gap-2 text-sm text-gray-400 hover:text-white">← Project</a>

      <div className="glass-card mb-6 p-6">
        <h1 className="mb-4 text-xl font-bold">{task.title}</h1>
        <p className="mb-4 text-sm text-gray-400">{task.description}</p>

        <div className="mb-4 flex gap-4 text-xs text-gray-500">
          <span>⏱ ~{task.estimatedEffortMinutes} min</span>
          <span>📋 {task.submissionType}</span>
          <span className={`font-semibold ${task.status === 'passed' ? 'text-green-400' : task.status === 'revise' ? 'text-orange-400' : 'text-aurora-300'}`}>{task.status}</span>
        </div>

        {/* Acceptance criteria */}
        <div className="mb-4">
          <h3 className="mb-2 text-xs font-semibold uppercase text-gray-500">Acceptance Criteria</h3>
          <ul className="space-y-1">
            {task.acceptanceCriteria.map((c, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-300">
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-aurora-400" />
                {c}
              </li>
            ))}
          </ul>
        </div>

        {/* Rubric */}
        {rubric && (
          <div className="mb-4">
            <h3 className="mb-2 text-xs font-semibold uppercase text-gray-500">Rubric</h3>
            <p className="text-xs text-gray-500">Pass score: {rubric.passScore}</p>
            {rubric.dimensions.map((d, i) => (
              <div key={i} className="mt-1 text-xs text-gray-400">
                {d.criterion} (weight: {d.weight})
              </div>
            ))}
          </div>
        )}

        {/* Previous evaluation */}
        {task.evaluation && (
          <div className="mb-4 rounded-lg border border-aurora-500/20 bg-aurora-500/10 p-4">
            <h3 className="mb-2 text-sm font-semibold text-aurora-300">
              {task.evaluation.verdict === 'pass' ? '✓ Passed' : '↩ Revision Needed'}
            </h3>
            <p className="text-sm text-gray-300">Score: {task.evaluation.overallScore}</p>
            {task.evaluation.revisionInstructions && (
              <p className="mt-2 text-sm text-orange-300">{task.evaluation.revisionInstructions}</p>
            )}
          </div>
        )}

        {feedback && (
          <div className={`mb-4 rounded-lg p-4 text-sm ${feedback.startsWith('✓') ? 'border border-green-500/20 bg-green-500/10 text-green-300' : 'border border-orange-500/20 bg-orange-500/10 text-orange-300'}`}>
            {feedback}
          </div>
        )}

        {error && (
          <div className="mb-4 rounded-lg border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300">{error}</div>
        )}
      </div>

      {/* Actions */}
      <div className="glass-card p-6">
        {/* Copy prompt bundle for a fresh AI-coder session */}
        <div className="mb-5 rounded-lg border border-aurora-500/20 bg-aurora-500/5 p-4">
          <h3 className="mb-2 text-xs font-semibold uppercase text-gray-500">Prompt for your AI coder</h3>
          <p className="mb-3 text-xs text-gray-400">
            Copy this self-contained prompt and paste it into a <span className="text-gray-200">new</span> AI-coder
            session. It contains the spec context and this task&apos;s acceptance criteria so the AI stays in scope.
          </p>
          <button
            onClick={handleCopyPrompt}
            className="w-full rounded-lg border border-aurora-500/40 bg-aurora-500/10 px-6 py-3 text-sm font-medium text-aurora-300 hover:bg-aurora-500/20 disabled:opacity-50"
          >
            {copied ? '✓ Copied to clipboard' : 'Copy prompt'}
          </button>
        </div>

        {task.status === 'available' && (
          <button onClick={handleStart} className="w-full rounded-lg bg-aurora-600 px-6 py-3 text-sm font-medium text-white hover:bg-aurora-500">
            Start Task
          </button>
        )}

        {(task.status === 'in_progress' || task.status === 'revise') && (
          <div className="space-y-4">
            <textarea
              className="w-full rounded-lg border border-white/10 bg-white/5 px-4 py-3 text-sm text-white placeholder-gray-500 focus:border-aurora-500/50 focus:outline-none"
              rows={6}
              value={submissionText}
              onChange={(e) => setSubmissionText(e.target.value)}
              placeholder={
                task.submissionType === 'code'
                  ? "Paste your AI coder's output here..."
                  : task.submissionType === 'url'
                    ? 'Enter the public URL of your work...'
                    : "Paste your AI coder's output here..."
              }
              aria-label="Your submission"
            />
            <button
              onClick={handleSubmit}
              disabled={!submissionText.trim() || submitting}
              className="w-full rounded-lg bg-aurora-600 px-6 py-3 text-sm font-medium text-white hover:bg-aurora-500 disabled:opacity-50"
            >
              {submitting ? 'Submitting...' : 'Submit for Evaluation'}
            </button>
          </div>
        )}

        {task.status === 'submitted' && (
          <p className="text-center text-sm text-yellow-400">Awaiting evaluation...</p>
        )}

        {task.status === 'passed' && (
          <p className="text-center text-sm text-green-400">This task is complete. Check the project map for your next task.</p>
        )}
      </div>
    </main>
  );
}
