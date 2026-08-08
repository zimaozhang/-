.PHONY: setup dev lint typecheck test e2e docker-up docker-down openapi contracts contracts-check

# ── Dependency setup ──────────────────────────────────────────

setup:
	@echo "==> Installing Python dependencies..."
	cd apps/api && pip install -e ".[dev]"
	@echo "==> Installing Node dependencies..."
	cd apps/web && npm install
	cd packages/contracts && npm install
	@echo "==> Setup complete."

# ── Development ────────────────────────────────────────────────

dev:
	@echo "==> Starting backend (port 8000)..."
	cd apps/api && PYTHONPATH=. uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload &
	@echo "==> Starting frontend (port 3000)..."
	cd apps/web && npm run dev

# ── OpenAPI & Contracts ────────────────────────────────────────

openapi:
	@echo "==> Exporting OpenAPI schema..."
	cd apps/api && PYTHONPATH=. python -m src.openapi

contracts:
	@echo "==> Generating TypeScript API types..."
	cd packages/contracts && npm run generate

contracts-check:
	@echo "==> Checking contracts are up-to-date..."
	cd packages/contracts && npm run check

# ── Linting ────────────────────────────────────────────────────

lint:
	@echo "==> Linting Python..."
	cd apps/api && ruff check src/ tests/
	@echo "==> Linting TypeScript..."
	cd apps/web && npm run lint
	cd packages/contracts && npm run lint

# ── Type checking ──────────────────────────────────────────────

typecheck:
	@echo "==> Type checking frontend..."
	cd apps/web && npm run typecheck
	@echo "==> Type checking contracts..."
	cd packages/contracts && npm run typecheck

# ── Testing ────────────────────────────────────────────────────

test:
	@echo "==> Running Python tests..."
	cd apps/api && python -m pytest tests/ -v
	@echo "==> Running frontend tests..."
	cd apps/web && npm run test

e2e:
	@echo "==> Running E2E tests..."
	cd apps/web && npm run e2e

# ── Docker infrastructure ──────────────────────────────────────

docker-up:
	docker-compose -f infra/docker-compose.yml up -d
	@echo "==> Infrastructure started."
	@echo "    PostgreSQL: localhost:5432"
	@echo "    Redis:      localhost:6379"
	@echo "    Qdrant:     localhost:6333"

docker-down:
	docker-compose -f infra/docker-compose.yml down
	@echo "==> Infrastructure stopped."
