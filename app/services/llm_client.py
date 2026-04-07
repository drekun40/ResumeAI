"""LLM client abstraction with OpenAI and mock implementations."""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod

from app.core.config import settings

logger = logging.getLogger(__name__)


class BaseLLMClient(ABC):
    """Protocol every LLM backend must implement."""

    @abstractmethod
    def complete(self, system: str, user: str, temperature: float | None = None) -> str:
        """Return the model's text response."""
        ...


class OpenAIClient(BaseLLMClient):
    """Real OpenAI API client (synchronous)."""

    def __init__(self) -> None:
        from openai import OpenAI
        self._client = OpenAI(api_key=settings.openai_api_key)

    def complete(self, system: str, user: str, temperature: float | None = None) -> str:
        temp = temperature if temperature is not None else settings.llm_temperature
        try:
            response = self._client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temp,
                max_tokens=settings.llm_max_tokens,
                timeout=settings.llm_timeout,
            )
            content = response.choices[0].message.content or ""
            logger.debug("LLM response length: %d chars", len(content))
            return content
        except Exception:
            logger.exception("OpenAI API call failed")
            raise


class MockLLMClient(BaseLLMClient):
    """Deterministic mock that applies simple text transforms — no API needed.

    Used for testing and for running the app without an API key.
    """

    _REPLACEMENTS: list[tuple[str, str]] = [
        ("Responsible for", "Managed"),
        ("responsible for", "Managed"),
        ("Helped with", "Contributed to"),
        ("helped with", "contributed to"),
        ("Worked on", "Developed"),
        ("worked on", "developed"),
        ("Assisted with", "Supported"),
        ("assisted with", "supported"),
        ("Was involved in", "Participated in"),
    ]

    def complete(self, system: str, user: str, temperature: float | None = None) -> str:
        """Apply deterministic replacements to bullet text found in *user* prompt.

        Expects the user prompt to contain a JSON array of bullet objects.
        """
        logger.info("MockLLMClient: applying deterministic transforms")

        # Try to extract JSON from the user prompt
        try:
            start = user.index("[")
            end = user.rindex("]") + 1
            bullets = json.loads(user[start:end])
        except (ValueError, json.JSONDecodeError):
            # If it looks like a summary rewrite request
            if '"summary"' in user.lower() or "rewrite" in user.lower():
                return json.dumps({"rewritten": user.split("ORIGINAL SUMMARY:")[-1].strip()[:200]})
            return json.dumps([])

        result = []
        for item in bullets:
            original = item.get("original", item.get("text", ""))
            rewritten = original
            for old, new in self._REPLACEMENTS:
                rewritten = rewritten.replace(old, new)
            result.append({
                "index": item.get("index", 0),
                "original": original,
                "rewritten": rewritten,
            })

        return json.dumps(result)


def get_llm_client() -> BaseLLMClient:
    """Factory — returns a real client if an API key is configured, else mock."""
    if settings.openai_api_key and settings.openai_api_key != "sk-your-key-here":
        logger.info("Using OpenAI LLM client (model=%s)", settings.openai_model)
        return OpenAIClient()
    logger.warning("No OpenAI API key — falling back to MockLLMClient")
    return MockLLMClient()
