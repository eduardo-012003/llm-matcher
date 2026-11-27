"""Load ground-truth schema-matching cases from JSON."""

from __future__ import annotations

import json
from pathlib import Path

from schema_matching_tool.models import Case, Column, GoldMatch, Schema, SchemaError, Table

BUNDLED_DIR = Path(__file__).resolve().parent / "data" / "ground_truth"


def bundled_cases() -> list[Case]:
    return load_cases(BUNDLED_DIR)


def load_cases(path: Path) -> list[Case]:
    """Load one JSON case file, or every ``*.json`` file in a directory."""

    path = path.expanduser().resolve()
    if path.is_dir():
        files = sorted(path.glob("*.json"))
        if not files:
            raise SchemaError(f"No JSON cases in {path}")
        cases = [load_case(file) for file in files]
    else:
        cases = [load_case(path)]
    ids = [case.id for case in cases]
    duplicates = sorted({case_id for case_id in ids if ids.count(case_id) > 1})
    if duplicates:
        raise SchemaError(f"Duplicate case ids: {', '.join(duplicates)}")
    return cases


def load_case(path: Path) -> Case:
    path = path.expanduser().resolve()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SchemaError(f"{path}: invalid JSON ({exc})") from exc
    if not isinstance(payload, dict):
        raise SchemaError(f"{path}: case file must be a JSON object")
    case_id = _require_str(payload, "id", path)
    description = payload.get("description", "")
    if not isinstance(description, str):
        raise SchemaError(f"{path}: description must be a string")
    source = _parse_schema(payload.get("source"), path, "source")
    target = _parse_schema(payload.get("target"), path, "target")
    matches = _parse_matches(payload.get("matches"), path, source, target)
    return Case(
        id=case_id,
        description=description,
        source=source,
        target=target,
        matches=matches,
    )


def _parse_schema(payload: object, path: Path, label: str) -> Schema:
    if not isinstance(payload, dict):
        raise SchemaError(f"{path}: {label} must be an object")
    name = _require_str(payload, "name", path, f"{label}.name")
    tables_payload = payload.get("tables")
    if not isinstance(tables_payload, list) or not tables_payload:
        raise SchemaError(f"{path}: {label}.tables must be a non-empty list")
    tables: list[Table] = []
    seen_tables: set[str] = set()
    for index, table_payload in enumerate(tables_payload):
        table = _parse_table(table_payload, path, f"{label}.tables[{index}]")
        if "." in table.name:
            raise SchemaError(f"{path}: table name {table.name!r} cannot contain '.'")
        if table.name in seen_tables:
            raise SchemaError(f"{path}: duplicate table {table.name!r} in {label}")
        seen_tables.add(table.name)
        tables.append(table)
    return Schema(name=name, tables=tuple(tables))


def _parse_table(payload: object, path: Path, label: str) -> Table:
    if not isinstance(payload, dict):
        raise SchemaError(f"{path}: {label} must be an object")
    name = _require_str(payload, "name", path, f"{label}.name")
    columns_payload = payload.get("columns")
    if not isinstance(columns_payload, list) or not columns_payload:
        raise SchemaError(f"{path}: {label}.columns must be a non-empty list")
    columns: list[Column] = []
    seen: set[str] = set()
    for index, column_payload in enumerate(columns_payload):
        column = _parse_column(column_payload, path, f"{label}.columns[{index}]")
        if "." in column.name:
            raise SchemaError(f"{path}: column name {column.name!r} cannot contain '.'")
        if column.name in seen:
            raise SchemaError(f"{path}: duplicate column {name}.{column.name}")
        seen.add(column.name)
        columns.append(column)
    return Table(name=name, columns=tuple(columns))


def _parse_column(payload: object, path: Path, label: str) -> Column:
    if not isinstance(payload, dict):
        raise SchemaError(f"{path}: {label} must be an object")
    name = _require_str(payload, "name", path, f"{label}.name")
    type_name = _require_str(payload, "type", path, f"{label}.type")
    description = payload.get("description", "")
    if not isinstance(description, str):
        raise SchemaError(f"{path}: {label}.description must be a string")
    samples_payload = payload.get("samples", [])
    if not isinstance(samples_payload, list) or not all(isinstance(item, str) for item in samples_payload):
        raise SchemaError(f"{path}: {label}.samples must be a list of strings")
    return Column(
        name=name,
        type=type_name,
        description=description,
        samples=tuple(samples_payload),
    )


def _parse_matches(
    payload: object,
    path: Path,
    source: Schema,
    target: Schema,
) -> tuple[GoldMatch, ...]:
    if not isinstance(payload, list):
        raise SchemaError(f"{path}: matches must be a list")
    source_ids = source.column_ids()
    target_ids = target.column_ids()
    matches: list[GoldMatch] = []
    seen_sources: set[str] = set()
    seen_targets: set[str] = set()
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise SchemaError(f"{path}: matches[{index}] must be an object")
        source_id = _require_str(item, "source", path, f"matches[{index}].source")
        target_id = _require_str(item, "target", path, f"matches[{index}].target")
        if source_id not in source_ids:
            raise SchemaError(f"{path}: matches[{index}] source {source_id!r} is not in the source schema")
        if target_id not in target_ids:
            raise SchemaError(f"{path}: matches[{index}] target {target_id!r} is not in the target schema")
        if source_id in seen_sources or target_id in seen_targets:
            raise SchemaError(
                f"{path}: ground truth must be one-to-one; {source_id} -> {target_id} reuses a column"
            )
        seen_sources.add(source_id)
        seen_targets.add(target_id)
        matches.append(GoldMatch(source=source_id, target=target_id))
    return tuple(matches)


def _require_str(payload: dict[str, object], key: str, path: Path, label: str | None = None) -> str:
    value = payload.get(key)
    shown = label or key
    if not isinstance(value, str) or not value.strip():
        raise SchemaError(f"{path}: {shown} must be a non-empty string")
    return value.strip()
