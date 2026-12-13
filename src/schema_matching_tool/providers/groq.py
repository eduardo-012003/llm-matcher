from __future__ import annotations

import httpx

from schema_matching_tool.providers.chat import ChatProvider, ProviderError
from schema_matching_tool.providers.http import read_json

DEFAULT_MODEL = "openai/gpt-oss-120b"
API_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider(ChatProvider):
    name = "groq"
    label = "Groq"

    def __init__(self, api_key, model=DEFAULT_MODEL, *, client=None, timeout=90):
        if not str(api_key).strip():
            raise ProviderError("Groq requires a non-empty API key")
        self.model = model
        self._api_key = str(api_key).strip()
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)

    def close(self):
        if self._owns_client:
            self._client.close()

    def complete(self, system, user):
        body = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if self.model.startswith("openai/gpt-oss"):
            body["reasoning_effort"] = "low"
        response = self._client.post(
            API_URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            json=body,
        )
        payload = read_json(response, self.label)
        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Groq response did not include a message") from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Groq returned an empty message")
        return content
