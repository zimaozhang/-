// DoneAI shared contracts
//
// Contract ownership:
// - src/generated/api.ts — AUTO-GENERATED from FastAPI OpenAPI. Never edit manually.
// - src/local/ — Handwritten Zod schemas for IndexedDB browser-local persistence.
//
// Generated API types are available when Node >= 18 and "make contracts" has been run.

// Generated HTTP API types
export type { paths, components, operations } from './generated/api';

// Local IndexedDB persistence schemas
export * from './local/project-schema';
