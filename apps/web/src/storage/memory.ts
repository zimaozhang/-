/** In-memory implementation of ProjectRepository for tests. */

import type { Project } from '@doneai/contracts/local/project-schema';

export function createMemoryRepo() {
  const _store = new Map<string, Project>();

  return {
    async create(project: Project): Promise<void> {
      _store.set(project.id, structuredClone(project));
    },
    async get(id: string): Promise<Project | null> {
      const p = _store.get(id);
      return p ? structuredClone(p) : null;
    },
    async list(): Promise<Project[]> {
      return Array.from(_store.values()).map((p) => structuredClone(p));
    },
    async update(project: Project): Promise<void> {
      _store.set(project.id, structuredClone(project));
    },
    async delete(id: string): Promise<void> {
      _store.delete(id);
    },
    async clear(): Promise<void> {
      _store.clear();
    },
  };
}
