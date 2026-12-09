"""Pick a provider by name, with automatic fallback to the next free one."""

from __future__ import annotations

import os

from .base import LLMProvider, ProviderError


def _build(name: str) -> LLMProvider:
    if name == "gemini":
        from .gemini import GeminiProvider

        return GeminiProvider()
    if name == "groq":
        from .openai_compatible import GroqProvider

        return GroqProvider()
    if name == "anthropic":
        from .anthropic import AnthropicProvider

        return AnthropicProvider()
    if name == "fake":
        from .fake import FakeProvider

        return FakeProvider()
    raise ProviderError(f"Unknown provider '{name}'")


class FallbackProvider(LLMProvider):
    """Try each provider in order; useful when a free tier hits its rate limit."""

    name = "fallback"

    def __init__(self, providers: list[LLMProvider]):
        if not providers:
            raise ProviderError("No LLM provider configured. Set GEMINI_API_KEY or GROQ_API_KEY.")
        self.providers = providers
        self.last_used: str | None = None  # name of the provider that answered last

    def complete(self, system: str, user: str, *, json_mode: bool = False) -> str:
        errors = []
        for p in self.providers:
            try:
                answer = p.complete(system, user, json_mode=json_mode)
                self.last_used = p.name
                return answer
            except ProviderError as exc:
                errors.append(str(exc))
        raise ProviderError(" | ".join(errors))


def get_provider(names: str | None = None) -> LLMProvider:
    """Build providers from ``LLM_PROVIDER`` (comma-separated, default ``gemini,groq``).

    Providers whose API key is missing are skipped silently.
    """
    names = names or os.getenv("LLM_PROVIDER", "gemini,groq")
    built = []
    for n in (x.strip() for x in names.split(",") if x.strip()):
        try:
            built.append(_build(n))
        except ProviderError:
            continue
    return built[0] if len(built) == 1 else FallbackProvider(built)


__all__ = ["LLMProvider", "ProviderError", "FallbackProvider", "get_provider"]
