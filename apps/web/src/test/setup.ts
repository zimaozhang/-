import '@testing-library/jest-dom/vitest';
import { vi } from 'vitest';
import { setupBrowserMocks } from './utils';

// ── Browser API mocks ─────────────────────────────────────────
setupBrowserMocks();

// ── Global IndexedDB mock ─────────────────────────────────────
vi.mock('@/storage/indexeddb', () => {
  const store = new Map<string, unknown>();
  return {
    indexedDBRepository: {
      create: vi.fn().mockImplementation(async (p: { id: string }) => { store.set(p.id, p); }),
      get: vi.fn().mockImplementation(async (id: string) => store.get(id) ?? null),
      list: vi.fn().mockImplementation(async () => Array.from(store.values())),
      update: vi.fn().mockImplementation(async (p: { id: string }) => { store.set(p.id, p); }),
      delete: vi.fn().mockImplementation(async (id: string) => { store.delete(id); }),
      clear: vi.fn().mockImplementation(async () => { store.clear(); }),
    },
  };
});
