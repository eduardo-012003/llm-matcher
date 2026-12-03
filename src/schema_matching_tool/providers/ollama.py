"""Ollama provider for models hosted on this machine, through Ollama's native chat API."""

from __future__ import annotations

import httpx

from schema_matching_tool.providers.chat import ChatProvider, ProviderError
from schema_matching_tool.providers.http import read_json

DEFAULT_MODEL = "gpt-oss:20b"
DEFAULT_URL = "http://127.0.0.1:11434"
# Ollama's default window is a few thousand tokens, which the prompt plus gpt-oss reasoning can overflow.
CONTEXT_TOKENS = 16384


class OllamaProvider(ChatProvider):
    name = "ollama"
    label = "Ollama"

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        base_url: str = DEFAULT_URL,
        client: httpx.Client | None = None,
        timeout: float = 600,
    ) -> None:
        self.model = model
        self.api_url = base_url.rstrip("/") + "/api/chat"
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def complete(self, system: str, user: str) -> str:
        payload: dict[str, object] = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_ctx": CONTEXT_TOKENS},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if self.model.startswith("gpt-oss"):
            payload["think"] = "low"
        try:
            response = self._client.post(self.api_url, json=payload)
        except httpx.ConnectError as exc:
            raise ProviderError(f"{self.label} is not running at {self.api_url}") from exc
        body = read_json(response, self.label)
        try:
            content = body["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise ProviderError(f"{self.label} response did not include a message") from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderError(f"{self.label} returned an empty message")
        self.last_stats = {
            key: body.get(key)
            for key in ("prompt_eval_count", "eval_count", "prompt_eval_duration", "eval_duration", "load_duration")
        }
        return content
