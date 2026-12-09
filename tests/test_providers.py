import httpx
import pytest
import respx

from jobagent.providers import FallbackProvider, get_provider
from jobagent.providers.base import LLMProvider, ProviderError
from jobagent.providers.gemini import GeminiProvider
from jobagent.providers.openai_compatible import GroqProvider
from jobagent.schemas import CandidateProfile


class Scripted(LLMProvider):
    name = "scripted"

    def __init__(self, answers):
        self.answers = list(answers)
        self.prompts = []

    def complete(self, system, user, *, json_mode=False):
        self.prompts.append(user)
        return self.answers.pop(0)


def test_valid_json_is_parsed_and_fences_stripped():
    p = Scripted(['```json\n{"skills": ["Python"]}\n```'])
    out = p.generate_structured("sys", "cv", CandidateProfile)
    assert out.skills == ["Python"]


def test_invalid_json_triggers_one_retry_with_the_error():
    p = Scripted(['{"years_experience": -3}', '{"years_experience": 3}'])
    out = p.generate_structured("sys", "cv", CandidateProfile)
    assert out.years_experience == 3
    assert "Validation errors" in p.prompts[1]


def test_gives_up_after_retries():
    p = Scripted(["not json", "still not json"])
    with pytest.raises(ProviderError):
        p.generate_structured("sys", "cv", CandidateProfile)


@respx.mock
def test_gemini_request_shape():
    route = respx.post(url__regex=r".*generativelanguage.*:generateContent").mock(
        return_value=httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "{}"}]}}]})
    )
    out = GeminiProvider(api_key="k", model="m").complete("s", "u", json_mode=True)
    assert out == "{}"
    sent = route.calls[0].request
    assert sent.headers["x-goog-api-key"] == "k"
    assert b'"responseMimeType":"application/json"' in sent.content


@respx.mock
def test_groq_request_shape():
    route = respx.post("https://api.groq.com/openai/v1/chat/completions").mock(
        return_value=httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})
    )
    assert GroqProvider(api_key="k", model="m").complete("s", "u") == "hi"
    assert route.calls[0].request.headers["authorization"] == "Bearer k"


@respx.mock
def test_fallback_uses_next_provider_on_rate_limit():
    respx.post(url__regex=r".*generativelanguage.*").mock(return_value=httpx.Response(429, text="quota"))
    respx.post("https://api.groq.com/openai/v1/chat/completions").mock(
        return_value=httpx.Response(200, json={"choices": [{"message": {"content": "from groq"}}]})
    )
    fb = FallbackProvider([GeminiProvider(api_key="a", model="m"), GroqProvider(api_key="b", model="m")])
    assert fb.complete("s", "u") == "from groq"
    assert fb.last_used == "groq"


def test_get_provider_skips_providers_without_keys(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert get_provider("gemini,fake").name == "fake"
    with pytest.raises(ProviderError):
        get_provider("gemini,groq")


@respx.mock
def test_gemini_falls_back_to_next_model_when_busy():
    respx.post(url__regex=r".*/models/big:generateContent").mock(return_value=httpx.Response(503))
    respx.post(url__regex=r".*/models/lite:generateContent").mock(
        return_value=httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "ok"}]}}]})
    )
    assert GeminiProvider(api_key="k", model="big,lite").complete("s", "u") == "ok"


@respx.mock
def test_network_errors_become_provider_errors():
    respx.post(url__regex=r".*generativelanguage.*").mock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(ProviderError):
        GeminiProvider(api_key="k", model="m").complete("s", "u")
