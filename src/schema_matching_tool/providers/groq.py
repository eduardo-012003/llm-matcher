"""Groq provider, which serves an OpenAI-compatible Chat Completions API."""

from __future__ import annotations

from schema_matching_tool.providers.openai import OpenAIProvider

DEFAULT_MODEL = "openai/gpt-oss-120b"
API_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider(OpenAIProvider):
    name = "groq"
    label = "Groq"
    api_url = API_URL

    def request_options(self) -> dict[str, object]:
        # Reasoning tokens count toward Groq's per-minute and per-day token limits.
        if self.model.startswith("openai/gpt-oss"):
            return {"reasoning_effort": "low"}
        return {}
