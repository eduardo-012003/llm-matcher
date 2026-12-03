"""Score classical matchers and this project's providers on WDC SOTAB-SM.

SOTAB-SM (https://webdatacommons.org/structureddata/smb/) ships schema.org web
tables with the column headers removed, plus labeled candidate correspondences
between columns of table pairs. Following the benchmark, every method is run
once per table pair, each labeled candidate counts as predicted when the method
returns that exact column pair, and precision, recall, and F1 are computed over
the labeled candidates of the test split. Unlabeled predictions are ignored.

Classical matchers come from the Valentine suite, as in the benchmark paper.
Their acceptance threshold is tuned on the validation split and then applied to
the test split.

    python benchmarks/sotab_sm.py --data benchmarks/data/sotab_sm_v100
    python benchmarks/sotab_sm.py --methods coma,jaccard_levenshtein --output reports/sotab_sm.json
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import types
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

# Valentine imports its distribution-based matcher eagerly, and that matcher needs
# POT, which has no wheel for every Python version. It is not used here.
try:
    import ot  # noqa: F401
except ImportError:
    _ot = types.ModuleType("ot")
    _ot.emd2 = None
    sys.modules["ot"] = _ot

from valentine import valentine_match  # noqa: E402
from valentine.algorithms import Coma, Cupid, JaccardDistanceMatcher  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from schema_matching_tool.cli import load_dotenv  # noqa: E402
from schema_matching_tool.models import Case, Column, Schema, Table  # noqa: E402
from schema_matching_tool.parse import ParseError  # noqa: E402
from schema_matching_tool.providers.chat import ProviderError  # noqa: E402
from schema_matching_tool.providers.factory import MissingCredential, build_provider  # noqa: E402
from schema_matching_tool.providers.http import RateLimited  # noqa: E402

CLASSICAL = {
    "coma": [
        {"use_instances": True, "use_schema": False, "delta": delta} for delta in (0.05, 0.15, 0.3, 0.5, 1.0)
    ],
    "coma_schema_instances": [
        {"use_instances": True, "use_schema": True, "delta": delta} for delta in (0.05, 0.15, 0.3, 0.5, 1.0)
    ],
    "cupid": [
        {"th_accept": th_accept, "w_struct": w_struct}
        for th_accept in (0.5, 0.7)
        for w_struct in (0.2, 0.5)
    ],
    "jaccard_levenshtein": [{"threshold_dist": dist} for dist in (0.5, 0.6, 0.7, 0.8, 0.9)],
}
MATCHERS = {
    "coma": Coma,
    "coma_schema_instances": Coma,
    "cupid": Cupid,
    "jaccard_levenshtein": JaccardDistanceMatcher,
}
LLMS = ("gemini", "groq")
NAIVE_AVERAGE = "naive_average"
# A pair both models returned is kept when the mean of their confidences is above this.
# It is fixed in advance. It is not chosen by searching the test labels.
NAIVE_THRESHOLD = 0.5
METHODS = ("same_index", *CLASSICAL, "baseline", *LLMS, NAIVE_AVERAGE)
THRESHOLDS = tuple(round(step / 20, 2) for step in range(20))
MAX_ATTEMPTS = 8
DAILY_QUOTA = re.compile(r"per.?day|\bTPD\b|\bRPD\b", re.IGNORECASE)
ACCOUNT_ERROR = re.compile(r"HTTP 40[1234]\b")

# F1 (%) on the SOTAB-SM 100-table test split, Table 4 of the benchmark page.
PUBLISHED = {
    "COMA (COMA 3.0, instances)": 29.61,
    "Cupid": None,
    "Jaccard-Levenshtein": 44.29,
    "RoBERTa (fine-tuned, 100 tables)": 56.35,
    "GPT-3.5, Table-GPT prompt": 32.54,
    "GPT-3.5, rules prompt": 23.03,
    "GPT-4, Table-GPT prompt": 55.42,
    "GPT-4, rules prompt": 55.89,
}

SAMPLE_VALUES = 5
SAMPLE_CHARS = 80


@dataclass
class TablePair:
    left: str
    right: str
    candidates: list[tuple[str, str, int]]


@dataclass
class Score:
    tp: int
    fp: int
    fn: int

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

    def as_dict(self) -> dict[str, float | int]:
        return {
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1": round(self.f1, 4),
            "tp": self.tp,
            "fp": self.fp,
            "fn": self.fn,
        }


def load_split(root: Path, split: str) -> list[TablePair]:
    """Group a split's candidates by unordered table pair, oriented by sorted name."""

    files = list((root / split).glob(f"{split}_correspondences_*.csv"))
    if len(files) != 1:
        raise SystemExit(f"Expected one {split}_correspondences_*.csv under {root / split}")
    grouped: dict[tuple[str, str], dict[tuple[str, str], int]] = defaultdict(dict)
    with files[0].open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            left, right = row["table_name_left"], row["table_name_right"]
            lcol, rcol = row["column_index_left"], row["column_index_right"]
            if left > right:
                left, right, lcol, rcol = right, left, rcol, lcol
            grouped[(left, right)][(lcol, rcol)] = int(row["label"])
    return [
        TablePair(left, right, [(lcol, rcol, label) for (lcol, rcol), label in sorted(cands.items())])
        for (left, right), cands in sorted(grouped.items())
    ]


class Tables:
    def __init__(self, root: Path, split: str) -> None:
        self.directory = root / split / "tables"
        self._cache: dict[str, pd.DataFrame] = {}

    def get(self, name: str) -> pd.DataFrame:
        if name not in self._cache:
            frame = pd.read_json(self.directory / name, compression="gzip", lines=True)
            frame.columns = [str(column) for column in frame.columns]
            for column in frame.columns:
                if frame[column].map(lambda value: isinstance(value, (list, dict))).any():
                    frame[column] = frame[column].map(_flatten)
            self._cache[name] = frame
        return self._cache[name]


def _flatten(value: object) -> object:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def score(pairs: list[TablePair], predicted: dict[tuple[str, str], set[tuple[str, str]]]) -> Score:
    tp = fp = fn = 0
    for pair in pairs:
        chosen = predicted.get((pair.left, pair.right), set())
        for lcol, rcol, label in pair.candidates:
            hit = (lcol, rcol) in chosen
            if hit and label:
                tp += 1
            elif hit:
                fp += 1
            elif label:
                fn += 1
    return Score(tp, fp, fn)


def classical_scores(
    name: str, params: dict[str, object], pairs: list[TablePair], tables: Tables
) -> dict[tuple[str, str], object]:
    results = {}
    for index, pair in enumerate(pairs, 1):
        matcher = MATCHERS[name](**params)
        results[(pair.left, pair.right)] = valentine_match(
            [tables.get(pair.left), tables.get(pair.right)],
            matcher,
            df_names=["left", "right"],
        )
        print(f"  {name} {index}/{len(pairs)}", end="\r", file=sys.stderr)
    print(file=sys.stderr)
    return results


def select(raw: dict[tuple[str, str], object], threshold: float | None) -> dict[tuple[str, str], set[tuple[str, str]]]:
    chosen = {}
    for key, results in raw.items():
        selected = results.one_to_one_hungarian(threshold=threshold)
        chosen[key] = {_oriented(column_pair) for column_pair in selected}
    return chosen


def _oriented(column_pair) -> tuple[str, str]:
    if column_pair.source_table == "left":
        return (column_pair.source_column, column_pair.target_column)
    return (column_pair.target_column, column_pair.source_column)


def run_classical(name: str, root: Path) -> dict[str, object]:
    """Pick parameters and threshold by validation F1, then score that setting on test."""

    valid_pairs, test_pairs = load_split(root, "valid"), load_split(root, "test")
    valid_tables = Tables(root, "valid")
    grid: list[dict[str, object]] = []
    best: tuple[float, dict[str, object], float | None] | None = None
    for params in CLASSICAL[name]:
        valid_raw = classical_scores(name, params, valid_pairs, valid_tables)
        for threshold in (None, *THRESHOLDS):
            f1 = score(valid_pairs, select(valid_raw, threshold)).f1
            grid.append({"params": params, "threshold": threshold, "valid_f1": round(f1, 4)})
            if best is None or f1 > best[0]:
                best = (f1, params, threshold)
    assert best is not None
    _, params, threshold = best
    test_raw = classical_scores(name, params, test_pairs, Tables(root, "test"))
    return {
        "method": name,
        "params": params,
        "threshold": "valentine default" if threshold is None else threshold,
        "valid_f1": round(best[0], 4),
        "test": score(test_pairs, select(test_raw, threshold)).as_dict(),
        "grid": grid,
    }


def run_same_index(root: Path) -> dict[str, object]:
    """Reference rule: column i of the left table matches column i of the right table."""

    test_pairs = load_split(root, "test")
    predicted = {
        (pair.left, pair.right): {(lcol, rcol) for lcol, rcol, _ in pair.candidates if lcol == rcol}
        for pair in test_pairs
    }
    return {"method": "same_index", "test": score(test_pairs, predicted).as_dict()}


def to_case(pair: TablePair, tables: Tables, samples: int = SAMPLE_VALUES) -> Case:
    return Case(
        id=f"{_short(pair.left)}__{_short(pair.right)}",
        description=(
            "Two web tables of schema.org data with the column headers removed; columns are "
            "identified by position. Match columns that hold the same kind of values."
        ),
        source=_schema("left", tables.get(pair.left), samples),
        target=_schema("right", tables.get(pair.right), samples),
        matches=(),
    )


def _short(name: str) -> str:
    return name.removesuffix("_September2020_CPA.json.gz")


def _schema(label: str, frame: pd.DataFrame, samples: int = SAMPLE_VALUES) -> Schema:
    columns = []
    for column in frame.columns:
        values = frame[column].dropna().astype(str).map(str.strip)
        values = values[values != ""].drop_duplicates()
        shown = tuple(value[:SAMPLE_CHARS] for value in values.head(samples))
        columns.append(Column(name=column, type=_type_name(frame[column]), samples=shown))
    return Schema(name=label, tables=(Table(name=label, columns=tuple(columns)),))


def _type_name(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    return "text"


def run_provider(name: str, root: Path, cache_dir: Path, timeout: float) -> dict[str, object]:
    test_pairs = load_split(root, "test")
    tables = Tables(root, "test")
    cache_path = cache_dir / f"{name}.json"
    cache: dict[str, list[object]] = {}
    if cache_path.is_file():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    provider = build_provider(name, timeout=timeout)
    predicted: dict[tuple[str, str], set[tuple[str, str]]] = {}
    errors: list[str] = []
    try:
        for index, pair in enumerate(test_pairs, 1):
            case = to_case(pair, tables)
            stored = _cached_confidences(cache.get(case.id))
            if stored is None:
                try:
                    result = _match_with_retry(provider, case)
                except RateLimited as exc:
                    errors.append(f"{case.id}: {exc}")
                    print(f"\n  {name}: stopping, quota exhausted ({exc})", file=sys.stderr)
                    break
                except (ProviderError, ParseError) as exc:
                    errors.append(f"{case.id}: {exc}")
                    print(f"\n  {name}: {case.id}: {exc}", file=sys.stderr)
                    if ACCOUNT_ERROR.search(str(exc)):
                        print(f"\n  {name}: stopping, the API rejected the key or model ({exc})", file=sys.stderr)
                        break
                    continue
                cache[case.id] = [
                    {
                        "source": match.source.partition(".")[2],
                        "target": match.target.partition(".")[2],
                        "confidence": match.confidence,
                    }
                    for match in result.matches
                ]
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(json.dumps(cache, indent=1), encoding="utf-8")
                stored = _cached_confidences(cache[case.id])
            assert stored is not None
            predicted[(pair.left, pair.right)] = set(stored)
            print(f"  {name} {index}/{len(test_pairs)}", end="\r", file=sys.stderr)
    finally:
        close = getattr(provider, "close", None)
        if close is not None:
            close()
    print(file=sys.stderr)
    model = getattr(provider, "model", None)
    return {
        "method": name,
        "model": model,
        "answered": len(predicted),
        "pairs": len(test_pairs),
        "test": score(test_pairs, predicted).as_dict(),
        "errors": errors,
    }


def _cached_confidences(entry: object) -> dict[tuple[str, str], float] | None:
    """Return pair to confidence, or None when this cache entry has no confidences.

    The first scored run stored bare ``[source, target]`` pairs. Those entries are
    treated as missing so a later run can ask the models for the confidence it did
    not keep.
    """

    if not isinstance(entry, list):
        return None
    parsed: dict[tuple[str, str], float] = {}
    for item in entry:
        if not isinstance(item, dict):
            return None
        source, target, confidence = item.get("source"), item.get("target"), item.get("confidence")
        if not isinstance(source, str) or not isinstance(target, str):
            return None
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            return None
        parsed[(source, target)] = float(confidence)
    return parsed


def load_confidence_cache(path: Path) -> dict[str, dict[tuple[str, str], float]] | None:
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        return None
    loaded: dict[str, dict[tuple[str, str], float]] = {}
    for case_id, entry in payload.items():
        parsed = _cached_confidences(entry)
        if parsed is None:
            return None
        loaded[str(case_id)] = parsed
    return loaded


def average_agreed(
    left: dict[tuple[str, str], float],
    right: dict[tuple[str, str], float],
    threshold: float,
) -> set[tuple[str, str]]:
    """Keep a pair both models returned when the mean confidence is above ``threshold``.

    A pair returned by only one model has no second confidence, so it is left out.
    The comparison is strict: a mean equal to the threshold is not accepted.
    """

    agreed = left.keys() & right.keys()
    return {pair for pair in agreed if (left[pair] + right[pair]) / 2 > threshold}


def run_naive_average(root: Path, cache_dir: Path, threshold: float = NAIVE_THRESHOLD) -> dict[str, object]:
    test_pairs = load_split(root, "test")
    tables = Tables(root, "test")
    gemini = load_confidence_cache(cache_dir / "gemini.json")
    groq = load_confidence_cache(cache_dir / "groq.json")
    if gemini is None or groq is None:
        raise SystemExit(
            "Naive average needs confidence scores in the Gemini and Groq caches. "
            "Re-run both providers so each saved pair includes a confidence."
        )
    predicted: dict[tuple[str, str], set[tuple[str, str]]] = {}
    agreed = kept = 0
    for pair in test_pairs:
        case_id = to_case(pair, tables).id
        left = gemini.get(case_id, {})
        right = groq.get(case_id, {})
        agreed += len(left.keys() & right.keys())
        chosen = average_agreed(left, right, threshold)
        kept += len(chosen)
        predicted[(pair.left, pair.right)] = chosen
    return {
        "method": NAIVE_AVERAGE,
        "model": "gemini-3.5-flash-lite + openai/gpt-oss-120b",
        "threshold": threshold,
        "rule": "both models returned the pair and the mean confidence is above the threshold",
        "agreed_pairs": agreed,
        "accepted_pairs": kept,
        "answered": len(predicted),
        "pairs": len(test_pairs),
        "test": score(test_pairs, predicted).as_dict(),
        "errors": [],
    }


def _match_with_retry(provider, case: Case):
    """Wait out per-minute limits; re-raise daily-quota errors so the run can stop and resume later."""

    for attempt in range(MAX_ATTEMPTS):
        try:
            return provider.match(case)
        except RateLimited as exc:
            if DAILY_QUOTA.search(str(exc)) or attempt == MAX_ATTEMPTS - 1:
                raise
            wait = exc.retry_after if exc.retry_after is not None else min(90.0, 5.0 * 2**attempt)
            print(f"\n  rate limited, waiting {wait:.0f}s", file=sys.stderr)
            time.sleep(wait + 1)
    raise AssertionError("unreachable")


LABELS = {
    "same_index": "Same column index (reference rule)",
    "coma": "COMA (Valentine port, instances)",
    "coma_schema_instances": "COMA (Valentine port, schema + instances)",
    "cupid": "Cupid (Valentine)",
    "jaccard_levenshtein": "Jaccard-Levenshtein (Valentine)",
    "baseline": "schema-match baseline (lexical)",
    NAIVE_AVERAGE: f"Naive average confidence (Gemini and gpt-oss, above {NAIVE_THRESHOLD:.2f})",
}


def render(rows: list[dict[str, object]]) -> str:
    lines = [
        "| Method | Precision | Recall | F1 (ours) | F1 (published) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    published_for = {
        "coma": PUBLISHED["COMA (COMA 3.0, instances)"],
        "jaccard_levenshtein": PUBLISHED["Jaccard-Levenshtein"],
        "cupid": None,
    }
    for row in rows:
        name = str(row["method"])
        label = LABELS.get(name) or f"{name.capitalize()} ({row.get('model')})"
        if "answered" in row and row["answered"] < row["pairs"]:
            label += f" — incomplete, {row['answered']}/{row['pairs']} pairs"
        test = row["test"]
        published = published_for.get(name)
        if name == "cupid":
            shown = "n/a (label-based)"
        else:
            shown = "" if published is None else f"{published:.2f}"
        lines.append(
            f"| {label} | {100 * test['precision']:.2f} | {100 * test['recall']:.2f} | "
            f"{100 * test['f1']:.2f} | {shown} |"
        )
    for label in ("RoBERTa (fine-tuned, 100 tables)", "GPT-3.5, Table-GPT prompt", "GPT-3.5, rules prompt",
                  "GPT-4, Table-GPT prompt", "GPT-4, rules prompt"):
        lines.append(f"| {label} | | | | {PUBLISHED[label]:.2f} |")
    return "\n".join(lines)


def _merge_rows(previous: list[dict[str, object]], fresh: list[dict[str, object]]) -> list[dict[str, object]]:
    """Keep methods this run did not repeat, and replace the ones it did."""

    by_name = {str(row.get("method")): row for row in previous if isinstance(row, dict)}
    for row in fresh:
        by_name[str(row["method"])] = row
    return [by_name[name] for name in METHODS if name in by_name]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=Path("benchmarks/data/sotab_sm_v100"))
    parser.add_argument("--methods", default="all", help=f"Comma-separated: {', '.join(METHODS)}")
    parser.add_argument("--cache", type=Path, default=Path("reports/sotab_sm_predictions"))
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--output", type=Path, help="Write the full results as JSON")
    parser.add_argument("--markdown", type=Path, help="Write the results table as Markdown")
    args = parser.parse_args(argv)
    load_dotenv(Path(".env"))

    names = list(METHODS) if args.methods == "all" else [n.strip() for n in args.methods.split(",") if n.strip()]
    if NAIVE_AVERAGE in names:
        names = [name for name in names if name != NAIVE_AVERAGE] + [NAIVE_AVERAGE]
    unknown = [n for n in names if n not in METHODS]
    if unknown:
        parser.error(f"unknown method {unknown[0]!r}")

    rows: list[dict[str, object]] = []
    for name in names:
        started = time.perf_counter()
        print(f"running {name}", file=sys.stderr)
        if name == "same_index":
            row = run_same_index(args.data)
        elif name == NAIVE_AVERAGE:
            row = run_naive_average(args.data, args.cache)
        elif name in CLASSICAL:
            row = run_classical(name, args.data)
        else:
            try:
                row = run_provider(name, args.data, args.cache, args.timeout)
            except MissingCredential as exc:
                print(f"skipping {exc.provider}: set {exc.env_var}", file=sys.stderr)
                continue
        row["seconds"] = round(time.perf_counter() - started, 1)
        rows.append(row)

    if args.output is not None and args.output.is_file():
        previous = json.loads(args.output.read_text(encoding="utf-8")).get("rows", [])
        rows = _merge_rows(previous, rows)
    table = render(rows)
    print(table)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"rows": rows}, indent=2) + "\n", encoding="utf-8")
    if args.markdown is not None:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(table + "\n", encoding="utf-8")
    incomplete = any("answered" in row and row["answered"] < row["pairs"] for row in rows)
    return 3 if incomplete else 0


if __name__ == "__main__":
    raise SystemExit(main())
