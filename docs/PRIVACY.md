# DoneAI Privacy Policy & Data Handling

## Principle

DoneAI is **anonymous by design**. You do not need an account. We do not collect your name, email, phone number, location, or any other identifying information. Your projects, goals, plans, submissions, and evaluations live in your browser and never touch a persistent server database.

## Data Inventory

### What Stays in Your Browser (IndexedDB)

| Data | Storage | Duration |
|------|---------|----------|
| Project metadata (title, category, status) | IndexedDB | Until you delete it |
| Full plan (stages, tasks, dependencies) | IndexedDB | Until you delete it |
| Task submissions (text, code, URLs) | IndexedDB | Until you delete it |
| AI evaluations and feedback | IndexedDB | Until you delete it |
| Progress state (completed tasks, scores) | IndexedDB | Until you delete it |

**You control this data.** You can export it as JSON or delete it permanently at any time from within the application.

### What Passes Through the Server (Temporarily)

When you create a plan, submit work for evaluation, or request a replan, the relevant text is sent to our server for processing. The server:

| Action | Duration | Storage |
|--------|----------|---------|
| Receives your goal/submission text | Duration of the request | In-memory only |
| Runs PII detection and redaction | Duration of the request | In-memory only |
| Forwards redacted text to the AI provider | Duration of the AI call | Not stored by us |
| Streams the response back to you | Duration of the stream | Not stored by us |
| Temporary job state in Redis | Configurable TTL (default 1 hour) | Redis only, auto-expires |

**The server never writes your goal, plan, submission, or evaluation text to a database or disk.**

### What the Server Stores Permanently

| Data | Storage | Purpose |
|------|---------|---------|
| Public knowledge source metadata | PostgreSQL | Titles, URLs, publishers, retrieval dates for citation |
| Knowledge vector embeddings | Qdrant | Semantic search over curated public content |

None of this is user data — it is public reference material used to improve plan quality.

## AI API Disclosure

DoneAI sends your goal and submission text to a third-party AI provider (configurable via `AI_BASE_URL`; defaults to OpenAI's API). This is necessary to generate plans, evaluate submissions, and adapt tasks.

**Important:** We do not control the AI provider's data handling. By default, OpenAI's API does not use data submitted via the API for model training, but this policy can change. Review the AI provider's own data usage policy for current terms. Never submit text containing confidential, proprietary, or personally identifying information.

DoneAI runs PII detection and redaction before sending text to the AI provider, but this is a best-effort safety measure — it is not foolproof. You are responsible for what you submit.

## PII Detection

Before any text is sent to the AI provider, the server scans for:

- Email addresses
- Phone numbers
- Physical addresses
- Social security numbers and similar identifiers
- Credit card numbers
- IP addresses
- Common name patterns in context that suggest real identity

Detected PII is redacted (replaced with `[REDACTED]`) before the text reaches the AI provider. You will see a warning if PII was detected in your submission.

## Logging Policy

The server logs:

- Request method, path, and status code
- Response time
- Error types and messages (for debugging)
- PII detection events (count only, not content)

The server **never** logs:

- Complete prompts sent to AI providers
- Goals, plans, submissions, or evaluation text
- AI model responses
- API keys or authorization headers
- IP addresses or user-agent strings (beyond what the runtime logs by default, which is configurable)

## Retention Policy

| Data | Retention |
|------|-----------|
| Browser IndexedDB | Until you delete it or clear browser storage |
| Redis job state | Auto-expires after TTL (default 1 hour) |
| Server logs | 30 days (configurable) |
| PostgreSQL knowledge metadata | Indefinite (public data only) |
| Qdrant vectors | Indefinite (public data only) |

## User Deletion

Since DoneAI has no accounts and stores all your project data in your browser:

- **Delete a project:** Use the delete button in the project view. All associated local data is removed immediately.
- **Clear all data:** Clear your browser's site data for DoneAI. This removes all IndexedDB data.
- **Server-side data:** There is nothing to delete. Your data was never stored on the server.

## Third-Party Services

DoneAI's server depends on:

| Service | Purpose | Data Exposure |
|---------|---------|---------------|
| AI Provider (OpenAI-compatible API) | Plan generation, evaluation, replanning | Redacted goal/submission text, system prompts |
| PostgreSQL | Public knowledge metadata | No user data |
| Redis | Temporary job coordination | Job IDs, status flags (TTL'd) |
| Qdrant | Vector search | Embedding vectors of public content only |

## Changes

This privacy document describes the MVP. Any change to data handling will be reflected in this document and in the application's privacy notice.

## Contact

This is an MVP. For privacy questions, refer to the repository maintainers.

---

**Summary:** Your projects live in your browser. We process text temporarily to call AI services. We redact PII before it leaves our server. Nothing you write is stored on our servers. You can delete everything by clearing your browser data.
