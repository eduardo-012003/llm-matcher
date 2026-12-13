# Schema matcher

Small Python tool that asks a language model which columns in two tables are the same attribute. It was built for migration work: as a first-pass schema-matching check before running data migration scripts.

The prompt requires 5 sample rows returns a JSON list of one-to-one pairs.

## Models

| Name     | Where it runs | Env var          | Default model           |
| -------- | ------------- | ---------------- | ----------------------- |
| `gemini` | Google        | `GEMINI_API_KEY` | `gemini-3.5-flash-lite` |
| `groq`   | Groq          | `GROQ_API_KEY`   | `openai/gpt-oss-120b`   |
| `ollama` | this machine  | none             | `gpt-oss:20b`           |

Put the keys in `.env`. See `.env.example`.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m schema_matching_tool cases
.\.venv\Scripts\python -m schema_matching_tool evaluate --provider gemini,groq
```

## Benchmark

`benchmarks/sotab_sm.py` scores the test split of WDC SOTAB-SM (100-table version): 20 tables, 93 pairs, 1,522 labeled column pairs. COMA is the only classical matcher, and it uses cell values only. Gemini, Groq, and the local model are scored from the saved replies in `reports/`. GPT-3.5 and GPT-4 are the published numbers from the benchmark page, not reruns.

The training split and the validation split are not in this folder. The numbers in the paper are on the test split.

```powershell
powershell -ExecutionPolicy Bypass -File .\run_experiment.ps1
```

That installs the packages, runs the tests, runs COMA, and rewrites `reports/sotab_sm.md`. It does not call Gemini or Groq again - to call the models on the benchmark again:

```powershell
.\.venv\Scripts\python benchmarks\sotab_sm.py --live gemini,groq --skip-coma
.\.venv\Scripts\python benchmarks\sotab_sm.py --live ollama --skip-coma
.\.venv\Scripts\python benchmarks\sotab_sm.py --live ollama --samples 8 --skip-coma
```

Replies go to `reports/live/samples_NN/<model>.json`, one entry per table pair, and the table goes to `reports/live/sotab_sm.md`. The saved replies used in the paper are not touched. If a call fails or a quota runs out, run the same command again; pairs that already have a reply are skipped.

## Layout

- `src/schema_matching_tool/` the matcher, the prompt, the JSON parser, and the three model clients
- `benchmarks/sotab_sm.py` the test-split score
- `benchmarks/data/sotab_sm_v100/test/` the tables and the label file
- `reports/` saved model replies and the results table
