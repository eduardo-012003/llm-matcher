# SchemaMatchingTool

SchemaMatchingTool asks three LLM APIs to align columns between a source database schema and a target schema, then scores those alignments against a ground-truth dataset.

Each provider gets the same instructions. A match is a one-to-one pair of columns that store the same real-world attribute, written as `table.column`. Columns with no counterpart are left unmatched. The bundled cases include distractors on purpose: a buyer checkout note is not a warehouse memo, and a phone number or advisor name with no counterpart must stay unmatched.

## Providers

| Provider | API | Environment variable | Default model |
| --- | --- | --- | --- |
| `openai` | [Chat Completions](https://api.openai.com/v1/chat/completions) | `OPENAI_API_KEY` | `gpt-4.1-mini` |
| `anthropic` | [Messages](https://api.anthropic.com/v1/messages) | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` |
| `gemini` | [generateContent](https://generativelanguage.googleapis.com/v1beta/models) | `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | `gemini-2.5-flash` |
| `groq` | [OpenAI-compatible Chat Completions](https://api.groq.com/openai/v1/chat/completions) | `GROQ_API_KEY` | `openai/gpt-oss-120b` |
| `baseline` | none | none | name similarity only |

Override a model with `OPENAI_MODEL`, `ANTHROPIC_MODEL`, `GEMINI_MODEL`, `GROQ_MODEL`, or pass `--model` when you run a single provider. Keys are read from the environment or a `.env` file in the working directory. They are sent as request headers and are not written into reports.

`baseline` is a deterministic lexical matcher (token overlap, a short abbreviation list such as `qty`/`quantity`, and compatible types). It keeps a pair when the score is at least 0.40. It is there so you can check the metrics before spending API calls. Renames such as `customer_id` → `party_id` are left for the models.

## Metrics

A predicted pair is a true positive when that exact `(source, target)` pair is in the ground truth.

- **Precision** = true positives / predicted pairs
- **Recall** = true positives / ground-truth pairs
- **F1** = harmonic mean of precision and recall

A provider that returns no pairs scores precision 0 when the ground truth is non-empty. When both sides are empty, precision, recall, and F1 are 1.

`evaluate` prints one row per case, then:

- **micro** pools the true-positive, false-positive, and false-negative counts across cases
- **macro** averages precision, recall, and F1 with equal weight per case

Reports also list the false-positive and false-negative pairs.

On the bundled dataset the baseline, which does not call a model, currently scores:

```
case             precision   recall       f1   tp   fp   fn
ecommerce            1.000    0.533    0.696    8    0    7
university           1.000    0.727    0.842    8    0    3
micro                1.000    0.615    0.762   16    0   10
macro                1.000    0.630    0.769   16    0   10
```

Precision stays at 1.0 because the threshold is conservative. The misses are mostly renames (`customers.customer_id` → `party.party_id`, `student.student_id` → `person.person_id`) and a few weak name overlaps such as `order_total` → `merchandise_total`.

## Run it

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --group dev
cp .env.example .env
uv run schema-match providers
uv run schema-match cases
uv run schema-match evaluate --provider baseline
uv run schema-match evaluate --provider openai,anthropic,gemini --output reports/llm.json
uv run schema-match match --case ecommerce --provider openai
```

`--provider all` (the `evaluate` default) runs the baseline and every LLM whose API key is set, and prints a skip line for the others. Asking for one provider by name exits with status 2 when its key is missing, and status 1 when a call or a response cannot be parsed.

`--case` accepts a bundled id (`ecommerce`, `university`) or a path to your own JSON file. `--data` on `evaluate` accepts a file or a directory of JSON cases.

## Ground-truth files

Bundled cases live in `src/schema_matching_tool/data/ground_truth/`. A case file looks like this:

```json
{
  "id": "ecommerce",
  "description": "Online shop tables aligned to a warehouse ERP.",
  "source": {
    "name": "shop",
    "tables": [
      {
        "name": "customers",
        "columns": [
          {
            "name": "email",
            "type": "varchar",
            "description": "Login email address",
            "samples": ["ada@example.com"]
          }
        ]
      }
    ]
  },
  "target": {
    "name": "erp",
    "tables": [
      {
        "name": "party",
        "columns": [
          {
            "name": "email_address",
            "type": "varchar",
            "description": "Primary email"
          }
        ]
      }
    ]
  },
  "matches": [
    {"source": "customers.email", "target": "party.email_address"}
  ]
}
```

Ground truth is one-to-one: a column may appear on only one side of `matches`, and both ids must exist. Table and column names cannot contain `.`. `samples` is optional and is included in the prompt.

Add a file under that directory, or point `--data` at your own directory. `uv run pytest` checks that the bundled files are valid and that precision, recall, and F1 behave on known pairs. The LLM clients are tested with recorded HTTP responses, so the suite does not call the network.

## SOTAB-SM benchmark

`benchmarks/sotab_sm.py` scores Gemini and Groq on the test split of [WDC SOTAB-SM](https://webdatacommons.org/structureddata/smb/) (100-table variant) next to COMA, Cupid, and Jaccard-Levenshtein from [Valentine](https://github.com/delftdata/valentine). SOTAB-SM tables have no column headers, so columns are identified by position and matched on their values. Each method runs once per table pair, and precision, recall, and F1 are computed over the 1,522 labeled candidate correspondences (226 positive). Classical matcher parameters and thresholds are chosen on the validation split.

On Windows, one command sets up a virtualenv, downloads the data, runs the tests and every matcher, and writes `reports/sotab_sm.md` and `reports/sotab_sm.json`:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_experiment.ps1
```

LLM predictions are cached in `reports/sotab_sm_predictions/`, so a rerun only asks for pairs that are still missing. Per-minute rate limits are waited out. When a daily quota runs out, the script stops that provider, marks its row incomplete, and exits with status 3; rerun it later to finish.

## Layout

- `src/schema_matching_tool/providers/` — OpenAI, Anthropic, Gemini, and the baseline
- `src/schema_matching_tool/prompt.py` — the shared instructions
- `src/schema_matching_tool/parse.py` — JSON extraction and one-to-one conflict resolution
- `src/schema_matching_tool/metrics.py` — precision, recall, F1, micro and macro averages
- `src/schema_matching_tool/cli.py` — `schema-match`
