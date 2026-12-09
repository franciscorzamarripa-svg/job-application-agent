"""Optional Claude backend. Not needed to run the project (the API is paid).

Plug it in later with ``LLM_PROVIDER=anthropic`` and ``ANTHROPIC_API_KEY``.
"""

from __future__ import annotations

import os

import httpx

from .base import LLMProvider, ProviderError


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: float = 60):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
        self.timeout = timeout

    def complete(self, system: str, user: str, *, json_mode: bool = False) -> str:
        try:
            resp = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": self.model,
                    "max_tokens": 2048,
                    "system": system,
                    "messages": [{"role": "user", "content": user}],
                },
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"anthropic: {exc.__class__.__name__}") from exc
        if resp.status_code != 200:
            raise ProviderError(f"anthropic HTTP {resp.status_code}: {resp.text[:300]}")
        blocks = resp.json().get("content", [])
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
