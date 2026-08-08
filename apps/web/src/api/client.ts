/** Centralized typed API client using generated OpenAPI contracts. */

import type { paths } from '@doneai/contracts/generated/api';

export type ApiPaths = paths;

const DEFAULT_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';
const DEFAULT_TIMEOUT_MS = 30000;

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly retryable: boolean = false,
    public readonly requestId?: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

let _baseUrl = DEFAULT_BASE_URL;

export function configureApi(baseUrl: string): void {
  _baseUrl = baseUrl;
}

export async function apiRequest<T>(
  method: string,
  path: string,
  options?: {
    body?: unknown;
    signal?: AbortSignal;
    timeoutMs?: number;
  },
): Promise<T> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), options?.timeoutMs ?? DEFAULT_TIMEOUT_MS);

  if (options?.signal) {
    options.signal.addEventListener('abort', () => controller.abort());
  }

  try {
    const response = await fetch(`${_baseUrl}${path}`, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: options?.body ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      let errorData: { error?: { code?: string; message?: string; retryable?: boolean }; request_id?: string } = {};
      try {
        errorData = await response.json();
      } catch {
        // Malformed error response
      }
      throw new ApiError(
        response.status,
        errorData.error?.code ?? 'UNKNOWN_ERROR',
        errorData.error?.message ?? `HTTP ${response.status}`,
        errorData.error?.retryable ?? false,
        errorData.request_id,
      );
    }

    if (response.status === 204 || response.headers.get('content-length') === '0') {
      return undefined as T;
    }

    return (await response.json()) as T;
  } finally {
    clearTimeout(timeoutId);
  }
}

// ── SSE helpers ─────────────────────────────────────────────

export interface SSECallbacks {
  onEvent: (eventType: string, data: unknown, sequence: number) => void;
  onError?: (error: Error) => void;
}

export function createSSEConnection(
  path: string,
  callbacks: SSECallbacks,
  lastEventId?: string,
): { close: () => void } {
  const url = `${_baseUrl}${path}`;
  const controller = new AbortController();

  fetch(url, {
    headers: lastEventId ? { 'Last-Event-ID': lastEventId } : {},
    signal: controller.signal,
  })
    .then(async (response) => {
      if (!response.ok || !response.body) {
        callbacks.onError?.(new Error(`SSE connection failed: ${response.status}`));
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        let eventType = '';
        let data = '';

        for (const line of lines) {
          if (line.startsWith('event: ')) {
            eventType = line.slice(7).trim();
          } else if (line.startsWith('data: ')) {
            data = line.slice(6).trim();
          } else if (line === '') {
            // Empty line = dispatch event
            if (data) {
              try {
                const parsed = JSON.parse(data);
                callbacks.onEvent(eventType || 'message', parsed, parsed.sequence ?? 0);
              } catch {
                // Skip malformed events
              }
            }
            eventType = '';
            data = '';
          }
        }
      }
    })
    .catch((err) => {
      if (err.name !== 'AbortError') {
        callbacks.onError?.(err);
      }
    });

  return { close: () => controller.abort() };
}
