"""Shared instructions sent to every LLM provider."""

from __future__ import annotations

from schema_matching_tool.models import Case

SYSTEM_PROMPT = """You match columns between a source database schema and a target database schema.

A match means the two columns store the same real-world attribute, even when the table names, column names, or types differ. Use the descriptions and sample values, not the names alone.

Rules:
- Identify columns as table.column, using the ids given in the schemas.
- Propose a one-to-one mapping. Each source column appears at most once, and each target column appears at most once.
- Omit columns that have no counterpart. Do not invent columns.
- Do not match columns only because their types agree.
- confidence is a number from 0 to 1.
- Return a single JSON object and nothing else, with this shape:
{"matches":[{"source":"orders.customer_id","target":"sales.buyer_id","confidence":0.91,"rationale":"both identify the customer who placed the order"}]}
"""


def user_prompt(case: Case) -> str:
    return (
        f"Case: {case.id}\n"
        f"{case.description}\n\n"
        "SOURCE\n"
        f"{case.source.render()}\n\n"
        "TARGET\n"
        f"{case.target.render()}\n"
    )
