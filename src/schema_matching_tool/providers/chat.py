from __future__ import annotations

from schema_matching_tool.models import Case, MatchResult
from schema_matching_tool.parse import parse_match_response
from schema_matching_tool.prompt import SYSTEM_PROMPT, user_prompt


class ProviderError(RuntimeError):
    pass


class ChatProvider:
    name: str

    def complete(self, system: str, user: str) -> str:
        raise NotImplementedError

    def match(self, case: Case) -> MatchResult:
        raw = self.complete(SYSTEM_PROMPT, user_prompt(case))
        return parse_match_response(raw, case, self.name)
