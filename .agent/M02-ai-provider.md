# M02: AI Provider Abstraction and Structured Output Infrastructure

## Status
COMPLETE

## Goal
Build a provider-neutral, asynchronous AI infrastructure layer with structured output,
bounded retries, concurrency control, deterministic fake provider, and privacy-safe logging.
No network calls in tests. No real AI calls in this milestone.

## Dependencies
- M0: Repository Scaffold ✅
- M1: API Contracts & Code Generation ✅
- Python 3.12 ✅
- httpx (already in dependencies) ✅

## Current state (verified 2026-07-16)

- Config has: `ai_base_url`, `ai_api_key`, `ai_model`, `ai_timeout_seconds`, `ai_max_retries`
- Need to add: `ai_provider_mode`, `ai_connect_timeout_seconds`, `ai_retry_base_delay_seconds`,
  `ai_max_concurrent_requests`, `ai_supports_json_schema`, `ai_supports_json_object`
- No `apps/api/src/ai/` directory exists
- httpx 0.27.0 already installed
- 111 backend tests currently passing

## Scope

### In scope
- Provider-neutral async interface (`AIProvider`)
- Internal provider-neutral models (messages, requests, responses, token usage)
- OpenAI-compatible HTTP provider via `httpx`
- Provider error taxonomy (11 typed exceptions)
- Bounded retry with exponential backoff + jitter
- Async semaphore concurrency control
- `FakeAIProvider` with 15+ configurable scenarios
- Structured output service with JSON extraction + one repair attempt
- Provider factory based on `AI_PROVIDER_MODE`
- Privacy-safe structured logging
- Configuration validation at startup

### Explicit non-goals
- Real AI API calls
- Planning Agent prompts
- Project state machine
- Redis jobs
- SSE
- RAG
- Evaluation/replanning logic
- Frontend integration
- User persistence
- OpenAPI exposure of provider config

## Architecture

```
apps/api/src/ai/
├── __init__.py          # Public exports
├── provider.py          # AIProvider abstract base class
├── models.py            # Provider-neutral request/response models
├── errors.py            # Typed provider exceptions
├── compatible.py        # OpenAICompatibleProvider (httpx)
├── fake.py              # FakeAIProvider (scenario-driven)
├── structured.py        # Structured output + JSON repair
├── retry.py             # Retry policy + backoff
├── concurrency.py       # Async semaphore guard
├── factory.py           # Provider factory
├── logging.py           # Privacy-safe logging
└── testing.py           # Test utilities (shared scenarios)
```

## Configuration decisions

| Setting | Default | Validation |
|---------|---------|------------|
| AI_PROVIDER_MODE | fake | fake or compatible |
| AI_BASE_URL | https://api.openai.com/v1 | URL format in compatible mode |
| AI_API_KEY | "" | Required in compatible mode |
| AI_MODEL | gpt-4o | Non-empty in compatible mode |
| AI_TIMEOUT_SECONDS | 120 | 1–600 |
| AI_CONNECT_TIMEOUT_SECONDS | 10 | 1–60 |
| AI_MAX_RETRIES | 2 | 0–5 |
| AI_RETRY_BASE_DELAY_SECONDS | 1.0 | 0.1–30.0 |
| AI_MAX_CONCURRENT_REQUESTS | 5 | 1–50 |
| AI_SUPPORTS_JSON_SCHEMA | true | bool |
| AI_SUPPORTS_JSON_OBJECT | true | bool |

## Error taxonomy

All errors extend `AIProviderError(code, message, retryable, status_code?, provider_request_id?)`:

- AIAuthenticationError (401)
- AIAuthorizationError (403)
- AIRateLimitError (429)
- AITimeoutError
- AIConnectionError
- AIUnavailableError (502/503/504)
- AIInvalidRequestError (400)
- AIInvalidResponseError
- AIStructuredOutputError
- AIRetryExhaustedError

Errors never include: API keys, auth headers, full prompts, full responses, stack traces.

## Retry policy

Retryable: ConnectionError, TimeoutException, 429, 502, 503, 504.
Not retryable: 400, 401, 403, schema failures, cancellation.
Backoff: `delay = base * (2 ** (attempt-1)) * (0.75 + random() * 0.5)`.
Max attempts configurable, bounded to 5.

## Test strategy

All tests use `httpx.MockTransport` or `FakeAIProvider`. No real HTTP.
- Configuration tests: validation, secrets handling
- Compatible provider: request building, response parsing, error mapping
- Retry tests: backoff, exhaustion, non-retryable errors
- Structured output: extraction, parsing, repair
- Fake provider: every scenario, determinism, isolation
- Concurrency: semaphore enforcement, cancellation safety

## Affected files

### New files
- [ ] `.agent/M02-ai-provider.md`
- [x] `apps/api/src/ai/__init__.py`
- [x] `apps/api/src/ai/provider.py`
- [x] `apps/api/src/ai/models.py`
- [x] `apps/api/src/ai/errors.py`
- [x] `apps/api/src/ai/compatible.py`
- [x] `apps/api/src/ai/fake.py`
- [x] `apps/api/src/ai/structured.py`
- [x] `apps/api/src/ai/retry.py`
- [x] `apps/api/src/ai/concurrency.py`
- [x] `apps/api/src/ai/factory.py`
- [x] `apps/api/src/ai/logging.py`
- [x] `apps/api/src/ai/testing.py`
- [x] `apps/api/tests/ai/__init__.py`
- [x] `apps/api/tests/ai/test_config.py`
- [x] `apps/api/tests/ai/test_compatible.py`
- [x] `apps/api/tests/ai/test_retry.py`
- [x] `apps/api/tests/ai/test_structured.py`
- [x] `apps/api/tests/ai/test_fake.py`
- [x] `apps/api/tests/ai/test_concurrency.py`
- [x] `apps/api/tests/ai/test_models.py`

### Modified files
- [ ] `apps/api/src/config.py` — add new AI settings
- [ ] `apps/api/pyproject.toml` — no new deps needed (httpx already present)
- [ ] `.env.example` — add new AI settings
- [ ] `docs/ARCHITECTURE.md` — add AD-016 through AD-021
- [ ] `docs/IMPLEMENTATION_PLAN.md` — mark M2 progress
- [ ] `docs/PRIVACY.md` — clarify AI provider disclosure
- [ ] `README.md` — fake mode instructions

## Verification commands
```text
ruff check apps/api/src apps/api/tests
python -m pytest apps/api/tests/ai -v
python -m pytest apps/api/tests -v
make openapi
```

## Acceptance criteria
- [ ] AIProvider ABC with generate() and generate_structured()
- [ ] OpenAICompatibleProvider via httpx
- [ ] FakeAIProvider with 15+ scenarios
- [ ] Configuration validated at startup
- [ ] Secrets excluded from repr, errors, logs
- [ ] Transient retries bounded; non-retryable not retried
- [ ] Concurrency bounded and tested
- [ ] Structured Pydantic output with JSON extraction
- [ ] One bounded repair attempt
- [ ] All tests offline and deterministic
- [ ] Public endpoints remain truthful 501 stubs
- [ ] Privacy-safe logging implemented
- [ ] All runnable checks pass
