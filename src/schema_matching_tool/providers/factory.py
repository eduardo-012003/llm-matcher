from __future__ import annotations

import os

import httpx

from schema_matching_tool.providers.chat import ProviderError
from schema_matching_tool.providers.gemini import DEFAULT_MODEL as GEMINI_MODEL
from schema_matching_tool.providers.gemini import GeminiProvider
from schema_matching_tool.providers.groq import DEFAULT_MODEL as GROQ_MODEL
from schema_matching_tool.providers.groq import GroqProvider
from schema_matching_tool.providers.ollama import DEFAULT_MODEL as OLLAMA_MODEL
from schema_matching_tool.providers.ollama import DEFAULT_URL as OLLAMA_URL
from schema_matching_tool.providers.ollama import OllamaProvider

ALL_PROVIDERS = ("gemini", "groq", "ollama")
CLOUD = ("gemini", "groq")


class MissingCredential(ProviderError):
    def __init__(self, provider, env_var):
        self.provider = provider
        self.env_var = env_var
        super().__init__(f"{provider} requires {env_var}")


def provider_status(env=None):
    values = os.environ if env is None else env
    rows = []
    for name in CLOUD:
        key = _lookup_key(name, values)
        rows.append((name, "ready" if key else f"missing {_env_var(name)}"))
    rows.append(("ollama", f"local, {values.get('OLLAMA_URL') or OLLAMA_URL}"))
    return rows


def build_provider(name, *, env=None, client=None, timeout=90, model=None):
    values = os.environ if env is None else env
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


def _require_key(name, env):
    key = _lookup_key(name, env)
    if not key:
        raise MissingCredential(name, _env_var(name))
    return key


def _lookup_key(name, env):
    if name == "gemini":
        return (env.get("GEMINI_API_KEY") or env.get("GOOGLE_API_KEY") or "").strip()
    return env.get(_env_var(name), "").strip()


def _env_var(name):
    return {"gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY"}[name]
