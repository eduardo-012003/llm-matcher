"""Run providers over cases and score them."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from schema_matching_tool.metrics import Score, macro_average, micro_average, score_matches
from schema_matching_tool.models import Case, MatchResult
from schema_matching_tool.parse import ParseError
from schema_matching_tool.providers.chat import ProviderError


class Matcher(Protocol):
    name: str

    def match(self, case: Case) -> MatchResult: ...


@dataclass
class CaseReport:
    case_id: str
    result: MatchResult | None
    score: Score | None
    error: str | None = None

    def as_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {"case_id": self.case_id}
        if self.error:
            payload["error"] = self.error
        if self.result is not None:
            payload["warnings"] = list(self.result.warnings)
            payload["predicted"] = [
                {
                    "source": match.source,
                    "target": match.target,
                    "confidence": match.confidence,
                    "rationale": match.rationale,
                }
                for match in self.result.matches
            ]
        if self.score is not None:
            payload.update(self.score.as_dict())
        return payload


@dataclass
class ProviderReport:
    provider: str
    cases: list[CaseReport] = field(default_factory=list)
    skipped: str | None = None

    @property
    def scores(self) -> list[Score]:
        return [case.score for case in self.cases if case.score is not None]

    @property
    def failed(self) -> bool:
        return any(case.error for case in self.cases)

    def as_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "provider": self.provider,
            "cases": [case.as_dict() for case in self.cases],
        }
        if self.skipped:
            payload["skipped"] = self.skipped
        scores = self.scores
        if scores:
            payload["micro"] = micro_average(scores).as_dict()
            payload["macro"] = macro_average(scores).as_dict()
        return payload


def evaluate_provider(provider: Matcher, cases: list[Case]) -> ProviderReport:
    report = ProviderReport(provider=provider.name)
    for case in cases:
        try:
            result = provider.match(case)
        except (ProviderError, ParseError) as exc:
            report.cases.append(CaseReport(case_id=case.id, result=None, score=None, error=str(exc)))
            continue
        score = score_matches(result.pairs(), case.gold_pairs())
        report.cases.append(CaseReport(case_id=case.id, result=result, score=score))
    return report
