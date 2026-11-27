"""Turn a model response into validated one-to-one column matches."""

from __future__ import annotations

import json
import re

from schema_matching_tool.models import Case, MatchResult, PredictedMatch

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


class ParseError(ValueError):
    """The model response was not usable JSON."""


def parse_match_response(raw: str, case: Case, provider: str) -> MatchResult:
    payload = _load_payload(raw)
    matches_payload = payload.get("matches")
    if not isinstance(matches_payload, list):
        raise ParseError("response JSON must contain a matches list")

    source_ids = case.source.column_ids()
    target_ids = case.target.column_ids()
    candidates: list[PredictedMatch] = []
    warnings: list[str] = []

    for index, item in enumerate(matches_payload):
        if not isinstance(item, dict):
            warnings.append(f"dropped matches[{index}]: expected an object")
            continue
        source = item.get("source")
        target = item.get("target")
        if not isinstance(source, str) or not isinstance(target, str):
            warnings.append(f"dropped matches[{index}]: source and target must be strings")
            continue
        source = source.strip()
        target = target.strip()
        if source not in source_ids or target not in target_ids:
            warnings.append(f"dropped {source} -> {target}: unknown column")
            continue
        confidence = _confidence(item.get("confidence"), warnings, source, target)
        rationale = item.get("rationale", "")
        if not isinstance(rationale, str):
            rationale = ""
        candidates.append(
            PredictedMatch(
                source=source,
                target=target,
                confidence=confidence,
                rationale=rationale.strip(),
            )
        )

    matches, assignment_warnings = _assign_one_to_one(candidates)
    warnings.extend(assignment_warnings)
    return MatchResult(provider=provider, case_id=case.id, matches=matches, warnings=warnings)


def _load_payload(raw: str) -> dict[str, object]:
    text = raw.strip()
    fenced = _FENCE.search(text)
    if fenced:
        text = fenced.group(1).strip()
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            text = text[start : end + 1]
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError(f"response is not valid JSON ({exc})") from exc
    if not isinstance(payload, dict):
        raise ParseError("response JSON must be an object")
    return payload


def _confidence(value: object, warnings: list[str], source: str, target: str) -> float:
    if value is None or value == "":
        return 0.5
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        warnings.append(f"{source} -> {target}: ignored non-numeric confidence")
        return 0.5
    confidence = float(value)
    if confidence < 0 or confidence > 1:
        warnings.append(f"{source} -> {target}: clamped confidence {confidence}")
        confidence = min(1.0, max(0.0, confidence))
    return confidence


def _assign_one_to_one(
    candidates: list[PredictedMatch],
) -> tuple[list[PredictedMatch], list[str]]:
    """Keep the highest-confidence match when a column is claimed twice."""

    ordered = sorted(candidates, key=lambda item: (-item.confidence, item.source, item.target))
    used_sources: set[str] = set()
    used_targets: set[str] = set()
    kept: list[PredictedMatch] = []
    warnings: list[str] = []
    for candidate in ordered:
        pair = candidate.as_pair()
        if any(match.as_pair() == pair for match in kept):
            continue
        if candidate.source in used_sources or candidate.target in used_targets:
            warnings.append(
                f"dropped {candidate.source} -> {candidate.target}: column already matched"
            )
            continue
        used_sources.add(candidate.source)
        used_targets.add(candidate.target)
        kept.append(candidate)
    kept.sort(key=lambda item: (item.source, item.target))
    return kept, warnings
