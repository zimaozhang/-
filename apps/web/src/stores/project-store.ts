/** Zustand store for transient application state. */

import { create } from 'zustand';
import type { Project } from '@doneai/contracts/local/project-schema';

export type GenerationStage =
  | 'safety_guard'
  | 'goal_normalizer'
  | 'spec_generator'
  | 'planner'
  | 'critic'
  | 'finalizer'
  | 'validation';

export interface ClarificationQuestion {
  question: string;
  options: string[];
  paramKey: string | null;
}

export interface GenerationState {
  jobId: string | null;
  stage: GenerationStage | null;
  status: 'idle' | 'running' | 'completed' | 'failed';
  stageHistory: Array<{ stage: GenerationStage; status: 'completed' | 'active' | 'pending' | 'failed' }>;
  pendingQuestion: ClarificationQuestion | null;
}

interface ProjectStore {
  // Generation
  generation: GenerationState;
  setJobId: (id: string) => void;
  setStage: (stage: GenerationStage) => void;
  setGenerationStatus: (status: GenerationState['status']) => void;
  setPendingQuestion: (question: ClarificationQuestion | null) => void;
  resetGeneration: () => void;

  // Projects
  projects: Project[];
  currentProjectId: string | null;
  setProjects: (projects: Project[]) => void;
  setCurrentProject: (id: string | null) => void;
  addProject: (project: Project) => void;
  updateProject: (project: Project) => void;
  removeProject: (id: string) => void;
}

const STAGE_ORDER: GenerationStage[] = [
  'safety_guard',
  'goal_normalizer',
  'spec_generator',
  'planner',
  'critic',
  'finalizer',
  'validation',
];

function buildStageHistory(active: GenerationStage): GenerationState['stageHistory'] {
  const idx = STAGE_ORDER.indexOf(active);
  return STAGE_ORDER.map((s, i) => ({
    stage: s,
    status: i < idx ? 'completed' : i === idx ? 'active' : 'pending',
  })) as GenerationState['stageHistory'];
}

export const useProjectStore = create<ProjectStore>((set) => ({
  generation: {
    jobId: null,
    stage: null,
    status: 'idle',
    stageHistory: [],
    pendingQuestion: null,
  },
  setJobId: (id) =>
    set((s) => ({ generation: { ...s.generation, jobId: id, status: 'running' } })),
  setStage: (stage) =>
    set((s) => ({
      generation: {
        ...s.generation,
        stage,
        stageHistory: buildStageHistory(stage),
      },
    })),
  setGenerationStatus: (status) =>
    set((s) => ({ generation: { ...s.generation, status } })),
  setPendingQuestion: (question) =>
    set((s) => ({ generation: { ...s.generation, pendingQuestion: question } })),
  resetGeneration: () =>
    set({
      generation: {
        jobId: null, stage: null, status: 'idle', stageHistory: [], pendingQuestion: null,
      },
    }),

  projects: [],
  currentProjectId: null,
  setProjects: (projects) => set({ projects }),
  setCurrentProject: (id) => set({ currentProjectId: id }),
  addProject: (project) =>
    set((s) => ({ projects: [...s.projects, project], currentProjectId: project.id })),
  updateProject: (project) =>
    set((s) => ({
      projects: s.projects.map((p) => (p.id === project.id ? project : p)),
    })),
  removeProject: (id) =>
    set((s) => ({
      projects: s.projects.filter((p) => p.id !== id),
      currentProjectId: s.currentProjectId === id ? null : s.currentProjectId,
    })),
}));
