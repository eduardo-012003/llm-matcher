"""Construct a provider by name."""

from __future__ import annotations

import os

import httpx

from schema_matching_tool.providers.anthropic import DEFAULT_MODEL as ANTHROPIC_MODEL
from schema_matching_tool.providers.anthropic import AnthropicProvider
from schema_matching_tool.providers.baseline import BaselineProvider
from schema_matching_tool.providers.chat import ProviderError
from schema_matching_tool.providers.gemini import DEFAULT_MODEL as GEMINI_MODEL
from schema_matching_tool.providers.gemini import GeminiProvider
from schema_matching_tool.providers.groq import DEFAULT_MODEL as GROQ_MODEL
from schema_matching_tool.providers.groq import GroqProvider
from schema_matching_tool.providers.ollama import DEFAULT_MODEL as OLLAMA_MODEL
from schema_matching_tool.providers.ollama import DEFAULT_URL as OLLAMA_URL
from schema_matching_tool.providers.ollama import OllamaProvider
from schema_matching_tool.providers.openai import DEFAULT_MODEL as OPENAI_MODEL
from schema_matching_tool.providers.openai import OpenAIProvider

LLM_PROVIDERS = ("openai", "anthropic", "gemini", "groq")
LOCAL_PROVIDERS = ("ollama",)
ALL_PROVIDERS = ("baseline", *LLM_PROVIDERS, *LOCAL_PROVIDERS)

Provider = BaselineProvider | OpenAIProvider | AnthropicProvider | GeminiProvider | GroqProvider | OllamaProvider


class MissingCredential(ProviderError):
    """The selected provider needs an API key that is not set."""

    def __init__(self, provider: str, env_var: str) -> None:
        self.provider = provider
        self.env_var = env_var
        super().__init__(f"{provider} requires {env_var}")


def provider_status(env: dict[str, str] | None = None) -> list[tuple[str, str]]:
    """Return ``(name, ready-or-reason)`` for every built-in provider."""

    values = os.environ if env is None else env
    rows = [("baseline", "ready")]
    for name in LLM_PROVIDERS:
        env_var = _env_var(name)
        key = _lookup_key(name, values)
        rows.append((name, "ready" if key else f"missing {env_var}"))
    rows.append(("ollama", f"local, {values.get('OLLAMA_URL') or OLLAMA_URL}"))
    return rows


def build_provider(
    name: str,
    *,
    env: dict[str, str] | None = None,
    client: httpx.Client | None = None,
    timeout: float = 90,
    model: str | None = None,
) -> Provider:
    values = os.environ if env is None else env
    if name == "baseline":
        return BaselineProvider()
    if name == "openai":
        return OpenAIProvider(
            _require_key(name, values),
            model or values.get("OPENAI_MODEL") or OPENAI_MODEL,
            client=client,
            timeout=timeout,
        )
    if name == "anthropic":
        return AnthropicProvider(
            _require_key(name, values),
            model or values.get("ANTHROPIC_MODEL") or ANTHROPIC_MODEL,
            client=client,
            timeout=timeout,
        )
    if name == "gemini":
        return GeminiProvider(
            _require_key(name, values),
            model or values.get("GEMINI_MODEL") or GEMINI_MODEL,
            client=client,
            timeout=timeout,
        )
    if name == "groq":
        return GroqProvider(
            _require_key(name, values),
            model or values.get("GROQ_MODEL") or GROQ_MODEL,
            client=client,
            timeout=timeout,
        )
    if name == "ollama":
        return OllamaProvider(
            model or values.get("OLLAMA_MODEL") or OLLAMA_MODEL,
            base_url=values.get("OLLAMA_URL") or OLLAMA_URL,
            client=client,
            timeout=max(timeout, 600),
        )
    known = ", ".join(ALL_PROVIDERS)
    raise ProviderError(f"Unknown provider {name!r}. Choose from: {known}")


def _require_key(name: str, env: dict[str, str]) -> str:
    key = _lookup_key(name, env)
    if not key:
        raise MissingCredential(name, _env_var(name))
    return key


def _lookup_key(name: str, env: dict[str, str]) -> str:
    if name == "gemini":
        return (env.get("GEMINI_API_KEY") or env.get("GOOGLE_API_KEY") or "").strip()
    return env.get(_env_var(name), "").strip()


def _env_var(name: str) -> str:
    return {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "groq": "GROQ_API_KEY",
    }[name]
