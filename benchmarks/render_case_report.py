"""Write the pair-by-pair record of the scored SOTAB-SM test run.

The language-model sections use the cached parses in reports/sotab_sm_predictions/.
Those files are the scored output. Raw HTTP bodies were not stored.

Classical sections are recomputed with the parameters frozen in reports/sotab_sm.json.
Recomputing is deterministic for these matchers. The script checks that the pooled
true-positive, false-positive, and false-negative counts match that file.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))

import sotab_sm as s  # noqa: E402
from schema_matching_tool.prompt import SYSTEM_PROMPT, user_prompt  # noqa: E402
from schema_matching_tool.providers.baseline import BaselineProvider  # noqa: E402

REPORT = ROOT / "reports" / "sotab_sm.json"
CACHE = ROOT / "reports" / "sotab_sm_predictions"
OUT = ROOT / "docs" / "sotab-sm-all-cases.md"

FROZEN = {
    "same_index": None,
    "baseline": None,
    "coma": ({"use_instances": True, "use_schema": False, "delta": 0.5}, 0.0),
    "coma_schema_instances": ({"use_instances": True, "use_schema": True, "delta": 0.05}, 0.0),
    "cupid": ({"th_accept": 0.5, "w_struct": 0.2}, 0.7),
    "jaccard_levenshtein": ({"threshold_dist": 0.6}, 0.0),
}

TITLES = {
    "same_index": "Same column index",
    "baseline": "Lexical baseline",
    "coma": "COMA, values only",
    "coma_schema_instances": "COMA, names and values",
    "cupid": "Cupid",
    "jaccard_levenshtein": "Jaccard-Levenshtein",
    "gemini": "Gemini 3.5 Flash-Lite",
    "groq": "Groq gpt-oss-120b",
}


def classify(predicted: set[tuple[str, str]], labeled: dict[tuple[str, str], int]):
    gold = {pair for pair, label in labeled.items() if label}
    tp, fp, ignored = [], [], []
    for pair in sorted(predicted, key=lambda item: (int(item[0]), int(item[1]))):
        label = labeled.get(pair)
        if label is None:
            ignored.append(pair)
        elif label:
            tp.append(pair)
        else:
            fp.append(pair)
    fn = sorted(gold - predicted, key=lambda item: (int(item[0]), int(item[1])))
    return tp, fp, fn, ignored


def arrow(pair: tuple[str, str]) -> str:
    return f"left.{pair[0]} → right.{pair[1]}"


def rows_used(frame) -> int:
    """Valentine keeps the first 1000 rows that contain at least one non-empty cell."""

    kept = 0
    for _, row in frame.iterrows():
        if any(s.pd.notna(value) and str(value) != "" for value in row.values):
            kept += 1
            if kept >= 1000:
                return 1000
    return kept


def main() -> None:
    data = ROOT / "benchmarks" / "data" / "sotab_sm_v100"
    pairs = s.load_split(data, "test")
    tables = s.Tables(data, "test")
    gemini = json.loads((CACHE / "gemini.json").read_text(encoding="utf-8"))
    groq = json.loads((CACHE / "groq.json").read_text(encoding="utf-8"))
    published = {
        row["method"]: row["test"]
        for row in json.loads(REPORT.read_text(encoding="utf-8"))["rows"]
    }

    predicted: dict[str, dict[tuple[str, str], set[tuple[str, str]]]] = {
        name: {} for name in (*FROZEN, "gemini", "groq")
    }
    scores_by_pair: dict[str, dict[tuple[str, str], dict[tuple[str, str], float]]] = {
        name: {} for name in ("coma", "coma_schema_instances", "cupid", "jaccard_levenshtein")
    }

    print(f"scoring {len(pairs)} pairs", file=sys.stderr)
    for index, pair in enumerate(pairs, 1):
        key = (pair.left, pair.right)
        case = s.to_case(pair, tables)
        predicted["gemini"][key] = _pair_set(gemini[case.id])
        predicted["groq"][key] = _pair_set(groq[case.id])
        predicted["same_index"][key] = {
            (left, right) for left, right, _ in pair.candidates if left == right
        }
        predicted["baseline"][key] = {
            (item.source.partition(".")[2], item.target.partition(".")[2])
            for item in BaselineProvider().match(case).matches
        }
        for name in scores_by_pair:
            params, threshold = FROZEN[name]
            raw = s.valentine_match(
                [tables.get(pair.left), tables.get(pair.right)],
                s.MATCHERS[name](**params),
                df_names=["left", "right"],
            )
            selected = raw.one_to_one_hungarian(threshold=threshold)
            chosen = {}
            for column_pair, score in selected.items():
                chosen[s._oriented(column_pair)] = float(score)
            scores_by_pair[name][key] = chosen
            predicted[name][key] = set(chosen)
        print(f"  {index}/{len(pairs)}", end="\r", file=sys.stderr)
    print(file=sys.stderr)

    pooled = {}
    for name, by_pair in predicted.items():
        pooled[name] = s.score(pairs, by_pair)
        expected = published.get(name)
        if expected is None:
            continue
        got = pooled[name]
        if (got.tp, got.fp, got.fn) != (expected["tp"], expected["fp"], expected["fn"]):
            raise SystemExit(
                f"{name} recomputed {got.tp}/{got.fp}/{got.fn} "
                f"but the saved run is {expected['tp']}/{expected['fp']}/{expected['fn']}"
            )

    cartesian = labeled_n = positives = 0
    lines: list[str] = []
    add = lines.append
    add("# Every SOTAB-SM test pair, input and output")
    add("")
    add("This is the pair-by-pair record of the scored run summarized in `reports/sotab_sm.md`.")
    add("The pooled counts at the bottom of each method were checked against `reports/sotab_sm.json`")
    add("and match it exactly. Nothing here is a second, fresh call to Gemini or Groq.")
    add("")
    add("## What a test case is")
    add("")
    add("The test split has 20 tables and 93 table pairs. A case is one pair of tables.")
    add("The driver never sends two pairs in one request, and it never sends a batch.")
    add("Each language-model case is one HTTP call. Each classical case is one function call")
    add("on that same pair. Pairs are ordered by the sorted table-file names, which is the")
    add("order in the sections below and the order the APIs were called.")
    add("")
    add("A column is identified by its position. `left.4` means column index 4 of the first")
    add("table. The benchmark deleted the original schema.org property names, so the models")
    add("and the name-based matchers never see a header such as `sku` or `title`.")
    add("")
    add("## How the pairs were chosen")
    add("")
    add("This was not a full Cartesian product, and it was not an all-pairs check.")
    add("")
    add("For two tables with *n* and *m* columns there are *n* × *m* possible column pairs.")
    add("The WDC authors did not label all of them. Their construction, described in")
    add("section 2.1 of the benchmark page, is:")
    add("")
    add("1. Start from the schema.org property labels already annotated on the SOTAB tables.")
    add("2. Treat two columns as a positive match when those labels were judged to be the")
    add("   same attribute, including equivalent properties from different schema.org classes")
    add("   (a book date and a movie date, for example). Each column is used in at most one")
    add("   positive match.")
    add("3. Down-sample the positives so common headers do not dominate the score.")
    add("4. For every remaining positive, draw six negatives from the same table pair:")
    add("   four near misses, chosen with a similarity metric picked from three metrics so")
    add("   the selection itself is not biased toward one matcher, and two uniform random")
    add("   negatives.")
    add("5. Split tables into train, validation, and test so that no table appears in more")
    add("   than one split. This run scores only the test split.")
    add("")
    add("The test file therefore contains 226 positives and 1,296 negatives, 1,522 labeled")
    add("candidates in total. The number of possible pairs across the 93 test cases is larger.")
    add("It is computed below from the column counts. A prediction that is not one of the")
    add("1,522 labeled candidates is reported in this document as **not counted**. It is not")
    add("a true positive, a false positive, or a false negative. The authors left it unlabeled,")
    add("so scoring it as wrong would punish a method for a pair nobody judged.")
    add("")
    add("Status meanings used in every table below:")
    add("")
    add("| Status | Meaning |")
    add("| --- | --- |")
    add("| TP | The method returned this pair, and the label file says it is a match. |")
    add("| FP | The method returned this pair, and the label file says it is not a match. |")
    add("| FN | The label file says it is a match, and the method did not return it. |")
    add("| not counted | The method returned this pair, and the label file does not mention it. |")
    add("")
    add("Precision = TP / (TP + FP), recall = TP / (TP + FN), F1 = 2 × precision × recall /")
    add("(precision + recall), with the counts pooled over all 1,522 candidates. A false")
    add("negative is a missed gold pair. It is not something the model returned.")
    add("")
    add("## What Gemini and Groq were sent")
    add("")
    add("Both models received the same system prompt and the same user prompt for a case.")
    add("The system prompt was sent once per call, as a system instruction. It is printed")
    add("once here. The user prompt for each of the 93 calls is printed in that case's section.")
    add("It is rebuilt by the same function that built it during the run (`user_prompt`), so")
    add("the text is the text that was sent. The calls were serial: the next pair was requested")
    add("only after the previous response had been parsed and appended to the cache.")
    add("")
    add("```text")
    add(SYSTEM_PROMPT.rstrip())
    add("```")
    add("")
    add("The request bodies differed only in the transport and the decoding settings.")
    add("")
    add("Gemini: `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent`")
    add("with the system prompt as `systemInstruction`, the user prompt as the user turn,")
    add("`temperature` 0, and `responseMimeType` `application/json`. Google documents that")
    add("this model ignores `temperature`. The default thinking level, which this run did not")
    add("override, is minimal.")
    add("")
    add("Groq: `POST https://api.groq.com/openai/v1/chat/completions` with model")
    add("`openai/gpt-oss-120b`, `temperature` 0, `response_format` `json_object`,")
    add("`reasoning_effort` `low`, and the same two messages.")
    add("")
    add("The cache stores the parsed column pairs, not the HTTP body. Confidences and")
    add("rationales were used only to break one-to-one ties inside the parser, then discarded.")
    add("This document therefore shows the scored output, which is the list of pairs, and does")
    add("not invent a response body. The scored run recorded zero parse errors for both models.")
    add("")
    add("## What the classical methods were given")
    add("")
    add("The classical methods were also run one pair at a time, in this same order. They")
    add("received no prompt. The input was the two tables as column vectors:")
    add("")
    add("- Column names were the index strings `\"0\"`, `\"1\"`, and so on.")
    add("- Every cell in the gzip file was loaded.")
    add("- Valentine then kept the first 1,000 rows that contain at least one non-empty cell")
    add("  and dropped the rest. The cap is a prefix, not a random sample. Each case below")
    add("  records the file length and how many rows survived that cap.")
    add("- Nested JSON cells were flattened to their JSON text before matching.")
    add("")
    add("Parameters are the ones selected on the validation split and then frozen for the")
    add("test split. They were not refit here.")
    add("")
    add("| Method | Frozen settings | One-to-one cutoff |")
    add("| --- | --- | --- |")
    add("| Same column index | predict `i → i` for every labeled candidate whose two indexes are equal | none |")
    add("| Lexical baseline | token Jaccard on the column id, threshold 0.40, greedy one-to-one | 0.40 |")
    add("| COMA, values only | `use_instances=True`, `use_schema=False`, `delta=0.5` | 0.00 |")
    add("| COMA, names and values | `use_instances=True`, `use_schema=True`, `delta=0.05` | 0.00 |")
    add("| Cupid | `th_accept=0.5`, `w_struct=0.2` | 0.70 |")
    add("| Jaccard-Levenshtein | `threshold_dist=0.6` | 0.00 |")
    add("")
    add("The same-index row only needs to emit pairs that appear in the label file. An")
    add("unlabeled `i → i` would be not counted, so it cannot change TP, FP, or FN. The")
    add("lexical baseline and the Valentine matchers can and do emit unlabeled pairs. Those")
    add("are listed under not counted.")
    add("")
    add("Inlining every cell of every table would repeat the same 20 files across the 93")
    add("pairs and would bury the outputs. The cells are the JSON lines in the two files")
    add("named in each case, under `benchmarks/data/sotab_sm_v100/test/tables/`. The language")
    add("model did not receive those cells. It received the five samples inside its user prompt.")
    add("")
    add("## Index of the 93 calls")
    add("")
    add("| # | Case | Cols | Possible pairs | Labeled | Gold | Gemini TP/FP/FN | Groq TP/FP/FN |")
    add("| ---: | --- | ---: | ---: | ---: | ---: | --- | --- |")

    case_blocks: list[str] = []
    for number, pair in enumerate(pairs, 1):
        key = (pair.left, pair.right)
        left = tables.get(pair.left)
        right = tables.get(pair.right)
        possible = len(left.columns) * len(right.columns)
        labeled = {(a, b): lab for a, b, lab in pair.candidates}
        gold_n = sum(labeled.values())
        cartesian += possible
        labeled_n += len(labeled)
        positives += gold_n
        case = s.to_case(pair, tables)
        g = classify(predicted["gemini"][key], labeled)
        q = classify(predicted["groq"][key], labeled)
        short = f"{s._short(pair.left)} × {s._short(pair.right)}"
        add(
            f"| {number} | {short} | {len(left.columns)}×{len(right.columns)} | {possible} | "
            f"{len(labeled)} | {gold_n} | {len(g[0])}/{len(g[1])}/{len(g[2])} | "
            f"{len(q[0])}/{len(q[1])}/{len(q[2])} |"
        )

        block: list[str] = []
        b = block.append
        b("")
        b(f"## Case {number}: {short}")
        b("")
        b(f"- Left file: `test/tables/{pair.left}` — {len(left)} rows, {len(left.columns)} columns, {rows_used(left)} rows passed to the classical matchers.")
        b(f"- Right file: `test/tables/{pair.right}` — {len(right)} rows, {len(right.columns)} columns, {rows_used(right)} rows passed to the classical matchers.")
        b(f"- Possible column pairs (Cartesian product): {possible}.")
        b(f"- Labeled candidates: {len(labeled)}, of which {gold_n} are positives and {len(labeled) - gold_n} are negatives.")
        b("")
        b("### Labeled candidates")
        b("")
        b("| Pair | Label |")
        b("| --- | --- |")
        for (a, c), lab in sorted(labeled.items(), key=lambda item: (int(item[0][0]), int(item[0][1]))):
            b(f"| {arrow((a, c))} | {'positive' if lab else 'negative'} |")
        b("")
        b("### User prompt sent to Gemini and to Groq")
        b("")
        b("```text")
        b(user_prompt(case).rstrip())
        b("```")
        b("")
        b("### Language-model outputs")
        b("")
        for model, result in (("gemini", g), ("groq", q)):
            tp, fp, fn, ignored = result
            b(f"#### {TITLES[model]}")
            b("")
            b("Scored pairs, in the order stored after one-to-one resolution:")
            b("")
            shown = predicted[model][key]
            if not shown:
                b("The model returned no pairs.")
            else:
                b("| Pair | Status |")
                b("| --- | --- |")
                for item in sorted(shown, key=lambda p: (int(p[0]), int(p[1]))):
                    status = "TP" if item in tp else "FP" if item in fp else "not counted"
                    b(f"| {arrow(item)} | {status} |")
            b("")
            b(f"- True positives ({len(tp)}): {fmt(tp)}")
            b(f"- False positives ({len(fp)}): {fmt(fp)}")
            b(f"- False negatives ({len(fn)}): {fmt(fn)}")
            b(f"- Returned but not counted ({len(ignored)}): {fmt(ignored)}")
            b("")
        b("### Classical outputs")
        b("")
        b("Same label file. A row is one pair the method kept.")
        b("")
        for name in ("same_index", "baseline", "coma", "coma_schema_instances", "cupid", "jaccard_levenshtein"):
            tp, fp, fn, ignored = classify(predicted[name][key], labeled)
            b(f"#### {TITLES[name]}")
            b("")
            chosen = predicted[name][key]
            detail = scores_by_pair.get(name, {}).get(key)
            if not chosen:
                b("No pairs kept.")
            else:
                b("| Pair | Score | Status |")
                b("| --- | ---: | --- |")
                for item in sorted(chosen, key=lambda p: (int(p[0]), int(p[1]))):
                    status = "TP" if item in tp else "FP" if item in fp else "not counted"
                    score = "" if detail is None else f"{detail[item]:.3f}"
                    b(f"| {arrow(item)} | {score} | {status} |")
            b("")
            b(f"- True positives ({len(tp)}): {fmt(tp)}")
            b(f"- False positives ({len(fp)}): {fmt(fp)}")
            b(f"- False negatives ({len(fn)}): {fmt(fn)}")
            b(f"- Returned but not counted ({len(ignored)}): {fmt(ignored)}")
            b("")
        case_blocks.extend(block)

    add("")
    add(
        f"Across the 93 cases the Cartesian product contains {cartesian:,} possible pairs. "
        f"The label file contains {labeled_n:,} of them ({positives} positives and "
        f"{labeled_n - positives:,} negatives). "
        f"{cartesian - labeled_n:,} possible pairs were never judged."
    )
    add("")
    add("## Pooled counts")
    add("")
    add("These are the sums of the case sections. They match `reports/sotab_sm.json`.")
    add("")
    add("| Method | TP | FP | FN | Precision | Recall | F1 |")
    add("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in ("same_index", "baseline", "coma", "coma_schema_instances", "cupid", "jaccard_levenshtein", "gemini", "groq"):
        score = pooled[name]
        add(
            f"| {TITLES[name]} | {score.tp} | {score.fp} | {score.fn} | "
            f"{100 * score.precision:.2f} | {100 * score.recall:.2f} | {100 * score.f1:.2f} |"
        )
    add("")
    add("## How to present the procedure")
    add("")
    add("The experiment has four steps, and each step was kept separate from the test labels.")
    add("")
    add("1. **Fix the cases.** The 93 pairs, the column positions, and the 1,522 labels come")
    add("   from the published test split. This project did not draw new negatives and did not")
    add("   move a table between splits.")
    add("2. **Fit only the classical knobs, and only on validation.** COMA's `delta`, Cupid's")
    add("   thresholds, Jaccard's distance threshold, and the final one-to-one cutoff were")
    add("   chosen by validation F1. The test labels were not looked at during that choice.")
    add("   Gemini and Groq have no fitted threshold.")
    add("3. **Run each method once per test pair.** Language models saw five sample values and")
    add("   the shared instruction. Classical methods saw up to 1,000 non-empty rows and no")
    add("   instruction. Neither family saw the label of the pair it was scoring.")
    add("4. **Score only labeled candidates, pooled.** One precision, one recall, and one F1")
    add("   per method, from the sums in the table above. Per-case counts in the index are the")
    add("   breakdown of those sums, not a second metric.")
    add("")
    lines.extend(case_blocks)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes), cartesian {cartesian}, labeled {labeled_n}")


def _pair_set(entry: list[object]) -> set[tuple[str, str]]:
    pairs = set()
    for item in entry:
        if isinstance(item, dict):
            pairs.add((str(item["source"]), str(item["target"])))
        else:
            pairs.add((str(item[0]), str(item[1])))
    return pairs


def fmt(pairs: list[tuple[str, str]]) -> str:
    if not pairs:
        return "none"
    return ", ".join(arrow(pair) for pair in pairs)


if __name__ == "__main__":
    main()
