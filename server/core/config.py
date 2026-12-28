"""Application settings, loaded from environment variables and the .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configurable values. Nothing here is hard-coded elsewhere."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    database_url: str = "sqlite:///./paperpulse.db"
    web_build_dir: Path = Path(__file__).parents[2] / "web" / "dist"

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 120
    login_attempt_limit: int = 5
    login_lock_minutes: int = 15

    seed_admin_username: str = "admin"
    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = ""  # required by scripts.seed

    arxiv_base_url: str = "https://export.arxiv.org/api/query"
    semantic_scholar_base_url: str = "https://api.semanticscholar.org/graph/v1"
    semantic_scholar_api_key: str = ""

    http_timeout_seconds: float = 20.0
    http_max_retries: int = 3
    http_min_interval_seconds: float = 3.0
    http_citation_min_interval_seconds: float = 1.0
    http_backoff_base_seconds: float = 2.0

    fetch_page_size: int = 50
    fetch_max_pages_per_category: int = 40
    fetch_default_lookback_days: int = 7  # also the backfill for a new category
    fetch_overlap_days: int = 4
    fetch_lock_seconds: int = 90  # renewed while a fetch runs
    citation_refresh_per_run: int = 500
    summary_refresh_per_run: int = 100
    scheduler_enabled: bool = True  # false for an offline demo
    fetch_schedule_hour: int = 7  # UTC
    fetch_schedule_minute: int = 0

    # Empty key: no AI, rules only. HF_API_TOKEN is the older name and still works.
    ai_api_key: str = Field("", validation_alias=AliasChoices("ai_api_key", "hf_api_token"))
    ai_base_url: str = ""  # empty: Hugging Face; otherwise any OpenAI-compatible API
    ai_model: str = "Qwen/Qwen2.5-7B-Instruct"
    ai_timeout_seconds: float = 20.0
    ai_failure_limit: int = 3
    ai_max_calls_per_run: int = 200

    smtp_host: str = "localhost"  # MailHog by default
    smtp_port: int = 1025
    smtp_sender: str = "alerts@paperpulse.local"
    smtp_timeout_seconds: float = 10.0
    smtp_username: str = ""  # empty: no login
    smtp_password: str = ""
    smtp_starttls: bool = False

    relevance_weight_rating: float = 0.4
    relevance_weight_likes: float = 0.2
    relevance_weight_citations: float = 0.2
    relevance_weight_recency: float = 0.2

    source_failure_limit: int = 5
    source_pause_hours: int = 6


@lru_cache
def get_settings() -> Settings:
    """Return the settings, read once per process."""
    return Settings()
