from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

PAPER_F1 = {
    "GPT-3.5 (published, Table-GPT prompt)": 32.54,
    "GPT-4 (published, rules prompt)": 55.89,
}
SAMPLE_CHARS = 80


def load_pairs(root: Path):
    files = list((root / "test").glob("test_correspondences_*.csv"))
    if len(files) != 1:
        raise SystemExit("test correspondence csv not found")
    grouped = defaultdict(dict)
    with files[0].open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            left, right = row["table_name_left"], row["table_name_right"]
            lcol, rcol = row["column_index_left"], row["column_index_right"]
            if left > right:
                left, right, lcol, rcol = right, left, rcol, lcol
            grouped[(left, right)][(lcol, rcol)] = int(row["label"])
    pairs = []
    for left, right in sorted(grouped):
        cands = [(a, b, lab) for (a, b), lab in sorted(grouped[(left, right)].items())]
        pairs.append((left, right, cands))
    return pairs


def read_table(folder, name):
    frame = pd.read_json(folder / name, compression="gzip", lines=True)
    frame.columns = [str(c) for c in frame.columns]
    for column in frame.columns:
        mixed = frame[column].map(lambda value: isinstance(value, (list, dict))).any()
        if mixed:
            frame[column] = frame[column].map(
                lambda value: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
            )
    return frame


def score(pairs, predicted):
    tp = fp = fn = 0
    for left, right, cands in pairs:
        chosen = predicted.get((left, right), set())
        for lcol, rcol, label in cands:
            if (lcol, rcol) in chosen and label:
                tp += 1
            elif (lcol, rcol) in chosen:
                fp += 1
            elif label:
                fn += 1
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    return tp, fp, fn, prec, rec, f1


def ids_for(pairs):
    out = {}
    for left, right, _ in pairs:
        a = left.removesuffix("_September2020_CPA.json.gz")
        b = right.removesuffix("_September2020_CPA.json.gz")
        out[(left, right)] = f"{a}__{b}"
    return out


def pairs_from_entry(entry):
    items = entry["matches"] if isinstance(entry, dict) and "matches" in entry else entry
    found = set()
    for item in items:
        if isinstance(item, dict):
            found.add((str(item["source"]), str(item["target"])))
        else:
            found.add((str(item[0]), str(item[1])))
    return found


def load_cache(path: Path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and "calls" in payload:
        return payload["calls"]
    return payload


def score_cache(pairs, path: Path):
    calls = load_cache(path)
    wanted = ids_for(pairs)
    if any(case_id not in calls for case_id in wanted.values()):
        return None
    predicted = {key: pairs_from_entry(calls[case_id]) for key, case_id in wanted.items()}
    return score(pairs, predicted)


def type_name(series):
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    return "text"


def to_schema(label, frame, samples):
    from schema_matching_tool.models import Column, Schema, Table

    columns = []
    for column in frame.columns:
        values = frame[column].dropna().astype(str).map(str.strip)
        values = values[values != ""].drop_duplicates()
        shown = tuple(value[:SAMPLE_CHARS] for value in values.head(samples))
        columns.append(Column(name=column, type=type_name(frame[column]), samples=shown))
    return Schema(name=label, tables=(Table(name=label, columns=tuple(columns)),))


def to_case(case_id, left, right, samples):
    from schema_matching_tool.models import Case

    return Case(
        id=case_id,
        description=(
            "Two web tables of schema.org data with the column headers removed; columns are "
            "identified by position. Match columns that hold the same kind of values."
        ),
        source=to_schema("left", left, samples),
        target=to_schema("right", right, samples),
        matches=(),
    )


def run_live(name, pairs, tables, samples, path, timeout):
    from schema_matching_tool.parse import ParseError
    from schema_matching_tool.providers.chat import ProviderError
    from schema_matching_tool.providers.factory import build_provider

    calls = load_cache(path) if path.is_file() else {}
    provider = build_provider(name, timeout=timeout)
    failed = 0
    try:
        for n, (key, case_id) in enumerate(ids_for(pairs).items(), 1):
            print(f"{name} {n}/{len(pairs)}", end="\r", file=sys.stderr)
            if case_id in calls:
                continue
            case = to_case(case_id, tables[key[0]], tables[key[1]], samples)
            try:
                result = provider.match(case)
            except (ProviderError, ParseError) as exc:
                failed += 1
                print(f"\n{case_id}: {str(exc)[:300]}", file=sys.stderr)
                continue
            calls[case_id] = [
                {"source": m.source.partition(".")[2], "target": m.target.partition(".")[2], "confidence": m.confidence}
                for m in result.matches
            ]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(calls, indent=1), encoding="utf-8")
    finally:
        close = getattr(provider, "close", None)
        if close is not None:
            close()
    print(file=sys.stderr)
    if failed:
        print(f"{name}: {failed} calls failed, run the same command again to retry only those", file=sys.stderr)


def run_coma(pairs, tables):
    try:
        __import__("ot")
    except ModuleNotFoundError:
        import types
        stub = types.ModuleType("ot")
        stub.emd2 = None
        sys.modules["ot"] = stub
    from valentine import valentine_match
    from valentine.algorithms import Coma

    predicted = {}
    for n, (left, right, _) in enumerate(pairs, 1):
        raw = valentine_match(
            [tables[left], tables[right]],
            Coma(use_instances=True, use_schema=False, delta=0.5),
            df_names=["left", "right"],
        )
        picked = raw.one_to_one_hungarian(threshold=0.0)
        chosen = set()
        for item in picked:
            if item.source_table == "left":
                chosen.add((str(item.source_column), str(item.target_column)))
            else:
                chosen.add((str(item.target_column), str(item.source_column)))
        predicted[(left, right)] = chosen
        print(f"coma {n}/{len(pairs)}", end="\r", file=sys.stderr)
    print(file=sys.stderr)
    return predicted


def line(name, numbers):
    tp, fp, fn, prec, rec, f1 = numbers
    if isinstance(tp, float):
        counts = f"{tp:.1f} | {fp:.1f} | {fn:.1f}"
    else:
        counts = f"{tp} | {fp} | {fn}"
    return f"| {name} | {counts} | {100 * prec:.2f} | {100 * rec:.2f} | {100 * f1:.2f} |"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "benchmarks" / "data" / "sotab_sm_v100")
    parser.add_argument("--skip-coma", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--live", help="gemini, groq, ollama, or a comma-separated list")
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--live-dir", type=Path, default=ROOT / "reports" / "live")
    parser.add_argument("--timeout", type=float, default=90)
    args = parser.parse_args()

    from schema_matching_tool.cli import load_dotenv
    from schema_matching_tool.providers.chat import ProviderError

    load_dotenv(ROOT / ".env")
    live = [name.strip() for name in (args.live or "").split(",") if name.strip()]
    if args.output is None:
        args.output = args.live_dir / "sotab_sm.md" if live else ROOT / "reports" / "sotab_sm.md"

    pairs = load_pairs(args.data)
    rows = ["| Method | TP | FP | FN | Precision | Recall | F1 |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    folder = args.data / "test" / "tables"
    names = sorted({name for left, right, _ in pairs for name in (left, right)})
    tables = {name: read_table(folder, name) for name in names}

    for name in live:
        path = args.live_dir / f"samples_{args.samples:02d}" / f"{name}.json"
        try:
            run_live(name, pairs, tables, args.samples, path, args.timeout)
        except ProviderError as exc:
            raise SystemExit(f"{name}: {exc}")
        got = score_cache(pairs, path)
        if got is None:
            print(f"{name}: not every pair has a reply yet, so it is not scored", file=sys.stderr)
            continue
        rows.append(line(f"{name} live, {args.samples} samples", got))

    if not args.skip_coma:
        started = time.perf_counter()
        coma = score(pairs, run_coma(pairs, tables))
        print(f"coma finished in {time.perf_counter() - started:.0f}s", file=sys.stderr)
        rows.append(line("COMA, instances only", coma))

    cache = ROOT / "reports" / "sotab_sm_predictions"
    for name, label, path in (
        ("gemini", "Gemini 3.5 Flash-Lite", cache / "gemini.json"),
        ("groq", "Groq gpt-oss-120b", cache / "groq.json"),
    ):
        if not path.is_file():
            print(f"missing {path}", file=sys.stderr)
            continue
        rows.append(line(label, score_cache(pairs, path)))

    ollama_runs = []
    run_lines = []
    for path in sorted((ROOT / "reports" / "repeats").glob("run_*/ollama.json")):
        got = score_cache(pairs, path)
        if got is None:
            continue
        ollama_runs.append(got)
        run_lines.append(line(path.parent.name.replace("run_", ""), got))
    if ollama_runs:
        avg = tuple(sum(run[i] for run in ollama_runs) / len(ollama_runs) for i in range(6))
        rows.append(line(f"Local gpt-oss-20b (mean of {len(ollama_runs)} runs)", avg))

    for label, f1 in PAPER_F1.items():
        rows.append(f"| {label} |  |  |  |  |  | {f1:.2f} |")

    if run_lines:
        rows.append("")
        rows.append("| Run | TP | FP | FN | Precision | Recall | F1 |")
        rows.append("| ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        rows.extend(run_lines)

    text = "\n".join(rows) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
