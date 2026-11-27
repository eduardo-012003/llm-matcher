"""HTTP helpers shared by the LLM providers."""

from __future__ import annotations

import httpx

from schema_matching_tool.providers.chat import ProviderError


def read_json(response: httpx.Response, provider: str) -> dict[str, object]:
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = _error_detail(response)
        raise ProviderError(f"{provider} returned HTTP {response.status_code}: {detail}") from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise ProviderError(f"{provider} returned a non-JSON body") from exc
    if not isinstance(payload, dict):
        raise ProviderError(f"{provider} returned a JSON value that is not an object")
    return payload


def _error_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        text = response.text.strip().replace("\n", " ")
        return text[:240] or "empty error body"
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            message = error.get("message")
            if isinstance(message, str) and message.strip():
                return message.strip()[:240]
        message = payload.get("message")
        if isinstance(message, str) and message.strip():
            return message.strip()[:240]
    return "request failed"
