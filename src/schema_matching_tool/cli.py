"""Command line for matching schemas and scoring providers."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from schema_matching_tool.dataset import bundled_cases, load_case, load_cases
from schema_matching_tool.evaluate import CaseReport, ProviderReport, evaluate_provider
from schema_matching_tool.metrics import Score, macro_average, micro_average
from schema_matching_tool.models import Case, SchemaError
from schema_matching_tool.providers.chat import ProviderError
from schema_matching_tool.providers.factory import (
    ALL_PROVIDERS,
    LOCAL_PROVIDERS,
    MissingCredential,
    build_provider,
    provider_status,
)


def main(argv: list[str] | None = None) -> int:
    load_dotenv(Path(".env"))
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (SchemaError, ProviderError) as exc:
        print(str(exc), file=sys.stderr)
        return 1 if not isinstance(exc, MissingCredential) else 2


def load_dotenv(path: Path) -> None:
    """Load KEY=VALUE lines that are not already in the environment."""

    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="schema-match",
        description="Match schemas with OpenAI, Anthropic, and Gemini, then score them against ground truth.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    cases = sub.add_parser("cases", help="List bundled ground-truth cases")
    cases.set_defaults(handler=_cases)

    providers = sub.add_parser("providers", help="Show which providers are ready")
    providers.set_defaults(handler=_providers)

    match = sub.add_parser("match", help="Match one case with one provider")
    match.add_argument("--case", required=True, help="Bundled case id or path to a case JSON file")
    match.add_argument("--provider", default="baseline", help="baseline, openai, anthropic, gemini, or groq")
    match.add_argument("--model", help="Override the model id for an LLM provider")
    match.add_argument("--timeout", type=float, default=90)
    match.add_argument("--output", type=Path, help="Write the prediction JSON to this path")
    match.add_argument("--json", action="store_true", help="Print JSON instead of a text table")
    match.set_defaults(handler=_match)

    evaluate = sub.add_parser("evaluate", help="Score providers against ground truth")
    evaluate.add_argument(
        "--data",
        type=Path,
        help="Case JSON file or directory. Defaults to the bundled ground-truth set.",
    )
    evaluate.add_argument(
        "--provider",
        default="all",
        help="Comma-separated providers, or 'all' (default). 'all' skips LLM providers with no API key.",
    )
    evaluate.add_argument("--model", help="Override the model id when evaluating a single LLM provider")
    evaluate.add_argument("--timeout", type=float, default=90)
    evaluate.add_argument("--output", type=Path, help="Write the full report JSON to this path")
    evaluate.add_argument("--json", action="store_true", help="Print the report as JSON")
    evaluate.set_defaults(handler=_evaluate)
    return parser


def _cases(_args: argparse.Namespace) -> int:
    for case in bundled_cases():
        print(f"{case.id}\t{len(case.matches)} matches\t{case.description}")
    return 0


def _providers(_args: argparse.Namespace) -> int:
    for name, status in provider_status():
        print(f"{name}\t{status}")
    return 0


def _match(args: argparse.Namespace) -> int:
    case = _one_case(args.case)
    provider = build_provider(args.provider, timeout=args.timeout, model=args.model)
    try:
        report = evaluate_provider(provider, [case])
    finally:
        close = getattr(provider, "close", None)
        if close is not None:
            close()
    case_report = report.cases[0]
    if case_report.error or case_report.result is None or case_report.score is None:
        print(case_report.error or "match failed", file=sys.stderr)
        return 1
    payload = {
        "provider": report.provider,
        "case_id": case.id,
        "predicted": case_report.as_dict().get("predicted", []),
        "warnings": case_report.result.warnings,
        **case_report.score.as_dict(),
    }
    _emit(payload, args.output, args.json, _format_match(report.provider, case.id, case_report))
    return 0


def _evaluate(args: argparse.Namespace) -> int:
    cases = bundled_cases() if args.data is None else load_cases(args.data)
    names = _provider_names(args.provider)
    single = len(names) == 1
    reports: list[ProviderReport] = []
    exit_code = 0
    for name in names:
        try:
            provider = build_provider(
                name,
                timeout=args.timeout,
                model=args.model if single else None,
            )
        except MissingCredential as exc:
            if args.provider.strip() == "all":
                print(f"skipping {exc.provider}: set {exc.env_var}", file=sys.stderr)
                reports.append(ProviderReport(provider=name, skipped=str(exc)))
                continue
            print(str(exc), file=sys.stderr)
            return 2
        try:
            report = evaluate_provider(provider, cases)
        finally:
            close = getattr(provider, "close", None)
            if close is not None:
                close()
        if report.failed:
            exit_code = 1
        reports.append(report)

    payload = {"providers": [report.as_dict() for report in reports]}
    text = "\n\n".join(_format_provider(report) for report in reports if report.cases)
    _emit(payload, args.output, args.json, text)
    if not any(report.cases for report in reports):
        return 2
    return exit_code


def _one_case(spec: str) -> Case:
    path = Path(spec)
    if path.exists():
        return load_case(path)
    for case in bundled_cases():
        if case.id == spec:
            return case
    known = ", ".join(case.id for case in bundled_cases())
    raise SchemaError(f"Unknown case {spec!r}. Bundled cases: {known}")


def _provider_names(value: str) -> list[str]:
    if value.strip() == "all":
        return [name for name in ALL_PROVIDERS if name not in LOCAL_PROVIDERS]
    names = [part.strip() for part in value.split(",") if part.strip()]
    if not names:
        raise ProviderError("Pass at least one provider")
    unknown = [name for name in names if name not in ALL_PROVIDERS]
    if unknown:
        known = ", ".join(ALL_PROVIDERS)
        raise ProviderError(f"Unknown provider {unknown[0]!r}. Choose from: {known}")
    return names


def _emit(payload: dict[str, object], output: Path | None, as_json: bool, text: str) -> None:
    rendered = json.dumps(payload, indent=2)
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    if as_json:
        print(rendered)
    elif text:
        print(text)


def _format_match(provider: str, case_id: str, case_report: CaseReport) -> str:
    assert case_report.score is not None and case_report.result is not None
    lines = [
        f"{provider} on {case_id}",
        _score_header(),
        _score_line(case_id, case_report.score),
    ]
    if case_report.result.matches:
        lines.append("")
        lines.append("predicted")
        for item in case_report.result.matches:
            lines.append(f"  {item.source} -> {item.target}  ({item.confidence:.2f})  {item.rationale}")
    if case_report.result.warnings:
        lines.append("")
        lines.append("warnings")
        lines.extend(f"  {warning}" for warning in case_report.result.warnings)
    return "\n".join(lines)


def _format_provider(report: ProviderReport) -> str:
    lines = [report.provider, _score_header()]
    for case in report.cases:
        if case.score is None:
            lines.append(f"{case.case_id:<16} error: {case.error}")
            continue
        lines.append(_score_line(case.case_id, case.score))
    scores = report.scores
    if scores:
        lines.append(_score_line("micro", micro_average(scores)))
        lines.append(_score_line("macro", macro_average(scores)))
    return "\n".join(lines)


def _score_header() -> str:
    return f"{'case':<16} {'precision':>9} {'recall':>8} {'f1':>8} {'tp':>4} {'fp':>4} {'fn':>4}"


def _score_line(label: str, score: Score) -> str:
    return (
        f"{label:<16} {score.precision:>9.3f} {score.recall:>8.3f} {score.f1:>8.3f} "
        f"{score.true_positives:>4} {score.false_positives:>4} {score.false_negatives:>4}"
    )


