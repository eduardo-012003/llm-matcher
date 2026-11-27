"""Google Gemini generateContent provider.

The API key is sent in the ``x-goog-api-key`` header so it does not appear in the URL.
"""

from __future__ import annotations

import httpx

from schema_matching_tool.providers.chat import ChatProvider, ProviderError
from schema_matching_tool.providers.http import read_json

DEFAULT_MODEL = "gemini-2.5-flash"
API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiProvider(ChatProvider):
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        *,
        client: httpx.Client | None = None,
        timeout: float = 90,
    ) -> None:
        if not api_key.strip():
            raise ProviderError("Gemini requires a non-empty API key")
        self.model = model
        self._api_key = api_key.strip()
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def complete(self, system: str, user: str) -> str:
        url = f"{API_ROOT}/{self.model}:generateContent"
        response = self._client.post(
            url,
            headers={"x-goog-api-key": self._api_key},
            json={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {
                    "temperature": 0,
                    "responseMimeType": "application/json",
                },
            },
        )
        body = read_json(response, "Gemini")
        candidates = body.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            raise ProviderError("Gemini response did not include a candidate")
        content = candidates[0].get("content") if isinstance(candidates[0], dict) else None
        parts = content.get("parts") if isinstance(content, dict) else None
        if not isinstance(parts, list):
            raise ProviderError("Gemini response did not include text parts")
        texts = [part.get("text") for part in parts if isinstance(part, dict) and isinstance(part.get("text"), str)]
        if not texts:
            raise ProviderError("Gemini returned no text")
        return "\n".join(texts)
