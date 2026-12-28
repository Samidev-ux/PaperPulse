from types import SimpleNamespace
from typing import Any

import pytest

from server.ai.base import AIError, IAIService, Summary
from server.ai.fallback import RuleBasedFallback
from server.ai.huggingface_adapter import HuggingFaceAdapter
from server.ai.resilient import ResilientAIService
from server.core.config import Settings


class FakeClient:
    def __init__(self, reply: str) -> None:
        self._reply = reply

    def chat_completion(self, messages: list[Any], **_options: Any) -> Any:
        message = SimpleNamespace(content=self._reply)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class DownService(IAIService):
    calls = 0

    def summarize(self, title: str, abstract: str) -> Summary:
        self.calls += 1
        raise AIError("down")

    def choose_category(self, title: str, abstract: str, categories: list[str]) -> str | None:
        raise AIError("down")


def adapter(reply: str) -> HuggingFaceAdapter:
    return HuggingFaceAdapter(FakeClient(reply), "model")  # type: ignore[arg-type]


def test_summary_is_read_from_fenced_json() -> None:
    reply = '```json\n{"problem": "P.", "approach": "A.", "result": "R."}\n```'
    expected = Summary("Problem: P.\nApproach: A.\nResult: R.", by_ai=True)
    assert adapter(reply).summarize("t", "a") == expected


@pytest.mark.parametrize("reply", ["not json", "[1]", '{"problem": "only"}'])
def test_unusable_summary_is_an_error(reply: str) -> None:
    with pytest.raises(AIError):
        adapter(reply).summarize("t", "a")


def test_unknown_category_is_an_error() -> None:
    with pytest.raises(AIError):
        adapter('{"category": "Cooking"}').choose_category("t", "a", ["NLP"])


def test_fallback_takes_the_first_three_sentences() -> None:
    summary = RuleBasedFallback().summarize("t", "One. Two. Three. Four.")
    assert summary == Summary("One.\nTwo.\nThree.", by_ai=False)


def test_provider_is_not_called_again_after_repeated_failures() -> None:
    down = DownService()
    service = ResilientAIService(down, RuleBasedFallback(), failure_limit=2, call_limit=10)

    answers = [service.summarize("t", "Short.").text for _ in range(5)]

    assert answers == ["Short."] * 5
    assert down.calls == 2


def test_the_older_token_name_still_works(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.setenv("HF_API_TOKEN", "hf_old")

    assert Settings(_env_file=None, jwt_secret="x" * 32).ai_api_key == "hf_old"
