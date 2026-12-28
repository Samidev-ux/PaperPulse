"""Builds the AI service from settings."""

from huggingface_hub import InferenceClient

from server.ai.base import IAIService
from server.ai.fallback import RuleBasedFallback
from server.ai.huggingface_adapter import HuggingFaceAdapter
from server.ai.resilient import ResilientAIService
from server.core.config import Settings


def build_ai_service(settings: Settings) -> IAIService:
    """Without an API token the rules are used alone. Build one per fetch run."""
    fallback = RuleBasedFallback()
    if not settings.ai_api_key:
        return fallback
    client = InferenceClient(
        base_url=settings.ai_base_url or None,
        api_key=settings.ai_api_key,
        timeout=settings.ai_timeout_seconds,
    )
    return ResilientAIService(
        HuggingFaceAdapter(client, settings.ai_model),
        fallback,
        failure_limit=settings.ai_failure_limit,
        call_limit=settings.ai_max_calls_per_run,
    )
