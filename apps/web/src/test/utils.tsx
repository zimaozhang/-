/** Shared test utilities for Next.js + browser API mocks. */
import React from 'react';
import { vi } from 'vitest';

// ── Next.js router mocks ──────────────────────────────────────

export function mockNextRouter(overrides: Record<string, unknown> = {}) {
  const router = {
    push: vi.fn(),
    replace: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    refresh: vi.fn(),
    prefetch: vi.fn(),
    ...overrides,
  };
  vi.mock('next/navigation', () => ({
    useRouter: () => router,
    usePathname: () => '/',
    useSearchParams: () => new URLSearchParams(),
    useParams: () => ({ id: 'test-project' }),
  }));
  return router;
}

// ── Next.js Link mock ─────────────────────────────────────────

vi.mock('next/link', () => ({
  default: ({ children, href, ...props }: { children: React.ReactNode; href: string;[k: string]: unknown }) =>
    React.createElement('a', { href, ...props }, children),
}));

// ── Browser API mocks ─────────────────────────────────────────

export function setupBrowserMocks() {
  // matchMedia
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  });

  // ResizeObserver
  if (typeof ResizeObserver === 'undefined') {
    (global as Record<string, unknown>).ResizeObserver = vi.fn().mockImplementation(() => ({
      observe: vi.fn(),
      unobserve: vi.fn(),
      disconnect: vi.fn(),
    }));
  }

  // IntersectionObserver
  if (typeof IntersectionObserver === 'undefined') {
    (global as Record<string, unknown>).IntersectionObserver = vi.fn().mockImplementation(() => ({
      observe: vi.fn(),
      unobserve: vi.fn(),
      disconnect: vi.fn(),
      root: null,
      rootMargin: '',
      thresholds: [],
    }));
  }
}

// ── IndexedDB mock factory ────────────────────────────────────

export function createMockIndexedDBRepo() {
  const store = new Map<string, unknown>();
  return {
    create: vi.fn().mockImplementation(async (p: { id: string }) => { store.set(p.id, p); }),
    get: vi.fn().mockImplementation(async (id: string) => store.get(id) ?? null),
    list: vi.fn().mockImplementation(async () => Array.from(store.values())),
    update: vi.fn().mockImplementation(async (p: { id: string }) => { store.set(p.id, p); }),
    delete: vi.fn().mockImplementation(async (id: string) => { store.delete(id); }),
    clear: vi.fn().mockImplementation(async () => { store.clear(); }),
  };
}
