"""Repeat the Gemini and Groq SOTAB-SM test runs and report the spread.

Every run calls both models on all 93 test pairs with no cache shared between runs.
Each call is saved under reports/repeats/run_NN/<provider>.json with the raw reply,
the parsed pairs and confidences, the number of attempts, the time spent inside
HTTP calls, and the time spent waiting out rate limits. A rerun resumes from those
files, so a run interrupted by a daily quota continues where it stopped.

The naive average is scored per run from that run's Gemini and Groq answers, with
the same rule and threshold as benchmarks/sotab_sm.py.

    python benchmarks/repeat_runs.py --runs 10
    python benchmarks/repeat_runs.py --runs 10 --report-only
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sotab_sm as s  # noqa: E402
from schema_matching_tool.cli import load_dotenv  # noqa: E402
from schema_matching_tool.parse import ParseError, parse_match_response  # noqa: E402
from schema_matching_tool.prompt import SYSTEM_PROMPT, user_prompt  # noqa: E402
from schema_matching_tool.providers.chat import ProviderError  # noqa: E402
from schema_matching_tool.providers.factory import build_provider  # noqa: E402
from schema_matching_tool.providers.http import RateLimited  # noqa: E402

PROVIDERS = ("gemini", "groq", "ollama")
DEFAULT_PROVIDERS = ("gemini", "groq")
NAIVE_PAIR = ("gemini", "groq")
METHODS = (*PROVIDERS, s.NAIVE_AVERAGE)
TITLES = {
    "gemini": "Gemini 3.5 Flash-Lite",
    "groq": "Groq gpt-oss-120b",
    "ollama": "Local gpt-oss-20b (Ollama)",
    s.NAIVE_AVERAGE: f"Naive average of Gemini and Groq (> {s.NAIVE_THRESHOLD:.2f})",
}


TRY_AGAIN = re.compile(r"try again in ((?:\d+h)?(?:\d+m)?(?:[\d.]+s)?)", re.IGNORECASE)
MAX_QUOTA_WAIT = 3600.0
QUOTA_POLL = 1200.0


class QuotaExhausted(Exception):
    """The provider refused more work today, or rejected the key or model."""


def quota_reset_seconds(message: str) -> float | None:
    """Seconds until a rolling daily quota frees enough room, from Groq's 'try again in 17m11.6s'."""

    found = TRY_AGAIN.search(message)
    if not found or not found.group(1):
        return None
    total = 0.0
    for amount, unit in re.findall(r"([\d.]+)([hms])", found.group(1)):
        total += float(amount) * {"h": 3600, "m": 60, "s": 1}[unit]
    return total


def call_once(provider, case, wait_for_quota: bool = False) -> dict[str, object]:
    """One table pair: retry rate limits, time every attempt, keep the raw reply."""

    attempts: list[dict[str, object]] = []
    wait_seconds = 0.0
    quota_wait_seconds = 0.0
    started = time.perf_counter()
    attempt = 0
    while attempt < s.MAX_ATTEMPTS:
        sent = time.perf_counter()
        try:
            raw = provider.complete(SYSTEM_PROMPT, user_prompt(case))
        except RateLimited as exc:
            # A pair that is still refused after every retry has hit a quota, not a bad answer,
            # so it is never saved as a failed call.
            if s.DAILY_QUOTA.search(str(exc)) or attempt == s.MAX_ATTEMPTS - 1:
                if not wait_for_quota:
                    raise QuotaExhausted(str(exc)) from exc
                reset = min(quota_reset_seconds(str(exc)) or QUOTA_POLL, MAX_QUOTA_WAIT)
                print(f"\n    quota exhausted, waiting {reset / 60:.1f} min", file=sys.stderr)
                time.sleep(reset + 5)
                quota_wait_seconds += time.perf_counter() - sent + wait_seconds
                attempts.clear()
                wait_seconds = 0.0
                attempt = 0
                continue
            attempts.append({"seconds": round(time.perf_counter() - sent, 3), "error": str(exc)})
            attempt += 1
            wait = exc.retry_after if exc.retry_after is not None else min(90.0, 5.0 * 2 ** (attempt - 1))
            print(f"\n    rate limited, waiting {wait:.0f}s", file=sys.stderr)
            time.sleep(wait + 1)
            wait_seconds += wait + 1
            continue
        except ProviderError as exc:
            attempts.append({"seconds": round(time.perf_counter() - sent, 3), "error": str(exc)})
            if s.ACCOUNT_ERROR.search(str(exc)) or "is not running" in str(exc):
                raise QuotaExhausted(str(exc)) from exc
            return _record(case, attempts, wait_seconds, quota_wait_seconds, started, error=str(exc))
        attempts.append({"seconds": round(time.perf_counter() - sent, 3), "error": None})
        try:
            result = parse_match_response(raw, case, provider.name)
        except ParseError as exc:
            return _record(case, attempts, wait_seconds, quota_wait_seconds, started, raw=raw, error=f"parse: {exc}")
        matches = [
            {
                "source": match.source.partition(".")[2],
                "target": match.target.partition(".")[2],
                "confidence": match.confidence,
            }
            for match in result.matches
        ]
        record = _record(
            case, attempts, wait_seconds, quota_wait_seconds, started, raw=raw, matches=matches, warnings=result.warnings
        )
        if getattr(provider, "last_stats", None):
            record["tokens"] = provider.last_stats
        return record
    raise AssertionError("unreachable")


def _record(case, attempts, wait_seconds, quota_wait_seconds, started, *, raw=None, matches=None, warnings=None, error=None):
    """total_seconds leaves out daily-quota sleeps, which reflect the free tier rather than the call."""

    successful = [item["seconds"] for item in attempts if item["error"] is None]
    return {
        "case_id": case.id,
        "ok": error is None,
        "error": error,
        "attempts": len(attempts),
        "attempt_log": attempts,
        "latency_seconds": successful[-1] if successful else None,
        "api_seconds": round(sum(item["seconds"] for item in attempts), 3),
        "wait_seconds": round(wait_seconds, 3),
        "quota_wait_seconds": round(quota_wait_seconds, 3),
        "total_seconds": round(time.perf_counter() - started - quota_wait_seconds, 3),
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "raw": raw,
        "matches": matches or [],
        "warnings": warnings or [],
    }


def run_provider(
    name: str,
    run_dir: Path,
    pairs,
    tables,
    timeout: float,
    wait_for_quota: bool = False,
    samples: int = s.SAMPLE_VALUES,
) -> bool:
    """Fill run_dir/<name>.json. Returns False if the provider stopped on quota."""

    path = run_dir / f"{name}.json"
    records: dict[str, dict[str, object]] = {}
    if path.is_file():
        records = json.loads(path.read_text(encoding="utf-8"))["calls"]
        records = {key: call for key, call in records.items() if not _refused(call)}
    provider = build_provider(name, timeout=timeout)
    model = getattr(provider, "model", None)
    try:
        for index, pair in enumerate(pairs, 1):
            case = s.to_case(pair, tables, samples)
            if case.id in records:
                continue
            try:
                records[case.id] = call_once(provider, case, wait_for_quota)
            except QuotaExhausted as exc:
                print(f"\n    {name}: stopping for now ({exc})", file=sys.stderr)
                return False
            finally:
                _save(path, name, model, records)
            print(f"    {name} {index}/{len(pairs)}", end="\r", file=sys.stderr)
    finally:
        close = getattr(provider, "close", None)
        if close is not None:
            close()
    print(file=sys.stderr)
    return True


def _refused(call: dict[str, object]) -> bool:
    """A saved call the server rate-limited away, to be asked again rather than scored."""

    return bool(call["error"]) and bool(re.search(r"HTTP (429|5\d\d)\b", call["error"]))


def _save(path: Path, name: str, model, records) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"provider": name, "model": model, "calls": records}, indent=1), encoding="utf-8")


def load_run(run_dir: Path, name: str, pairs, tables):
    path = run_dir / f"{name}.json"
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    calls = payload["calls"]
    if any(s.to_case(pair, tables).id not in calls for pair in pairs):
        return None
    if any(_refused(call) for call in calls.values()):
        return None
    return payload


def confidences(call: dict[str, object]) -> dict[tuple[str, str], float]:
    return {(item["source"], item["target"]): float(item["confidence"]) for item in call["matches"]}


def score_run(run_dir: Path, pairs, tables):
    """Score every model that finished this run, and the naive average when both of its models did."""

    loaded = {name: load_run(run_dir, name, pairs, tables) for name in PROVIDERS}
    loaded = {name: value for name, value in loaded.items() if value is not None}
    if not loaded:
        return None
    methods = [*loaded, *([s.NAIVE_AVERAGE] if all(name in loaded for name in NAIVE_PAIR) else [])]
    predicted: dict[str, dict[tuple[str, str], set[tuple[str, str]]]] = {name: {} for name in methods}
    for pair in pairs:
        key = (pair.left, pair.right)
        case_id = s.to_case(pair, tables).id
        by_model = {name: confidences(loaded[name]["calls"][case_id]) for name in loaded}
        for name in loaded:
            predicted[name][key] = set(by_model[name])
        if s.NAIVE_AVERAGE in predicted:
            predicted[s.NAIVE_AVERAGE][key] = s.average_agreed(*(by_model[name] for name in NAIVE_PAIR), s.NAIVE_THRESHOLD)
    scores = {name: s.score(pairs, predicted[name]).as_dict() for name in methods}
    timing = {}
    for name in loaded:
        calls = list(loaded[name]["calls"].values())
        tokens = [call["tokens"] for call in calls if call.get("tokens")]
        timing[name] = {
            "output_tokens": sum(item.get("eval_count") or 0 for item in tokens),
            "generation_seconds": sum((item.get("eval_duration") or 0) / 1e9 for item in tokens),
            "prompt_tokens": sum(item.get("prompt_eval_count") or 0 for item in tokens),
            "max_prompt_tokens": max((item.get("prompt_eval_count") or 0 for item in tokens), default=0),
            "max_context_tokens": max(
                ((item.get("prompt_eval_count") or 0) + (item.get("eval_count") or 0) for item in tokens), default=0
            ),
            "model": loaded[name]["model"],
            "calls": len(calls),
            "errors": sum(1 for call in calls if not call["ok"]),
            "parse_errors": sum(1 for call in calls if (call["error"] or "").startswith("parse:")),
            "rate_limited_attempts": sum(call["attempts"] - 1 for call in calls),
            "latencies": [call["latency_seconds"] for call in calls if call["latency_seconds"] is not None],
            "api_seconds": sum(call["api_seconds"] for call in calls),
            "wait_seconds": sum(call["wait_seconds"] for call in calls),
            "quota_wait_seconds": sum(call.get("quota_wait_seconds", 0.0) for call in calls),
            "total_seconds": sum(call["total_seconds"] for call in calls),
        }
    return {"scores": scores, "timing": timing}


def mean_sd(values: list[float]) -> tuple[float, float]:
    if not values:
        return (float("nan"), float("nan"))
    if len(values) == 1:
        return (values[0], 0.0)
    return (statistics.mean(values), statistics.stdev(values))


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return float("nan")
    index = min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))
    return ordered[index]


def _runs_with(results, section: str, name: str) -> list[int]:
    return [run for run in sorted(results) if name in results[run][section]]


def render(results: dict[int, dict[str, object]], runs: int) -> str:
    methods = [name for name in METHODS if _runs_with(results, "scores", name)]
    providers = [name for name in PROVIDERS if _runs_with(results, "timing", name)]
    lines = ["# SOTAB-SM repeated runs", ""]
    lines.append(
        "Each run is 93 fresh calls per model on the same test pairs, scored on the same 1,522 "
        "labeled candidates. The naive average keeps a pair only when Gemini and Groq both returned "
        f"it and their mean confidence is above {s.NAIVE_THRESHOLD:.2f}."
    )
    lines.append("")
    if not methods:
        lines.append("No run has finished for any model yet.")
        return "\n".join(lines) + "\n"
    for name in METHODS:
        lines.append(f"- {TITLES[name]}: {len(_runs_with(results, 'scores', name))} of {runs} runs complete")
    lines.append("")

    lines.append("## Accuracy, mean and standard deviation across runs")
    lines.append("")
    lines.append("| Method | Runs | TP | FP | FN | Precision | Recall | F1 | F1 range |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in methods:
        done = _runs_with(results, "scores", name)
        cells = [str(len(done))]
        for field, scale in (("tp", 1), ("fp", 1), ("fn", 1), ("precision", 100), ("recall", 100), ("f1", 100)):
            mean, sd = mean_sd([results[run]["scores"][name][field] * scale for run in done])
            cells.append(f"{mean:.1f} ± {sd:.1f}" if scale == 1 else f"{mean:.2f} ± {sd:.2f}")
        f1 = [100 * results[run]["scores"][name]["f1"] for run in done]
        cells.append(f"{min(f1):.2f} to {max(f1):.2f}")
        lines.append(f"| {TITLES[name]} | " + " | ".join(cells) + " |")
    lines.append("")

    lines.append("## Speed and reliability, averaged across runs")
    lines.append("")
    lines.append(
        "Latency is the time of the successful HTTP request for one table pair. Wait is time "
        "spent sleeping after a rate-limit reply. Wall time per run is the sum over the 93 pairs."
    )
    lines.append("")
    lines.append(
        "| Model | Mean latency (s) | Median (s) | p95 (s) | Max (s) | Rate-limit retries per run | "
        "Wait per run (s) | Wall time per run (s) | Errors per run |"
    )
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in providers:
        done = _runs_with(results, "timing", name)
        latencies = [value for run in done for value in results[run]["timing"][name]["latencies"]]
        retries = mean_sd([results[run]["timing"][name]["rate_limited_attempts"] for run in done])
        wait = mean_sd([results[run]["timing"][name]["wait_seconds"] for run in done])
        wall = mean_sd([results[run]["timing"][name]["total_seconds"] for run in done])
        errors = mean_sd([results[run]["timing"][name]["errors"] for run in done])
        lines.append(
            f"| {TITLES[name]} | {statistics.mean(latencies):.2f} | {statistics.median(latencies):.2f} | "
            f"{percentile(latencies, 0.95):.2f} | {max(latencies):.2f} | {retries[0]:.1f} | "
            f"{wait[0]:.0f} | {wall[0]:.0f} ± {wall[1]:.0f} | {errors[0]:.1f} |"
        )
    lines.append("")
    local = [name for name in providers if any(results[run]["timing"][name].get("output_tokens") for run in _runs_with(results, "timing", name))]
    if local:
        lines.append("Token throughput reported by the local server, averaged per run:")
        lines.append("")
        lines.append(
            "| Model | Prompt tokens per run | Output tokens per run | Output tokens per call | "
            "Generation speed (tokens/s) | Largest prompt (tokens) | Most context used (tokens) |"
        )
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for name in local:
            done = _runs_with(results, "timing", name)
            timing = [results[run]["timing"][name] for run in done]
            prompt = statistics.mean(item["prompt_tokens"] for item in timing)
            output = statistics.mean(item["output_tokens"] for item in timing)
            speed = sum(item["output_tokens"] for item in timing) / max(1e-9, sum(item["generation_seconds"] for item in timing))
            largest = max(item.get("max_prompt_tokens", 0) for item in timing)
            context = max(item.get("max_context_tokens", 0) for item in timing)
            lines.append(
                f"| {TITLES[name]} | {prompt:,.0f} | {output:,.0f} | {output / 93:,.0f} | {speed:.1f} | "
                f"{largest:,} | {context:,} |"
            )
        lines.append("")

    lines.append("## Every run")
    lines.append("")
    lines.append("| Run | Method | TP | FP | FN | Precision | Recall | F1 |")
    lines.append("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for run in sorted(results):
        for name in METHODS:
            if name not in results[run]["scores"]:
                continue
            score = results[run]["scores"][name]
            lines.append(
                f"| {run} | {TITLES[name]} | {score['tp']} | {score['fp']} | {score['fn']} | "
                f"{100 * score['precision']:.2f} | {100 * score['recall']:.2f} | {100 * score['f1']:.2f} |"
            )
    lines.append("")
    lines.append("## Every run, timing")
    lines.append("")
    lines.append(
        "| Run | Model | Calls | Errors | Parse errors | Retries | Mean latency (s) | API time (s) | "
        "Wait (s) | Wall time (s) | Daily-quota sleep (min) |"
    )
    lines.append("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for run in sorted(results):
        for name in PROVIDERS:
            if name not in results[run]["timing"]:
                continue
            timing = results[run]["timing"][name]
            lines.append(
                f"| {run} | {TITLES[name]} | {timing['calls']} | {timing['errors']} | {timing['parse_errors']} | "
                f"{timing['rate_limited_attempts']} | {statistics.mean(timing['latencies']):.2f} | "
                f"{timing['api_seconds']:.0f} | {timing['wait_seconds']:.0f} | {timing['total_seconds']:.0f} | "
                f"{timing.get('quota_wait_seconds', 0.0) / 60:.0f} |"
            )
    lines.append("")
    lines.append(
        "Wall time leaves out the daily-quota sleeps, which are listed separately because they "
        "measure the free tier's token budget rather than the API."
    )
    lines.append("")
    lines.append(
        "A call that ended in an error contributes no pairs for that table pair, so its gold "
        "matches count as false negatives in that run."
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--data", type=Path, default=Path("benchmarks/data/sotab_sm_v100"))
    parser.add_argument("--out", type=Path, default=Path("reports/repeats"))
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--report-only", action="store_true", help="Rebuild the report from saved calls")
    parser.add_argument(
        "--wait-for-quota",
        action="store_true",
        help="Sleep through rolling daily-quota refusals that clear within an hour instead of stopping",
    )
    parser.add_argument("--providers", nargs="+", choices=PROVIDERS, default=list(DEFAULT_PROVIDERS))
    parser.add_argument(
        "--samples",
        type=int,
        default=s.SAMPLE_VALUES,
        help="Distinct sample values shown per column; use a separate --out per setting",
    )
    args = parser.parse_args(argv)
    load_dotenv(Path(".env"))

    pairs = s.load_split(args.data, "test")
    tables = s.Tables(args.data, "test")
    stopped: set[str] = set()
    if not args.report_only:
        for run in range(1, args.runs + 1):
            run_dir = args.out / f"run_{run:02d}"
            for name in args.providers:
                if name in stopped:
                    continue
                print(f"run {run}: {name}", file=sys.stderr)
                if not run_provider(name, run_dir, pairs, tables, args.timeout, args.wait_for_quota, args.samples):
                    stopped.add(name)
            if stopped == set(args.providers):
                break

    results = {}
    for run in range(1, args.runs + 1):
        scored = score_run(args.out / f"run_{run:02d}", pairs, tables)
        if scored is not None:
            results[run] = scored
    report = render(results, args.runs)
    (args.out).mkdir(parents=True, exist_ok=True)
    (args.out / "summary.md").write_text(report, encoding="utf-8")
    (args.out / "summary.json").write_text(
        json.dumps({str(run): value for run, value in results.items()}, indent=1), encoding="utf-8"
    )
    print(report)
    missing = [name for name in args.providers if len(_runs_with(results, "timing", name)) < args.runs]
    if missing:
        print(f"Not all {args.runs} runs are complete for {', '.join(missing)}. Rerun the same command to continue.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
