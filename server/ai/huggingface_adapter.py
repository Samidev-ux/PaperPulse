"""A hosted chat model (Hugging Face or OpenAI-compatible) behind the IAIService interface."""

import json
from typing import Any

from huggingface_hub import InferenceClient

from server.ai.base import AIError, IAIService, Summary
from server.ai.prompts import CATEGORY_PROMPT, SUMMARY_PROMPT, paper_text

SUMMARY_KEYS = ("problem", "approach", "result")
MAX_ANSWER_TOKENS = 1000  # reasoning models spend part of this before answering


class HuggingFaceAdapter(IAIService):
    def __init__(self, client: InferenceClient, model: str) -> None:
        self._client = client
        self._model = model

    def summarize(self, title: str, abstract: str) -> Summary:
        answer = self._ask(SUMMARY_PROMPT, paper_text(title, abstract))
        lines = [str(answer.get(key, "")).strip() for key in SUMMARY_KEYS]
        if not all(lines):
            raise AIError("The summary is missing a part.")
        parts = zip(SUMMARY_KEYS, lines, strict=True)
        return Summary("\n".join(f"{key.title()}: {line}" for key, line in parts), by_ai=True)

    def choose_category(self, title: str, abstract: str, categories: list[str]) -> str | None:
        question = f"Categories: {', '.join(categories)}\n{paper_text(title, abstract)}"
        chosen = self._ask(CATEGORY_PROMPT, question).get("category")
        if chosen not in categories:
            raise AIError(f"The model chose an unknown category: {chosen!r}.")
        return str(chosen)

    def _ask(self, instructions: str, question: str) -> dict[str, Any]:
        messages = [
            {"role": "system", "content": instructions},
            {"role": "user", "content": question},
        ]
        try:
            reply = self._client.chat_completion(
                messages, model=self._model, max_tokens=MAX_ANSWER_TOKENS
            )
            content = reply.choices[0].message.content or ""
        except Exception as error:  # third-party boundary: any failure means "no AI answer"
            raise AIError(f"The AI provider failed: {type(error).__name__}.") from error
        return _json_object(content)


def _json_object(text: str) -> dict[str, Any]:
    """Read the JSON object in the reply, ignoring any text or code fence around it."""
    start, end = text.find("{"), text.rfind("}")
    try:
        value = json.loads(text[start : end + 1])
    except ValueError as error:
        raise AIError("The model did not reply with JSON.") from error
    if not isinstance(value, dict):
        raise AIError("The model did not reply with a JSON object.")
    return value
