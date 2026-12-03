"""Tally what the LLMs returned that the SOTAB-SM scoring never counted, from saved logs only.

Scoring looks only at each table pair's labeled candidates. Anything else a model returned
falls outside the score:

- unlabeled: a valid column pair that is not among the labeled candidates (ignored by design)
- dropped by parser: items the parser removed (unknown column ids, a column used twice)
- failed replies: replies that could not be parsed at all, so nothing from them was scored
- not answered: calls the server refused (rate limits) and that were never answered

No model is called. Writes docs/uncounted-predictions.md (per-run tables) and
docs/uncounted-predictions-detail.md (every uncounted pair, per run and table pair).

    python benchmarks/uncounted_report.py
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sotab_sm as s  # noqa: E402

TITLES = {
    "gemini": "Gemini 3.5 Flash-Lite",
    "groq": "Groq gpt-oss-120b",
    "ollama": "Local gpt-oss-20b",
    s.NAIVE_AVERAGE: "Naive average (Gemini + Groq)",
}


@dataclass
class Tally:
    experiment: str
    run: str
    model: str
    calls: int = 0
    raw_items: int | None = 0
    dropped: int = 0
    kept: int = 0
    counted: int = 0
    unlabeled: int = 0
    failed: int = 0
    not_answered: int = 0
    complete: bool = True
    tp: int = 0
    fp: int = 0
    fn: int = 0
    detail: list[str] = field(default_factory=list)

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0


def _raw_items(raw: str | None) -> int | None:
    if not raw:
        return None
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        payload = json.loads(raw[start : end + 1])
    except ValueError:
        return None
    matches = payload.get("matches") if isinstance(payload, dict) else None
    return len(matches) if isinstance(matches, list) else 0


def _refused(call: dict[str, object]) -> bool:
    return bool(call.get("error")) and bool(re.search(r"HTTP (429|5\d\d)\b", str(call["error"])))


def tally_predictions(
    tally: Tally,
    pairs: list[s.TablePair],
    case_ids: dict[tuple[str, str], str],
    predicted: dict[str, set[tuple[str, str]]],
) -> Tally:
    for pair in pairs:
        case_id = case_ids[(pair.left, pair.right)]
        if case_id not in predicted:
            continue
        chosen = predicted[case_id]
        labeled = {(lcol, rcol) for lcol, rcol, _ in pair.candidates}
        positives = {(lcol, rcol) for lcol, rcol, label in pair.candidates if label}
        outside = sorted(chosen - labeled, key=lambda item: (int(item[0]), int(item[1])))
        tally.kept += len(chosen)
        tally.counted += len(chosen & labeled)
        tally.unlabeled += len(outside)
        tally.tp += len(chosen & positives)
        tally.fp += len((chosen & labeled) - positives)
        tally.fn += len(positives - chosen)
        if outside:
            tally.detail.append(f"- `{case_id}`: " + ", ".join(f"{a}→{b}" for a, b in outside))
    return tally


def from_run_file(path: Path, experiment: str, run: str, pairs, case_ids) -> Tally | None:
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    calls: dict[str, dict[str, object]] = payload["calls"]
    tally = Tally(experiment, run, TITLES.get(payload["provider"], payload["provider"]))
    predicted: dict[str, set[tuple[str, str]]] = {}
    for case_id, call in calls.items():
        if _refused(call):
            tally.not_answered += 1
            continue
        tally.calls += 1
        tally.raw_items += _raw_items(call.get("raw")) or 0
        if not call["ok"]:
            tally.failed += 1
            raw = (call.get("raw") or "").strip().replace("\n", " ")
            tally.detail.append(f"- `{case_id}`: failed reply ({call['error']}); raw: `{raw[:120] or 'empty'}`")
            predicted[case_id] = set()
            continue
        tally.dropped += len(call.get("warnings") or [])
        for warning in call.get("warnings") or []:
            tally.detail.append(f"- `{case_id}`: dropped by parser: {warning}")
        predicted[case_id] = {(item["source"], item["target"]) for item in call["matches"]}
    tally.complete = tally.calls == len(pairs) and not tally.not_answered
    return tally_predictions(tally, pairs, case_ids, predicted)


def from_cache(path: Path, experiment: str, model: str, pairs, case_ids) -> Tally | None:
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    predicted = {}
    for case_id, entry in payload.items():
        predicted[case_id] = {
            (str(item["source"]), str(item["target"])) if isinstance(item, dict) else (str(item[0]), str(item[1]))
            for item in entry
        }
    tally = Tally(experiment, "1", TITLES[model], calls=len(payload), raw_items=None)
    tally.complete = len(payload) == len(pairs)
    return tally_predictions(tally, pairs, case_ids, predicted)


def naive_for_run(run_dir: Path, run: str, pairs, case_ids) -> Tally | None:
    loaded = {}
    for name in ("gemini", "groq"):
        path = run_dir / f"{name}.json"
        if not path.is_file():
            return None
        calls = json.loads(path.read_text(encoding="utf-8"))["calls"]
        if len(calls) < len(pairs) or any(_refused(call) for call in calls.values()):
            return None
        loaded[name] = {
            key: {(m["source"], m["target"]): float(m["confidence"]) for m in call["matches"]} for key, call in calls.items()
        }
    predicted = {
        key: s.average_agreed(loaded["gemini"][key], loaded["groq"][key], s.NAIVE_THRESHOLD) for key in loaded["gemini"]
    }
    tally = Tally("Repeated runs (cloud)", run, TITLES[s.NAIVE_AVERAGE], calls=len(pairs), raw_items=None)
    return tally_predictions(tally, pairs, case_ids, predicted)


def _cell(value: int | None) -> str:
    return "n/a" if value is None else f"{value:,}"


def render(tallies: list[Tally]) -> str:
    lines = ["# Uncounted model output, every logged experiment", ""]
    lines.append(
        "Built from saved logs only; no model was called. Scoring counts a returned column pair only "
        "if it is one of that table pair's labeled candidates (1,522 across the 93 test pairs). "
        "Everything else is listed here."
    )
    lines.append("")
    lines.append("Column meanings:")
    lines.append("")
    lines.append("- **Raw items**: entries in the model's JSON replies before any cleanup (n/a where the raw reply was not saved)")
    lines.append("- **Dropped by parser**: entries removed for an unknown column id or for reusing a column already matched")
    lines.append("- **Kept**: column pairs left after parsing; **Counted** are labeled candidates (TP + FP)")
    lines.append("- **Unlabeled (uncounted)**: kept pairs that are not labeled candidates, so scoring ignores them")
    lines.append("- **Failed replies**: replies that could not be parsed; nothing from them is scored")
    lines.append("- **Not answered**: calls refused by the server (rate limit) and never answered; such runs are not scored")
    lines.append("")
    for experiment in dict.fromkeys(t.experiment for t in tallies):
        group = [t for t in tallies if t.experiment == experiment]
        lines.append(f"## {experiment}")
        lines.append("")
        lines.append(
            "| Run | Model | Calls | Raw items | Dropped by parser | Kept | Counted | Unlabeled (uncounted) | "
            "Uncounted share | Failed replies | Not answered | TP | FP | FN | Precision | Recall | F1 |"
        )
        lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for t in group:
            share = f"{100 * t.unlabeled / t.kept:.1f}%" if t.kept else "0.0%"
            run = t.run if t.complete else f"{t.run} (partial)"
            scores = (
                f"{t.tp} | {t.fp} | {t.fn} | {100 * t.precision:.2f} | {100 * t.recall:.2f} | {100 * t.f1:.2f}"
                if t.complete
                else "not scored | | | | |"
            )
            lines.append(
                f"| {run} | {t.model} | {t.calls} | {_cell(t.raw_items)} | {t.dropped} | {t.kept} | {t.counted} | "
                f"{t.unlabeled} | {share} | {t.failed} | {t.not_answered} | {scores} |"
            )
        complete = [t for t in group if t.complete]
        if complete:
            lines.append("")
            lines.append("Totals over complete runs:")
            lines.append("")
            for model in dict.fromkeys(t.model for t in complete):
                rows = [t for t in complete if t.model == model]
                kept, unlabeled = sum(t.kept for t in rows), sum(t.unlabeled for t in rows)
                lines.append(
                    f"- {model}: {len(rows)} runs, {kept:,} pairs kept, {unlabeled:,} uncounted "
                    f"({100 * unlabeled / kept if kept else 0:.1f}%), {sum(t.dropped for t in rows)} dropped by parser, "
                    f"{sum(t.failed for t in rows)} failed replies"
                )
        lines.append("")
    lines.append("Every uncounted pair, by run and table pair: `docs/uncounted-predictions-detail.md`.")
    return "\n".join(lines) + "\n"


def render_detail(tallies: list[Tally]) -> str:
    lines = ["# Uncounted model output: every pair", ""]
    lines.append(
        "For each run, the column pairs a model returned that scoring ignored (`left→right`, by column "
        "position), plus parser drops and failed replies. From saved logs only."
    )
    lines.append("")
    for t in tallies:
        status = "" if t.complete else " (partial run, not scored)"
        lines.append(f"## {t.experiment}, run {t.run}, {t.model}{status}")
        lines.append("")
        lines.append(f"{t.unlabeled} unlabeled pairs, {t.dropped} dropped by parser, {t.failed} failed replies.")
        lines.append("")
        lines.extend(t.detail or ["- nothing uncounted"])
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    root = Path("benchmarks/data/sotab_sm_v100")
    pairs = s.load_split(root, "test")
    tables = s.Tables(root, "test")
    case_ids = {(pair.left, pair.right): s.to_case(pair, tables).id for pair in pairs}

    tallies: list[Tally] = []
    cache = Path("reports/sotab_sm_predictions")
    for name, label in (("gemini.original", "First run"), ("groq.original", "First run"), ("gemini", "Main results table"), ("groq", "Main results table")):
        model = name.split(".")[0]
        found = from_cache(cache / f"{name}.json", f"Single runs ({label.lower()}, `{name}.json`)", model, pairs, case_ids)
        if found:
            found.experiment = "Single runs (first run and main results table)"
            found.run = label
            tallies.append(found)

    for run_dir in sorted(Path("reports/repeats").glob("run_*")):
        run = str(int(run_dir.name.split("_")[1]))
        for name in ("gemini", "groq"):
            found = from_run_file(run_dir / f"{name}.json", "Repeated runs (cloud)", run, pairs, case_ids)
            if found:
                tallies.append(found)
        naive = naive_for_run(run_dir, run, pairs, case_ids)
        if naive:
            tallies.append(naive)
    for run_dir in sorted(Path("reports/repeats").glob("run_*")):
        run = str(int(run_dir.name.split("_")[1]))
        found = from_run_file(run_dir / "ollama.json", "Repeated runs (local gpt-oss-20b, 5 samples)", run, pairs, case_ids)
        if found:
            tallies.append(found)
    for sweep_dir in sorted(Path("reports/sample_sweep").glob("samples_*")):
        samples = int(sweep_dir.name.split("_")[1])
        found = from_run_file(sweep_dir / "run_01" / "ollama.json", "Sample-size sweep (local gpt-oss-20b)", f"{samples} samples", pairs, case_ids)
        if found:
            tallies.append(found)

    Path("docs/uncounted-predictions.md").write_text(render(tallies), encoding="utf-8")
    Path("docs/uncounted-predictions-detail.md").write_text(render_detail(tallies), encoding="utf-8")
    print(render(tallies))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
