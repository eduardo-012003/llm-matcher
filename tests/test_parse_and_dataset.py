import json

import pytest

from schema_matching_tool.dataset import SchemaError, load_case, load_cases
from schema_matching_tool.models import Case, Column, GoldMatch, Schema, Table
from schema_matching_tool.parse import ParseError, parse_match_response


def _case() -> Case:
    source = Schema(
        name="src",
        tables=(
            Table(
                name="orders",
                columns=(
                    Column("id", "int"),
                    Column("buyer", "int"),
                ),
            ),
        ),
    )
    target = Schema(
        name="dst",
        tables=(
            Table(
                name="sales",
                columns=(
                    Column("order_id", "int"),
                    Column("customer_id", "int"),
                ),
            ),
        ),
    )
    return Case(
        id="tiny",
        description="",
        source=source,
        target=target,
        matches=(GoldMatch("orders.id", "sales.order_id"),),
    )


def test_parse_fenced_json_and_drop_unknown_columns() -> None:
    raw = """```json
    {"matches": [
      {"source": "orders.id", "target": "sales.order_id", "confidence": 0.9, "rationale": "same order"},
      {"source": "orders.missing", "target": "sales.order_id", "confidence": 0.4}
    ]}
    ```"""
    result = parse_match_response(raw, _case(), "openai")
    assert [(item.source, item.target) for item in result.matches] == [("orders.id", "sales.order_id")]
    assert result.warnings == ["dropped orders.missing -> sales.order_id: unknown column"]


def test_one_to_one_keeps_higher_confidence() -> None:
    raw = json.dumps(
        {
            "matches": [
                {"source": "orders.id", "target": "sales.order_id", "confidence": 0.4},
                {"source": "orders.buyer", "target": "sales.order_id", "confidence": 0.8},
                {"source": "orders.id", "target": "sales.customer_id", "confidence": 0.2},
            ]
        }
    )
    result = parse_match_response(raw, _case(), "anthropic")
    assert [(item.source, item.target, item.confidence) for item in result.matches] == [
        ("orders.buyer", "sales.order_id", 0.8),
        ("orders.id", "sales.customer_id", 0.2),
    ]
    assert any("already matched" in warning for warning in result.warnings)


def test_parse_rejects_prose() -> None:
    with pytest.raises(ParseError):
        parse_match_response("I think these match.", _case(), "gemini")


def test_bundled_cases_are_one_to_one_and_refer_to_real_columns() -> None:
    cases = load_cases(
        __import__("schema_matching_tool.dataset", fromlist=["BUNDLED_DIR"]).BUNDLED_DIR
    )
    assert [case.id for case in cases] == ["ecommerce", "university"]
    for case in cases:
        assert case.matches
        assert len(case.gold_pairs()) == len(case.matches)


def test_loader_rejects_a_reused_target(tmp_path) -> None:
    payload = {
        "id": "bad",
        "source": {"name": "s", "tables": [{"name": "a", "columns": [{"name": "id", "type": "int"}, {"name": "other", "type": "int"}]}]},
        "target": {"name": "t", "tables": [{"name": "b", "columns": [{"name": "id", "type": "int"}]}]},
        "matches": [
            {"source": "a.id", "target": "b.id"},
            {"source": "a.other", "target": "b.id"},
        ],
    }
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SchemaError, match="one-to-one"):
        load_case(path)
