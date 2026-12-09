"""Google Gemini via the REST API (free tier from Google AI Studio)."""

from __future__ import annotations

import os
import time

import httpx

from .base import LLMProvider, ProviderError

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: float = 25):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ProviderError("GEMINI_API_KEY is not set")
        # Comma-separated list: if a model is overloaded (429/503) the next one is tried.
        models = model or os.getenv(
            "GEMINI_MODEL", "gemini-flash-lite-latest,gemini-3.5-flash-lite,gemini-flash-latest"
        )
        self.models = [m.strip() for m in models.split(",") if m.strip()]
        self.timeout = timeout

    def complete(self, system: str, user: str, *, json_mode: bool = False) -> str:
        payload: dict = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.2},
        }
        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"
        errors = []
        # Two passes over the model list: free-tier 503s are usually short spikes.
        for attempt, model in enumerate(self.models * 2):
            if attempt == len(self.models):
                time.sleep(2)
            try:
                resp = httpx.post(
                    API_URL.format(model=model),
                    headers={"x-goog-api-key": self.api_key},
                    json=payload,
                    timeout=self.timeout,
                )
            except httpx.HTTPError as exc:
                errors.append(f"{model}: {exc.__class__.__name__}")
                continue
            if resp.status_code in (429, 500, 503):
                errors.append(f"{model}: HTTP {resp.status_code}")
                continue
            if resp.status_code != 200:
                raise ProviderError(f"gemini {model} HTTP {resp.status_code}: {resp.text[:300]}")
            return self._text(resp)
        raise ProviderError("gemini: all models busy or unreachable (" + "; ".join(errors) + ")")

    @staticmethod
    def _text(resp: httpx.Response) -> str:
        try:
            parts = resp.json()["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"gemini: unexpected response {resp.text[:300]}") from exc
