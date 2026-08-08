'use client';

import { useEffect, useState, useCallback } from 'react';
import { indexedDBRepository } from '@/storage/indexeddb';
import CosmicBackground from '@/components/home/CosmicBackground';
import BrandHeader from '@/components/home/BrandHeader';
import HeroSection from '@/components/home/HeroSection';
import FeatureCards from '@/components/home/FeatureCards';
import ProjectSection from '@/components/home/ProjectSection';
import HomeFooter from '@/components/home/HomeFooter';
import DeleteDialog from '@/components/home/DeleteDialog';
import type { Project } from '@doneai/contracts/local/project-schema';

export default function HomePage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Project | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const list = await indexedDBRepository.list();
        setProjects(list);
      } catch (err) {
        setError('Could not load your projects. Browser storage may be unavailable.');
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleDeleteRequest = useCallback((id: string) => {
    const project = projects.find((p) => p.id === id);
    if (project) setDeleteTarget(project);
  }, [projects]);

  const handleDeleteConfirm = useCallback(async () => {
    if (!deleteTarget) return;
    try {
      await indexedDBRepository.delete(deleteTarget.id);
      setProjects((prev) => prev.filter((p) => p.id !== deleteTarget.id));
    } catch {
      setError('Delete failed. Please try again.');
    } finally {
      setDeleteTarget(null);
    }
  }, [deleteTarget]);

  const handleDeleteCancel = useCallback(() => setDeleteTarget(null), []);

  return (
    <div className="relative min-h-screen bg-[#050817] text-[#f5f4ff]">
      <CosmicBackground />
      <div className="relative z-10">
        <BrandHeader />
        <HeroSection />
        <FeatureCards />
        {error && (
          <div className="mx-auto mt-6 max-w-[1040px] rounded-lg border border-red-500/20 bg-red-500/5 px-4 py-3 text-sm text-red-400">
            {error}
          </div>
        )}
        <ProjectSection projects={projects} loading={loading} onDelete={handleDeleteRequest} />
        <HomeFooter />
      </div>
      {deleteTarget && (
        <DeleteDialog
          title={deleteTarget.plan.goal}
          onConfirm={handleDeleteConfirm}
          onCancel={handleDeleteCancel}
        />
      )}
    </div>
  );
}
