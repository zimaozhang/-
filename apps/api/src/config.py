from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 用绝对路径定位 .env，避免依赖启动命令的当前工作目录。
# config.py 位于 apps/api/src/，.env 位于 apps/api/.env。
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_env: str = "development"
    api_log_level: str = "info"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000"]

    # ── AI Provider ───────────────────────────────────────────

    ai_provider_mode: str = "fake"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o"
    ai_timeout_seconds: int = 120
    ai_connect_timeout_seconds: int = 10
    ai_max_retries: int = 2
    ai_retry_base_delay_seconds: float = 1.0
    ai_max_concurrent_requests: int = 5
    ai_supports_json_schema: bool = True
    ai_supports_json_object: bool = True

    # PostgreSQL
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "doneai"
    postgres_password: str = "doneai_dev"
    postgres_db: str = "doneai"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_job_ttl_seconds: int = 3600

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "doneai_knowledge"

    # ── Jobs ──────────────────────────────────────────────────

    job_ttl_seconds: int = 3600
    job_max_count: int = 1000
    job_event_buffer_size: int = 200
    workflow_mode: str = "fake"

    # ── Planning ────────────────────────────────────────────────

    planning_max_stages: int = 5
    planning_max_tasks: int = 30
    planning_max_total_minutes: int = 2400
    # 总模型调用预算，需覆盖 agent 检索循环（联网/知识库搜索）+ 五个规划阶段（含 spec）。
    planning_max_calls: int = 20
    planning_context_version: str = "1.1.0"

    # ── Web search ─────────────────────────────────────────────

    web_search_provider: str = "none"  # none | tavily
    web_search_api_key: str = ""
    web_search_max_results: int = 5

    # ── Observability (LangSmith) ────────────────────────────────
    # 默认关闭：开启后会把 prompt / 响应 / 元数据导出到 LangSmith（SaaS 或自建），
    # 属数据出境，需显式 opt-in 并配置 key。测试环境保持关闭（不调用外部服务）。
    langsmith_enabled: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "doneai"
    langsmith_endpoint: str = ""  # 可选：自建 LangSmith 的 URL

    # Admin
    admin_token: str = "dev-admin-token"


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
