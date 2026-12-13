import json

import httpx
import pytest

from schema_matching_tool.dataset import bundled_cases
from schema_matching_tool.providers.chat import ProviderError
from schema_matching_tool.providers.factory import MissingCredential, build_provider
from schema_matching_tool.providers.gemini import GeminiProvider
from schema_matching_tool.providers.groq import GroqProvider
from schema_matching_tool.providers.http import RateLimited

CASE = bundled_cases()[0]
MAPPING = {
    "matches": [
        {
            "source": "customers.email",
            "target": "party.email_address",
            "confidence": 0.95,
            "rationale": "both store the customer email",
        }
    ]
}


def test_gemini_sends_the_key_as_a_header() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "key=" not in str(request.url)
        assert request.headers["x-goog-api-key"] == "gem-test"
        assert request.url.path.endswith("/models/gemini-test:generateContent")
        body = json.loads(request.content)
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": json.dumps(MAPPING)}]}}]},
        )

    provider = GeminiProvider("gem-test", "gemini-test", client=httpx.Client(transport=httpx.MockTransport(handler)))
    result = provider.match(CASE)
    assert result.matches[0].confidence == 0.95


def test_groq_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://api.groq.com/openai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer gsk-test"
        body = json.loads(request.content)
        assert body["model"] == "openai/gpt-oss-120b"
        assert body["reasoning_effort"] == "low"
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(MAPPING)}}]})

    provider = build_provider(
        "groq",
        env={"GROQ_API_KEY": "gsk-test"},
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert isinstance(provider, GroqProvider)
    assert provider.match(CASE).pairs() == {("customers.email", "party.email_address")}


def test_ollama_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "http://localhost:9999/api/chat"
        body = json.loads(request.content)
        assert body["model"] == "gpt-oss:20b"
        assert body["think"] == "low"
        assert body["format"] == "json"
        assert body["options"]["num_ctx"] >= 8192
        return httpx.Response(200, json={"message": {"content": json.dumps(MAPPING)}, "eval_count": 42})

    provider = build_provider(
        "ollama",
        env={"OLLAMA_URL": "http://localhost:9999/"},
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert provider.match(CASE).pairs() == {("customers.email", "party.email_address")}
    assert provider.last_stats["eval_count"] == 42


def test_rate_limit_carries_retry_after() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"retry-after": "7"}, json={"error": {"message": "slow down"}})

    provider = GroqProvider("gsk-test", client=httpx.Client(transport=httpx.MockTransport(handler)))
    with pytest.raises(RateLimited) as caught:
        provider.match(CASE)
    assert caught.value.retry_after == 7.0


def test_http_error_includes_the_provider_message() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "invalid api key"}})

    provider = GroqProvider("gsk-test", client=httpx.Client(transport=httpx.MockTransport(handler)))
    with pytest.raises(ProviderError, match="invalid api key"):
        provider.match(CASE)


def test_missing_key_names_the_env_var() -> None:
    with pytest.raises(MissingCredential) as caught:
        build_provider("groq", env={})
    assert caught.value.env_var == "GROQ_API_KEY"


def test_gemini_accepts_google_api_key() -> None:
    provider = build_provider("gemini", env={"GOOGLE_API_KEY": "from-google"})
    assert isinstance(provider, GeminiProvider)
    provider.close()
