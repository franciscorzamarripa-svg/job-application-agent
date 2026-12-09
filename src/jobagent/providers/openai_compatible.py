"""Any OpenAI-compatible chat endpoint. Groq (free tier) is the default."""

from __future__ import annotations

import os

import httpx

from .base import LLMProvider, ProviderError


class OpenAICompatibleProvider(LLMProvider):
    name = "openai-compatible"

    def __init__(self, base_url: str, api_key: str | None, model: str, timeout: float = 60):
        if not api_key:
            raise ProviderError(f"{self.name}: API key is not set")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete(self, system: str, user: str, *, json_mode: bool = False) -> str:
        payload: dict = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"{self.name}: {exc.__class__.__name__}") from exc
        if resp.status_code != 200:
            raise ProviderError(f"{self.name} HTTP {resp.status_code}: {resp.text[:300]}")
        try:
            return resp.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"{self.name}: unexpected response {resp.text[:300]}") from exc


class GroqProvider(OpenAICompatibleProvider):
    name = "groq"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        super().__init__(
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key or os.getenv("GROQ_API_KEY"),
            model=model or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        )
