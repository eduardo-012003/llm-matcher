"""Schema, case, and prediction types."""

from __future__ import annotations

from dataclasses import dataclass


class SchemaError(ValueError):
    """A schema or ground-truth file is internally inconsistent."""


@dataclass(frozen=True)
class Column:
    name: str
    type: str
    description: str = ""
    samples: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return self.name


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[Column, ...]


@dataclass(frozen=True)
class Schema:
    name: str
    tables: tuple[Table, ...]

    def column_ids(self) -> set[str]:
        return {f"{table.name}.{column.name}" for table in self.tables for column in table.columns}

    def column(self, column_id: str) -> tuple[Table, Column]:
        table_name, _, column_name = column_id.partition(".")
        for table in self.tables:
            if table.name != table_name:
                continue
            for column in table.columns:
                if column.name == column_name:
                    return table, column
        raise KeyError(column_id)

    def render(self) -> str:
        lines = [f"Schema {self.name}"]
        for table in self.tables:
            lines.append(f"Table {table.name}")
            for column in table.columns:
                text = f"  - {table.name}.{column.name} ({column.type})"
                if column.description:
                    text += f": {column.description}"
                if column.samples:
                    shown = ", ".join(column.samples[:5])
                    text += f"  samples: {shown}"
                lines.append(text)
        return "\n".join(lines)


@dataclass(frozen=True)
class GoldMatch:
    source: str
    target: str

    def as_pair(self) -> tuple[str, str]:
        return (self.source, self.target)


@dataclass(frozen=True)
class Case:
    """One source schema, one target schema, and the accepted matches."""

    id: str
    description: str
    source: Schema
    target: Schema
    matches: tuple[GoldMatch, ...]

    def gold_pairs(self) -> set[tuple[str, str]]:
        return {match.as_pair() for match in self.matches}


@dataclass(frozen=True)
class PredictedMatch:
    source: str
    target: str
    confidence: float
    rationale: str = ""

    def as_pair(self) -> tuple[str, str]:
        return (self.source, self.target)


@dataclass
class MatchResult:
    provider: str
    case_id: str
    matches: list[PredictedMatch]
    warnings: list[str]

    def pairs(self) -> set[tuple[str, str]]:
        return {match.as_pair() for match in self.matches}
