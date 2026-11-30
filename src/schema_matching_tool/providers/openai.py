"""OpenAI Chat Completions provider."""

from __future__ import annotations

import httpx

from schema_matching_tool.providers.chat import ChatProvider, ProviderError
from schema_matching_tool.providers.http import read_json

DEFAULT_MODEL = "gpt-4.1-mini"
API_URL = "https://api.openai.com/v1/chat/completions"


class OpenAIProvider(ChatProvider):
    name = "openai"
    label = "OpenAI"
    api_url = API_URL

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        *,
        client: httpx.Client | None = None,
        timeout: float = 90,
    ) -> None:
        if not api_key.strip():
            raise ProviderError(f"{self.label} requires a non-empty API key")
        self.model = model
        self._api_key = api_key.strip()
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def request_options(self) -> dict[str, object]:
        return {}

    def complete(self, system: str, user: str) -> str:
        response = self._client.post(
            self.api_url,
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "model": self.model,
                "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                **self.request_options(),
            },
        )
        body = read_json(response, self.label)
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"{self.label} response did not include a message") from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderError(f"{self.label} returned an empty message")
        return content
