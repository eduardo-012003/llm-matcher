"""Anthropic Messages provider."""

from __future__ import annotations

import httpx

from schema_matching_tool.providers.chat import ChatProvider, ProviderError
from schema_matching_tool.providers.http import read_json

DEFAULT_MODEL = "claude-sonnet-4-5"
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"


class AnthropicProvider(ChatProvider):
    name = "anthropic"

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        *,
        client: httpx.Client | None = None,
        timeout: float = 90,
    ) -> None:
        if not api_key.strip():
            raise ProviderError("Anthropic requires a non-empty API key")
        self.model = model
        self._api_key = api_key.strip()
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def complete(self, system: str, user: str) -> str:
        response = self._client.post(
            API_URL,
            headers={
                "x-api-key": self._api_key,
                "anthropic-version": API_VERSION,
            },
            json={
                "model": self.model,
                "max_tokens": 4096,
                "temperature": 0,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        body = read_json(response, "Anthropic")
        content = body.get("content")
        if not isinstance(content, list):
            raise ProviderError("Anthropic response did not include content")
        texts = [
            block.get("text")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
        ]
        if not texts:
            raise ProviderError("Anthropic returned no text block")
        return "\n".join(texts)
