"""Provider interface: every LLM backend only has to turn a prompt into text.

JSON parsing and schema validation live in one place (``generate_structured``)
so swapping Gemini for Groq or Claude never changes the validation logic.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class ProviderError(RuntimeError):
    """Raised when a provider fails or keeps returning invalid JSON."""


class LLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    def complete(self, system: str, user: str, *, json_mode: bool = False) -> str:
        """Return the raw text answer for a system + user prompt."""

    def generate_structured(self, system: str, user: str, schema: type[T], retries: int = 1) -> T:
        """Ask for JSON matching ``schema``; re-ask with the error if it does not validate."""
        json_schema = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        system_full = (
            f"{system}\n\nRespond ONLY with a JSON object that validates against this "
            f"JSON Schema. No markdown, no commentary.\n{json_schema}"
        )
        prompt = user
        last_error: Exception | None = None
        for _ in range(retries + 1):
            raw = self.complete(system_full, prompt, json_mode=True)
            try:
                return schema.model_validate_json(_strip_fences(raw))
            except ValidationError as exc:
                last_error = exc
                prompt = (
                    f"{user}\n\nYour previous answer was invalid:\n{raw}\n\n"
                    f"Validation errors:\n{exc}\n\nReturn corrected JSON only."
                )
        raise ProviderError(f"{self.name}: invalid JSON after {retries + 1} attempts: {last_error}")


_FENCE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


def _strip_fences(text: str) -> str:
    return _FENCE.sub("", text).strip()
