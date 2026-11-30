import json

from schema_matching_tool.cli import main
from schema_matching_tool.dataset import bundled_cases
from schema_matching_tool.evaluate import evaluate_provider
from schema_matching_tool.providers.baseline import BaselineProvider


def test_baseline_is_deterministic_and_imperfect() -> None:
    provider = BaselineProvider()
    reports = [evaluate_provider(provider, [case]) for case in bundled_cases()]
    scores = [report.cases[0].score for report in reports]
    assert all(score is not None and 0 < score.f1 < 1 for score in scores)
    again = evaluate_provider(provider, bundled_cases())
    assert [case.result.pairs() for case in again.cases] == [
        report.cases[0].result.pairs() for report in reports
    ]


def test_baseline_matches_obvious_abbreviations() -> None:
    case = next(case for case in bundled_cases() if case.id == "ecommerce")
    result = BaselineProvider().match(case)
    pairs = result.pairs()
    assert ("order_items.quantity", "sales_line.qty") in pairs
    assert ("customers.email", "party.email_address") in pairs
    assert ("orders.notes", "sales_order.internal_memo") not in pairs
    assert ("party.phone",) not in {(target,) for _source, target in pairs}


def test_cli_evaluate_baseline(capsys) -> None:
    assert main(["evaluate", "--provider", "baseline"]) == 0
    output = capsys.readouterr().out
    assert "ecommerce" in output
    assert "university" in output
    assert "macro" in output


def test_cli_evaluate_all_skips_missing_keys(capsys, monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    assert main(["evaluate", "--provider", "all", "--json"]) == 0
    captured = capsys.readouterr()
    assert "skipping openai" in captured.err
    assert "skipping anthropic" in captured.err
    assert "skipping gemini" in captured.err
    assert "skipping groq" in captured.err
    payload = json.loads(captured.out)
    names = [item["provider"] for item in payload["providers"]]
    assert names == ["baseline", "openai", "anthropic", "gemini", "groq"]
    assert "f1" in payload["providers"][0]["macro"]


def test_cli_match_unknown_case() -> None:
    assert main(["match", "--case", "does-not-exist", "--provider", "baseline"]) == 1


def test_cli_explicit_provider_without_a_key(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert main(["match", "--case", "ecommerce", "--provider", "openai"]) == 2
