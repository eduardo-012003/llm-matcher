import json

from schema_matching_tool.cli import main


def test_cli_lists_cases(capsys) -> None:
    assert main(["cases"]) == 0
    output = capsys.readouterr().out
    assert "ecommerce" in output
    assert "university" in output


def test_cli_evaluate_all_skips_missing_keys(capsys, monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    assert main(["evaluate", "--provider", "all", "--json"]) == 2
    captured = capsys.readouterr()
    assert "skipping gemini" in captured.err
    assert "skipping groq" in captured.err
    payload = json.loads(captured.out)
    names = [item["provider"] for item in payload["providers"]]
    assert names == ["gemini", "groq"]


def test_cli_match_unknown_case() -> None:
    assert main(["match", "--case", "does-not-exist", "--provider", "gemini"]) == 1


def test_cli_explicit_provider_without_a_key(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert main(["match", "--case", "ecommerce", "--provider", "gemini"]) == 2
