"""HTTP helpers shared by the LLM providers."""

from __future__ import annotations

import httpx

from schema_matching_tool.providers.chat import ProviderError

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


class RateLimited(ProviderError):
    """The API asked us to slow down or was temporarily unavailable."""

    def __init__(self, message: str, retry_after: float | None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


def read_json(response: httpx.Response, provider: str) -> dict[str, object]:
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = _error_detail(response)
        message = f"{provider} returned HTTP {response.status_code}: {detail}"
        if response.status_code in RETRYABLE_STATUS:
            raise RateLimited(message, _retry_after(response)) from exc
        raise ProviderError(message) from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise ProviderError(f"{provider} returned a non-JSON body") from exc
    if not isinstance(payload, dict):
        raise ProviderError(f"{provider} returned a JSON value that is not an object")
    return payload


def _retry_after(response: httpx.Response) -> float | None:
    value = response.headers.get("retry-after", "").strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        return None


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
                return message.strip()[:1000]
        message = payload.get("message")
        if isinstance(message, str) and message.strip():
            return message.strip()[:240]
    return "request failed"
