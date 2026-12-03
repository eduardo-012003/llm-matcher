"""Compare local gpt-oss-20b runs that show the model different numbers of sample values per column.

Reads the summary.json written by repeat_runs.py for each setting, plus the 10-run
5-sample baseline, and writes reports/sample_sweep/summary.md and summary.json.

    python benchmarks/sample_sweep.py
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

SETTINGS = (5, 8, 11, 14, 19)
MODEL = "ollama"


def _load(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    runs = json.loads(path.read_text(encoding="utf-8"))
    return [run for run in runs.values() if MODEL in run["scores"]]


def _row(label: str, runs: list[dict[str, object]]) -> dict[str, object]:
    scores = [run["scores"][MODEL] for run in runs]
    timing = [run["timing"][MODEL] for run in runs]
    latencies = [value for item in timing for value in item["latencies"]]
    output = sum(item["output_tokens"] for item in timing)
    generation = sum(item["generation_seconds"] for item in timing)

    def mean(field: str) -> float:
        return statistics.mean(score[field] for score in scores)

    def sd(field: str) -> float:
        return statistics.stdev(score[field] for score in scores) if len(scores) > 1 else 0.0

    return {
        "setting": label,
        "runs": len(runs),
        "tp": mean("tp"),
        "fp": mean("fp"),
        "fn": mean("fn"),
        "precision": 100 * mean("precision"),
        "recall": 100 * mean("recall"),
        "f1": 100 * mean("f1"),
        "f1_sd": 100 * sd("f1"),
        "errors": statistics.mean(item["errors"] for item in timing),
        "mean_latency": statistics.mean(latencies),
        "median_latency": statistics.median(latencies),
        "max_latency": max(latencies),
        "wall_seconds": statistics.mean(item["total_seconds"] for item in timing),
        "prompt_tokens_per_call": statistics.mean(item["prompt_tokens"] for item in timing) / 93,
        "output_tokens_per_call": output / len(timing) / 93,
        "tokens_per_second": output / generation if generation else float("nan"),
        "max_context_tokens": max(item.get("max_context_tokens", 0) for item in timing),
    }


def render(rows: list[dict[str, object]], baseline: dict[str, object] | None, missing: list[int]) -> str:
    lines = ["# SOTAB-SM sample-size sweep: local gpt-oss-20b", ""]
    lines.append(
        "Each setting is one fresh run of all 93 test pairs, scored on the same 1,522 labeled "
        "candidates. Only the number of distinct sample values shown per column changes; the "
        "instructions, the 80-character cut per value, reasoning effort (low), and the 16,384-token "
        "context window stay the same."
    )
    lines.append("")
    if missing:
        lines.append(f"Not finished yet: {', '.join(str(n) for n in missing)} samples.")
        lines.append("")
    if baseline:
        lines.append(
            f"For scale, the 10-run baseline at 5 samples has F1 {baseline['f1']:.2f} ± {baseline['f1_sd']:.2f} "
            f"(standard deviation across {baseline['runs']} runs). A single-run difference smaller than about "
            f"twice that spread is within run-to-run noise."
        )
        lines.append("")
    table = [*rows, *([baseline] if baseline else [])]
    lines.append("## Accuracy")
    lines.append("")
    lines.append("| Samples per column | Runs | TP | FP | FN | Precision | Recall | F1 | Failed calls |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in table:
        f1 = f"{row['f1']:.2f}" + (f" ± {row['f1_sd']:.2f}" if row["runs"] > 1 else "")
        lines.append(
            f"| {row['setting']} | {row['runs']} | {row['tp']:.1f} | {row['fp']:.1f} | {row['fn']:.1f} | "
            f"{row['precision']:.2f} | {row['recall']:.2f} | {f1} | {row['errors']:.1f} |"
        )
    lines.append("")
    lines.append("## Speed and prompt size")
    lines.append("")
    lines.append(
        "| Samples per column | Mean latency (s) | Median (s) | Max (s) | Wall time per run (min) | "
        "Prompt tokens per call | Output tokens per call | Generation speed (tokens/s) | Most context used |"
    )
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in table:
        lines.append(
            f"| {row['setting']} | {row['mean_latency']:.2f} | {row['median_latency']:.2f} | {row['max_latency']:.1f} | "
            f"{row['wall_seconds'] / 60:.1f} | {row['prompt_tokens_per_call']:,.0f} | {row['output_tokens_per_call']:,.0f} | "
            f"{row['tokens_per_second']:.1f} | {row['max_context_tokens']:,} |"
        )
    lines.append("")
    lines.append(
        "Failed calls are replies that could not be parsed (for example a bare `{}` for a pair with no "
        "matches); they contribute no predicted pairs. Most context used is the largest prompt plus reply "
        "in tokens; it must stay under 16,384 or Ollama would silently drop part of the prompt."
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sweep", type=Path, default=Path("reports/sample_sweep"))
    parser.add_argument("--baseline", type=Path, default=Path("reports/repeats/summary.json"))
    args = parser.parse_args(argv)

    rows, missing = [], []
    for samples in SETTINGS:
        runs = _load(args.sweep / f"samples_{samples:02d}" / "summary.json")
        if runs:
            rows.append(_row(str(samples), runs))
        else:
            missing.append(samples)
    baseline_runs = _load(args.baseline)
    baseline = _row("5 (10-run baseline)", baseline_runs) if baseline_runs else None
    report = render(rows, baseline, missing)
    args.sweep.mkdir(parents=True, exist_ok=True)
    (args.sweep / "summary.md").write_text(report, encoding="utf-8")
    (args.sweep / "summary.json").write_text(
        json.dumps({"settings": rows, "baseline": baseline, "missing": missing}, indent=1), encoding="utf-8"
    )
    print(report)
    return 3 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
