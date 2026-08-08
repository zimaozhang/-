/** Browser-local project repository interface. */

import type { Project } from '@doneai/contracts/local/project-schema';

export interface ProjectRepository {
  create(project: Project): Promise<void>;
  get(id: string): Promise<Project | null>;
  list(): Promise<Project[]>;
  update(project: Project): Promise<void>;
  delete(id: string): Promise<void>;
  clear(): Promise<void>;
}
