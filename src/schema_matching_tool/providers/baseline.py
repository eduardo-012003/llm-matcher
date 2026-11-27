"""Deterministic name-similarity matcher used as an offline baseline.

It does not call an API. Token overlap, a small abbreviation dictionary, and
compatible types produce a score. A pair is kept when that score is at least
0.40, then assigned greedily so each column is used once. Semantic renames
such as ``party_id`` for ``customer_id`` are left for the LLM providers.
"""

from __future__ import annotations

import re

from schema_matching_tool.models import Case, Column, MatchResult, PredictedMatch

THRESHOLD = 0.40

_STOP = frozenset(
    {
        "a",
        "an",
        "and",
        "at",
        "by",
        "code",
        "fk",
        "from",
        "id",
        "key",
        "no",
        "num",
        "number",
        "of",
        "on",
        "or",
        "pk",
        "the",
        "to",
    }
)

_CANON = {
    "addr": "address",
    "address": "address",
    "amt": "amount",
    "amount": "amount",
    "birth": "birth",
    "birthday": "birth",
    "cust": "customer",
    "customer": "customer",
    "desc": "description",
    "description": "description",
    "dob": "birth",
    "family": "last",
    "fname": "first",
    "firstname": "first",
    "given": "first",
    "lname": "last",
    "lastname": "last",
    "last": "last",
    "qty": "quantity",
    "quantity": "quantity",
    "surname": "last",
}

_TYPE_GROUPS = {
    "bigint": "numeric",
    "bool": "bool",
    "boolean": "bool",
    "char": "text",
    "date": "temporal",
    "datetime": "temporal",
    "dec": "numeric",
    "decimal": "numeric",
    "double": "numeric",
    "float": "numeric",
    "int": "numeric",
    "integer": "numeric",
    "number": "numeric",
    "numeric": "numeric",
    "nvarchar": "text",
    "smallint": "numeric",
    "string": "text",
    "text": "text",
    "time": "temporal",
    "timestamp": "temporal",
    "varchar": "text",
}

_CAMEL = re.compile(r"([a-z0-9])([A-Z])")
_ACRONYM = re.compile(r"([A-Z]+)([A-Z][a-z])")
_WORD = re.compile(r"[a-z0-9]+")
_TYPE = re.compile(r"[A-Za-z]+")


class BaselineProvider:
    name = "baseline"

    def __init__(self, threshold: float = THRESHOLD) -> None:
        self.threshold = threshold

    def close(self) -> None:
        return None

    def match(self, case: Case) -> MatchResult:
        source_columns = list(_iter_columns(case.source))
        target_columns = list(_iter_columns(case.target))
        ranked: list[tuple[float, str, str]] = []
        for source_id, source_column in source_columns:
            for target_id, target_column in target_columns:
                similarity = _similarity(source_column, target_column, source_id, target_id)
                if similarity >= self.threshold:
                    ranked.append((similarity, source_id, target_id))
        ranked.sort(key=lambda item: (-item[0], item[1], item[2]))
        used_sources: set[str] = set()
        used_targets: set[str] = set()
        matches: list[PredictedMatch] = []
        for similarity, source_id, target_id in ranked:
            if source_id in used_sources or target_id in used_targets:
                continue
            used_sources.add(source_id)
            used_targets.add(target_id)
            matches.append(
                PredictedMatch(
                    source=source_id,
                    target=target_id,
                    confidence=round(similarity, 4),
                    rationale="name and type similarity",
                )
            )
        matches.sort(key=lambda item: (item.source, item.target))
        return MatchResult(provider=self.name, case_id=case.id, matches=matches, warnings=[])


def _iter_columns(schema):
    for table in schema.tables:
        for column in table.columns:
            yield f"{table.name}.{column.name}", column


def _similarity(source: Column, target: Column, source_id: str, target_id: str) -> float:
    name = _jaccard(_tokens(source_id.split(".", 1)[1]), _tokens(target_id.split(".", 1)[1]))
    description = _jaccard(_tokens(source.description), _tokens(target.description))
    type_bonus = 0.1 if _same_type(source.type, target.type) else 0.0
    return min(1.0, 0.8 * name + 0.2 * description + type_bonus)


def _tokens(text: str) -> set[str]:
    split = _ACRONYM.sub(r"\1 \2", _CAMEL.sub(r"\1 \2", text.replace("_", " ").replace("-", " ")))
    tokens = set()
    for word in _WORD.findall(split.lower()):
        if word in _STOP:
            continue
        tokens.add(_canon(word))
    return tokens


def _canon(token: str) -> str:
    if token in _CANON:
        return _CANON[token]
    if len(token) >= 4:
        for key, value in _CANON.items():
            if len(key) >= 4 and (key.startswith(token) or value.startswith(token)):
                return value
    return token


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    union = left | right
    return len(left & right) / len(union)


def _same_type(left: str, right: str) -> bool:
    left_group = _type_group(left)
    right_group = _type_group(right)
    return bool(left_group) and left_group == right_group


def _type_group(type_name: str) -> str:
    match = _TYPE.match(type_name.strip())
    if not match:
        return ""
    base = match.group(0).lower()
    return _TYPE_GROUPS.get(base, base)
