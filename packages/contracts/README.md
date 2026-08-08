# @doneai/contracts

Shared contracts for the DoneAI monorepo.

## Structure

```
packages/contracts/
├── openapi.json              # Exported FastAPI OpenAPI schema (canonical source)
├── package.json
├── tsconfig.json
├── src/
│   ├── index.ts              # Public exports
│   ├── local/
│   │   ├── project-schema.ts       # Handwritten Zod schemas for IndexedDB
│   │   └── project-schema.test.ts  # Tests for local schemas
│   └── generated/
│       └── .gitkeep          # Generated TypeScript types land here
└── fixtures/
    ├── valid-project.json
    ├── invalid-project-missing-fields.json
    ├── invalid-project-duplicate-ids.json
    └── invalid-project-cyclic-deps.json
```

## Contract ownership

- **`src/generated/`** — AUTO-GENERATED from FastAPI OpenAPI. Never edit manually.
- **`src/local/`** — Handwritten Zod schemas for IndexedDB browser-local persistence only.

## Commands

| Command | Description |
|---------|-------------|
| `npm run generate` | Generate TypeScript types from `openapi.json` (requires Node ≥18) |
| `npm run check` | Verify generated types are up-to-date |
| `npm run typecheck` | TypeScript type checking |
| `npm run test` | Run schema tests |

## Generation

```bash
# From repo root:
make openapi          # Export OpenAPI from FastAPI
make contracts        # Generate TypeScript types
make contracts-check  # Check staleness
```
