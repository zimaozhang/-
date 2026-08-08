'use client';

import { useState, useMemo } from 'react';
import type { Project } from '@doneai/contracts/local/project-schema';
import ProjectRow from './ProjectRow';
import EmptyProjects from './EmptyProjects';
import SkeletonRows from './SkeletonRows';

interface Props {
  projects: Project[];
  loading: boolean;
  onDelete: (id: string) => void;
}

export default function ProjectSection({ projects, loading, onDelete }: Props) {
  const sorted = useMemo(() => {
    return [...projects].sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());
  }, [projects]);

  return (
    <section className="mx-auto mt-10 max-w-[1040px] px-6">
      <h3 className="mb-4 text-[13px] font-semibold uppercase tracking-[0.15em] text-[#aaa2ff]">
        Your Projects
      </h3>

      {loading ? (
        <SkeletonRows />
      ) : sorted.length === 0 ? (
        <EmptyProjects />
      ) : (
        <div className="space-y-3">
          {sorted.map((p) => (
            <ProjectRow key={p.id} project={p} onDelete={onDelete} />
          ))}
        </div>
      )}
    </section>
  );
}
