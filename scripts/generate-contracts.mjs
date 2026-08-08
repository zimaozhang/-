#!/usr/bin/env node

/**
 * OpenAPI-to-TypeScript contract generator.
 *
 * Reads packages/contracts/openapi.json (exported from FastAPI)
 * and produces packages/contracts/src/generated/api.ts.
 *
 * Usage:
 *   node scripts/generate-contracts.mjs          # Generate
 *   node scripts/generate-contracts.mjs --check  # Check staleness
 *
 * Requires Node.js >= 18.
 */

import { readFileSync, writeFileSync, existsSync, statSync } from 'fs';
import { resolve, dirname } from 'path';
import { fileURLToPath } from 'url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, '..');
const OPENAPI_PATH = resolve(ROOT, 'packages/contracts/openapi.json');
const OUTPUT_PATH = resolve(ROOT, 'packages/contracts/src/generated/api.ts');
const CHECK_MODE = process.argv.includes('--check');

const HEADER = `// AUTO-GENERATED — DO NOT EDIT MANUALLY.
// Generated from FastAPI OpenAPI schema.
// To regenerate: run "make openapi && make contracts".
//
// Contract ownership: FastAPI OpenAPI is the canonical source.
// These TypeScript types are derived — never edit them directly.

`;

// ── Environment check ────────────────────────────────────────

const nodeVersion = process.versions.node;
const major = parseInt(nodeVersion.split('.')[0], 10);
if (major < 18) {
  const msg =
    `Node.js >= 18 required for contract generation (current: ${nodeVersion}).\n` +
    `Upgrade Node.js and re-run this script.`;
  console.error(msg);
  process.exit(1);
}

// ── Main ─────────────────────────────────────────────────────

function main() {
  if (!existsSync(OPENAPI_PATH)) {
    console.error(`OpenAPI schema not found at ${OPENAPI_PATH}. Run "make openapi" first.`);
    process.exit(1);
  }

  console.log(`Reading OpenAPI schema from ${OPENAPI_PATH}...`);

  // --- attempt import of community generator ---
  let generate;
  try {
    // Dynamically try to import a generator if installed
    // This is intentionally a stub — replace with the chosen tool
    console.error(
      'No OpenAPI TypeScript generator configured.\n' +
        'Install one of:\n' +
        '  npm install -D openapi-typescript       (recommended)\n' +
        '  npm install -D @hey-api/openapi-ts\n' +
        'Or use a custom generator script.'
    );
    process.exit(1);
  } catch (e) {
    console.error(`Generator not available: ${e.message}`);
    process.exit(1);
  }
}

main();
