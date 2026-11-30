# How this project works, and what the SOTAB-SM experiment showed

This note explains the application, the research it sits on, the exact procedure of the WDC SOTAB-SM run, and the numbers in `reports/sotab_sm.md`. Every score below is from that run (27 November 2026), saved in `reports/sotab_sm.json`. The example prompts and model replies are real: the prompt is the one the code builds for one test table pair, and the model replies were fetched afterward from the same two APIs for that same pair.

## 1. What the application is

Schema matching is the job of deciding which columns in two tables mean the same thing. A shop table might call a column `email` and a warehouse table might call the matching column `email_address`. A matcher proposes pairs. A scorer checks those pairs against a list of pairs that people have already marked as correct.

This repository does that in two layers.

1. A small Python tool, `schema-match`, sends one source schema and one target schema to a language-model API, parses the JSON the model returns, and scores the pairs. It also includes a local matcher that never calls an API. The bundled examples are two hand-written cases, `ecommerce` and `university`.
2. A benchmark driver, `benchmarks/sotab_sm.py`, turns the public WDC SOTAB-SM tables into the same kind of case and scores language models next to classical matchers (COMA, Cupid, Jaccard-Levenshtein) on the benchmark's fixed test split.

`run_experiment.ps1` is the one command that installs dependencies, downloads the data, runs the tests, runs every matcher, and writes the results table.

## 2. Research this builds on

Schema matching has been studied for about thirty years. The standard survey is Erhard Rahm and Philip A. Bernstein, "A survey of approaches to automatic schema matching," *The VLDB Journal* 10 (2001): 334–350. They split methods by the signal they use: column names (label-based), the values stored in the columns (instance-based), the shape of the schema (structure-based), or a mix (hybrid).

The classical methods in this experiment are the ones the WDC benchmark itself uses as difficulty checks:

- **COMA.** Hong-Hai Do and Erhard Rahm, "COMA — A System for Flexible Combination of Schema Matching Approaches," VLDB 2002. Later engineering is in Do and Rahm, "Matching large schemas," *Information Systems* 32 (2007): 857–885, and Daniel Engmann and Sabine Maßmann, "Instance Matching with COMA++," BTW 2007. COMA runs several small matchers (names, paths, value statistics) and combines their scores.
- **Cupid.** Jayant Madhavan, Philip A. Bernstein, and Erhard Rahm, "Generic Schema Matching with Cupid," VLDB 2001. Cupid first compares column names within a data type, then compares the tree context around each column, then blends the two scores.
- **Jaccard-Levenshtein.** An instance baseline from the Valentine suite: pairwise similarity of cell values, then a one-to-one selection. Christos Koutras et al., "Valentine: Evaluating Matching Techniques for Dataset Discovery," ICDE 2021. The code used here is the Python package [delftdata/valentine](https://github.com/delftdata/valentine), version 1.1.1. Its COMA class is a Python port of COMA 3.0 Community Edition, not the original Java program.

The dataset is the Web Data Commons Schema Matching Benchmark, SOTAB-SM task, 100-table variant:

- Benchmark page: Reng Chiz Der and Christian Bizer, [WDC Schema Matching Benchmark](https://webdatacommons.org/structureddata/smb/), released 29 November 2023. Download used here: [sotab_sm_v100.zip](https://github.com/wbsg-uni-mannheim/wdc-smb/raw/main/data/sotab_sm/sotab_sm_v100.zip) from [wbsg-uni-mannheim/wdc-smb](https://github.com/wbsg-uni-mannheim/wdc-smb).
- The tables come from SOTAB, the Schema.org Table Annotation Benchmark. Keti Korini, Ralph Peeters, and Christian Bizer, "SOTAB: The WDC Schema.org Table Annotation Benchmark," SemTab at ISWC 2022, and the [SOTAB page](https://webdatacommons.org/structureddata/sotab/). The cells are schema.org markup extracted from the September 2020 Common Crawl. Column headers are removed and replaced by column indexes, so a matcher cannot read the property name.

The published language-model numbers this experiment is compared with come from Table 4 of that same benchmark page. The authors ran:

- a fine-tuned RoBERTa (Yinhan Liu et al., "RoBERTa: A Robustly Optimized BERT Pretraining Approach," arXiv:1907.11692, 2019), trained for 50 epochs at learning rate 3e-5 and batch size 32 on the benchmark's own training split;
- GPT-3.5 and GPT-4, zero-shot, with two prompts: the prompt from Peng Li et al., "Table-GPT: Table-tuned GPT for Diverse Table Tasks," arXiv:2310.09263 (2023), and a "matching rules" prompt. Both prompts are in the benchmark repo under `src/eval/`.

The two models added in this run are not in that table:

- `gemini-3.5-flash-lite`, Google's Gemini 3.5 Flash-Lite, called through the Gemini `generateContent` API. Google does not publish a parameter count. Documented context window is 1,048,576 tokens and maximum output is 65,536 tokens. Model notes: [Gemini 3.5 Flash-Lite](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite) and the [model card](https://deepmind.google/models/model-cards/gemini-3-5-flash-lite/).
- `openai/gpt-oss-120b`, OpenAI's open-weight mixture-of-experts model, served by Groq. OpenAI's release note (5 August 2025) gives 117 billion total parameters, 5.1 billion active per token, 36 layers, 128 experts with 4 active per token, and a 128k context. [Introducing gpt-oss](https://openai.com/index/introducing-gpt-oss/). Groq's model page rounds the total to 120B and lists a 131,072-token context and 65,536-token output: [Groq docs](https://console.groq.com/docs/model/openai/gpt-oss-120b).

## 3. Folder structure

```
llm-matcher/
  run_experiment.ps1          one PowerShell command for the whole experiment
  README.md                   how to run the tool
  pyproject.toml              package metadata; the console script is schema-match
  .env                        API keys and model ids (never committed)
  .env.example                the same keys, empty
  docs/
    sotab-sm-experiment.md    this note
  src/schema_matching_tool/
    cli.py                    commands: cases, providers, match, evaluate
    models.py                 Column, Table, Schema, Case, PredictedMatch
    dataset.py                loads a case from JSON and checks the ground truth
    prompt.py                 the system prompt and the user prompt
    parse.py                  extracts JSON from a model reply and enforces one-to-one
    metrics.py                precision, recall, F1 for the bundled cases
    evaluate.py               runs a provider over a list of cases
    providers/
      chat.py                 shared match() flow: prompt, complete, parse
      http.py                 HTTP errors, including 429 rate limits
      openai.py               Chat Completions client
      groq.py                 same client pointed at Groq, plus reasoning_effort
      gemini.py               Gemini generateContent client
      anthropic.py            Anthropic client (not used in this experiment)
      baseline.py             local name-overlap matcher
      factory.py              builds a provider from a name and an environment variable
    data/ground_truth/
      ecommerce.json          bundled case, 15 gold pairs
      university.json         bundled case
  benchmarks/
    sotab_sm.py               SOTAB-SM loader, classical matchers, scoring, results table
    data/sotab_sm_v100/       downloaded benchmark (gitignored)
      train/  valid/  test/   each has tables/*.json.gz and one correspondences CSV
  tests/                      25 tests; LLM tests use recorded HTTP responses
  reports/                    gitignored results
    sotab_sm.md               the results table
    sotab_sm.json             scores, the parameter grid, and any errors
    sotab_sm_predictions/     cached column pairs from Gemini and Groq, one file each
```

The bundled `metrics.py` and the benchmark's `score()` answer slightly different questions. Section 8 explains which one produced the table.

## 4. What SOTAB-SM contains

The 100-table variant is the only one used. The benchmark page's Table 2 gives the split. This run uses the same files and the same counts.

| Split | Tables | Table pairs | Positive correspondences | Negative correspondences |
| --- | ---: | ---: | ---: | ---: |
| Train | 60 | 366 | 911 | 5,148 |
| Validation | 20 | 73 | 152 | 865 |
| Test | 20 | 93 | 226 | 1,296 |

A table file is newline-delimited JSON, one row per line, compressed with gzip. Columns are named `"0"`, `"1"`, `"2"`, and so on. There is no header and no column description. The test set has 20 tables but 93 pairs, because each table is paired with several others. Of the 226 true test matches, the authors say 155 connect tables on different topics (a book title and a recipe name, a publishing date and an event date). Those cross-topic matches are the hard part.

The ground-truth file is not "every possible pair." For each true match the authors kept that positive and six negatives from the same table pair: four chosen to look similar, and two random. The test file therefore has 226 + 1,296 = 1,522 labeled candidates. A method can propose a pair that is not in those 1,522. The benchmark score ignores it. Section 8 shows this with numbers.

Train was not used. Validation was used only to pick settings for COMA, Cupid, and Jaccard-Levenshtein. Gemini and Groq saw no training rows and no validation rows. Their only inputs on a pair are five sample values per column.

## 5. How a prompt is built

Only the two language models receive a prompt. The system text is fixed and lives in `src/schema_matching_tool/prompt.py`. The user text is built per case by `Schema.render()` in `models.py` and `to_case()` in `benchmarks/sotab_sm.py`.

For a SOTAB pair the conversion is:

- The left table becomes a schema named `left` with one table named `left`. The right table becomes `right`.
- Column `3` becomes the id `left.3` or `right.3`.
- The type is inferred from the pandas column: `number`, `boolean`, `datetime`, or `text`. In this dataset almost everything is text, including dates and SKUs, because the JSON stores them as strings.
- There is no description. The benchmark removed the headers.
- Up to five distinct non-empty values are attached, each cut at 80 characters.
- The case description tells the model that the headers were removed and that a match means the same kind of value.

The models do not see the other rows, the other tables, the label file, or the fact that six negatives were sampled per positive.

### The system prompt, sent unchanged on every call

```text
You match columns between a source database schema and a target database schema.

A match means the two columns store the same real-world attribute, even when the table names, column names, or types differ. Use the descriptions and sample values, not the names alone.

Rules:
- Identify columns as table.column, using the ids given in the schemas.
- Propose a one-to-one mapping. Each source column appears at most once, and each target column appears at most once.
- Omit columns that have no counterpart. Do not invent columns.
- Do not match columns only because their types agree.
- confidence is a number from 0 to 1.
- Return a single JSON object and nothing else, with this shape:
{"matches":[{"source":"orders.customer_id","target":"sales.buyer_id","confidence":0.91,"rationale":"both identify the customer who placed the order"}]}
```

### A real user prompt from the test set

This is the prompt for `Product_danvilleflorist.org` against `Product_flowers-idaho.com`. The left table has 85 rows and the right table has 333 rows. The model sees five values per column, not those rows.

```text
Case: Product_danvilleflorist.org__Product_flowers-idaho.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Enduring Love Wreath, Unstoppable Romance, Romance Medley, Peace Lily Plant, Cupid's Arrow
  - left.1 (text)  samples: Sympathy and Funeral, Roses Red Birthday for Her Premium Collection Anniversary Love and Romance Valen, Birthday for Her Anniversary Purple Love and Romance Valentine's Day, Green Plants Sympathy and Funeral Business Gifting Lilies Blooming Plants, Pink Valentine's Day Anniversary Love and Romance
  - left.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - left.3 (text)  samples: InStock, OutOfStock
  - left.4 (text)  samples: UFN1188, UFN0991, UFN1861S, UFN1606, UFN1138S

TARGET
Schema right
Table right
  - right.0 (text)  samples: Shake Things Up Cocktail Basket, Bistro Chic, Catch Your Heart, Winter Harmony, Exotic Rose Orchid Vase
  - right.1 (text)  samples: UFN1516, UFN1113, UFN1137, UFN1826, UFN1351
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock
  - right.4 (text)  samples: Gift Baskets Birthday Gift Baskets, Any Occasion Spring Birthday Admin's Week I'm Sorry Flowers, Roses Valentine's Day Birthday Love and Romance, Christmas Winter Hanukkah, Roses Anniversary Orchids Love and Romance Valentine's Day I'm Sorry Flowers
```

Across all 93 test prompts the user text plus the system text is about 352,000 characters, roughly 90,000 tokens if one token is about four characters. The longest prompt is about 8,200 characters. That is why a free Groq account, whose per-minute token cap is small, takes many minutes: the calls are short, but they cannot all be sent in the same minute.

The first rows of the actual tables, which the classical matchers see and the models do not, look like this.

Left table, columns 0–4:

| 0 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Enduring Love Wreath | Sympathy and Funeral | `http://purl.org/goodrelations/v1#DeliveryModeOwnFleet` | InStock | UFN1188 |
| Unstoppable Romance | Roses Red Birthday for Her … Valentine's Day | same delivery URI | OutOfStock | UFN0991 |
| Romance Medley | Birthday for Her Anniversary … Valentine's Day | same delivery URI | OutOfStock | UFN1861S |

Right table, columns 0–4:

| 0 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Shake Things Up Cocktail Basket | UFN1516 | same delivery URI | InStock | Gift Baskets Birthday Gift Baskets |
| Bistro Chic | UFN1113 | same delivery URI | InStock | Any Occasion Spring Birthday … |
| Catch Your Heart | UFN1137 | same delivery URI | InStock | Roses Valentine's Day Birthday Love and Romance |

The columns are not in the same order. Product name is column 0 on both sides. Category text is column 1 on the left and column 4 on the right. The SKU is column 4 on the left and column 1 on the right. Delivery mode and stock status happen to share an index.

The labeled candidates for this pair are 24 of the 25 possible pairs (5 times 5). The four positives are `1→4`, `2→2`, `3→3`, and `4→1`. The pair `0→0` (product name to product name) is true in the obvious sense and both models return it, but it is not in the label file, so the score ignores it. That is a property of the benchmark's sampling, and it matters when you read precision.

## 6. What each method received, and what it returned

Same pair throughout. "Returned" means the pairs kept after the method's own one-to-one step.

### Reference rule: same column index

No model and no similarity. If both tables have a column `i`, predict `i→i`. On this pair that is `0→0`, `1→1`, `2→2`, `3→3`, `4→4`.

Against the label file: `2→2` and `3→3` are true positives, `1→1` and `4→4` are false positives, `0→0` is ignored, and the two crossed gold pairs `1→4` and `4→1` are false negatives. For this pair alone that is precision 2/4 = 0.50, recall 2/4 = 0.50. On the full test set the rule scores 49 true positives, 56 false positives, 177 false negatives: precision 46.67, recall 21.68, F1 29.61.

### schema-match baseline (lexical)

`BaselineProvider` in `providers/baseline.py`. It never sees the cell values in a way that compares their text across columns. It tokenizes the column id (`left.0` contributes the token `0`), tokenizes the description (empty here), and adds 0.1 if the types match. Score = min(1, 0.8 × name Jaccard + 0.2 × description Jaccard + type bonus). A pair is kept at 0.40 or above, then assigned greedily so each column is used once.

Because the ids are `0`, `1`, `2`, `3`, `4`, the only strong name overlap is a column with itself. Every same-index pair scored 0.90. Nothing else passed 0.40. The output is identical to the reference rule, on this pair and on the full test set (the same 49 / 56 / 177). The lexical baseline is informative on the bundled `ecommerce` case, where columns have real names like `email` and `email_address`. On SOTAB-SM the names were deleted, so it has nothing to match except the index.

### COMA, values only

Valentine `Coma(use_instances=True, use_schema=False, delta=0.5)`. Schema matchers are off, so column names are not used. The instance matcher treats each cell as a document, builds a TF-IDF weight over both tables, and scores columns with a max-matching Dice formula. COMA then keeps, for each column, matches within `delta` of that column's best score. `delta=0.5` means "keep a rival only if it scores at least half as high as the best." After that, the benchmark script forces one-to-one with the Hungarian algorithm at a minimum score of 0.0. Both `delta` and that cutoff were chosen because they had the highest F1 on the validation split (validation F1 0.4858). The grid was `delta` in {0.05, 0.15, 0.3, 0.5, 1.0} and a cutoff from 0.00 to 0.95 in steps of 0.05, plus Valentine's own default cutoff.

On this pair COMA returned:

| Left | Right | Score | In the label file |
| --- | --- | ---: | --- |
| 2 | 2 | 1.000 | positive (delivery URI) |
| 3 | 3 | 0.878 | positive (stock status) |
| 1 | 4 | 0.758 | positive (category text) |
| 0 | 0 | 0.446 | not labeled, ignored |
| 4 | 1 | 0.249 | positive (SKU) |

All four gold pairs, and no labeled negative. This pair is a clean win for value matching: the SKU prefixes and the shared URI are strong.

On the full test set: 79 true positives, 58 false positives, 147 false negatives. Precision 57.66, recall 34.96, F1 43.53. That is the best classical result in this run.

### COMA, names plus values

`Coma(use_instances=True, use_schema=True, delta=0.05)`, cutoff 0.0, chosen the same way (validation F1 0.3347). Name, path, leaves, and parents matchers run as well. With headers removed, the name matcher mostly rewards equal indexes.

On this pair it returned `2→2` (1.000), `3→3` (0.939), `0→0` (0.723, ignored), `1→1` (0.500, a labeled negative), and `4→4` (0.500, a labeled negative). It missed both crossed gold pairs. The name signal pulled it back toward the diagonal and made it worse.

Full test set: 54 / 55 / 172, precision 49.54, recall 23.89, F1 32.24.

### Cupid

Valentine `Cupid(th_accept=0.5, w_struct=0.2)`, then Hungarian cutoff 0.7. `th_accept` is Cupid's acceptance threshold inside the algorithm. `w_struct` is the weight of the structural score against the linguistic score; the leaf default in Valentine is 0.2. The grid was `th_accept` in {0.5, 0.7} and `w_struct` in {0.2, 0.5}, times the same cutoff sweep. Best validation F1 was 0.3794.

Cupid is built for named schema elements. Here every column is text and the names are digits, so the linguistic score is high for equal indexes and the tables are flat, so structure does not separate them. On this pair Cupid returned `0→0`, `1→1`, `2→2`, `3→3`, `4→4`, each at 0.866. Same labeled outcome as the reference rule: two true positives, two false positives, two missed crossed pairs.

Full test set: 67 / 41 / 159, precision 62.04, recall 29.65, F1 40.12. The authors mark Cupid "not applicable" on SOTAB-SM because it needs headers. It was run here because the comparison asked for it. Its 40.12 should be read as "what a name-and-structure matcher does when the names are column numbers," not as a reproduction of a published Cupid number. There is no published Cupid number on this task.

### Jaccard-Levenshtein

Valentine `JaccardDistanceMatcher(threshold_dist=0.6)`. It compares values with Jaccard similarity over tokens and Levenshtein distance on the strings, then the script keeps a one-to-one assignment at cutoff 0.0. `threshold_dist` was swept over {0.5, 0.6, 0.7, 0.8, 0.9}. Best validation F1 was 0.3902 at 0.6.

On this pair it returned `2→2` (1.000), `4→1` (0.988), `3→3` (0.500), `1→4` (0.442), and `0→0` (0.199, ignored). Same labeled outcome as value-only COMA: all four gold pairs.

Full test set: 60 / 30 / 166, precision 66.67, recall 26.55, F1 37.97. Precision is the highest of the classical methods. Recall is low: it is sure about near-duplicate values such as SKUs and URIs, and it misses the softer cross-topic matches.

### Gemini 3.5 Flash-Lite

The scored run stored the parsed pairs, not the raw HTTP body. For this pair the cache says Gemini returned `0→0`, `1→4`, `2→2`, `3→3`, `4→1`. That is every gold pair, plus the unlabeled product-name pair. Labeled outcome: 4 true positives, 0 false positives, 0 false negatives.

A later call, made while writing this note, returned this body. It parses to the same five pairs.

```json
{"matches":[
  {"source":"left.0","target":"right.0","confidence":0.95,"rationale":"Both represent product names (flower arrangements/gifts)."},
  {"source":"left.1","target":"right.4","confidence":0.9,"rationale":"Both represent product categories or occasion descriptions."},
  {"source":"left.2","target":"right.2","confidence":1.0,"rationale":"Both contain the exact same GoodRelations delivery mode URI."},
  {"source":"left.3","target":"right.3","confidence":0.95,"rationale":"Both represent inventory availability status (InStock/OutOfStock)."},
  {"source":"left.4","target":"right.1","confidence":0.95,"rationale":"Both represent product SKU or model identifier codes starting with UFN."}
]}
```

Full test set, 93 pairs, 0 API errors, 289.8 seconds: 98 true positives, 4 false positives, 128 false negatives. Precision 96.08, recall 43.36, F1 59.76.

### Groq, gpt-oss-120b

The scored cache for this same pair is the same five pairs Gemini returned. Labeled outcome on the scored run: 4 true positives, 0 false positives.

A later call for this note returned broken JSON partway through the third rationale. The parser kept the three well-formed objects (`0→0`, `1→4`, `2→2`) and dropped the rest with warnings of the form `dropped matches[3]: expected an object`. That call is not part of the scored run. The scored run recorded zero parse errors. It is included because it is a real reply from the same API and it shows what the parser does when the model violates the JSON contract. If that broken reply had been the scored one, this pair would have lost `3→3` and `4→1` and dropped from perfect to recall 0.50.

The intact prefix of that later reply:

```json
{"matches":[
  {"source":"left.0","target":"right.0","confidence":0.96,"rationale":"both contain product names like 'Enduring Love Wreath' and 'Shake Things Up Cocktail Basket'"},
  {"source":"left.1","target":"right.4","confidence":0.93,"rationale":"both list descriptive categories/tags such as 'Romance', 'Birthday', 'Valentine's Day'"},
  {"source":"left.2","target":"right.2","confidence":0.99,"rationale":"identical delivery mode URI values"}
]}
```

Full test set, 93 pairs, 0 errors, 978.7 seconds including the rate-limit waits: 94 true positives, 11 false positives, 132 false negatives. Precision 89.52, recall 41.59, F1 56.80.

## 7. How the application talked to the APIs

Calls were serial, not batched. For each of the 93 test pairs the driver built one case, sent one HTTP request, waited for the body, parsed it, and appended the pairs to `reports/sotab_sm_predictions/<provider>.json` before the next pair. A rerun reads that file and only requests pairs that are missing. There is no batch endpoint, no parallel fan-out, and no multi-pair prompt.

If the API returns 429, 500, 502, 503, or 504, `read_json` raises `RateLimited` with the `retry-after` header when the header is a number of seconds. The driver sleeps that long plus one second, or `min(90, 5 × 2^attempt)` seconds if the header is missing, and tries up to 8 times. If the error text looks like a daily quota (`per day`, `TPD`, `RPD`), or if the status is 401, 402, 403, or 404, it stops that provider, writes the table with an "incomplete" row, and exits with status 3. The next run continues from the cache.

The key is read from `.env` by `cli.load_dotenv`. Existing environment variables win. The key is sent as a header and is not written into reports or prompts.

### Gemini request

```http
POST https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent
x-goog-api-key: <GEMINI_API_KEY>
```

```json
{
  "systemInstruction": {"parts": [{"text": "<system prompt>"}]},
  "contents": [{"role": "user", "parts": [{"text": "<user prompt>"}]}],
  "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}
}
```

The reply is read from `candidates[0].content.parts[].text` and concatenated.

Settings that were actually sent: model `gemini-3.5-flash-lite`, temperature 0, JSON mime type, no tools, no thinking-level override, timeout 120 seconds. Google's current documentation for this model says custom `temperature`, `topP`, and `topK` are ignored, and the default thinking level is `MINIMAL`. So the temperature 0 in the request did not, on Google's account, change sampling. The model id, the JSON mime type, the system instruction, and the user prompt are the settings that had an effect. Google does not publish a parameter count. Context window 1,048,576 tokens, maximum output 65,536 tokens.

### Groq request

Groq's chat API is the OpenAI Chat Completions shape, at a different host. `GroqProvider` subclasses the OpenAI client and changes the URL and one extra field.

```http
POST https://api.groq.com/openai/v1/chat/completions
Authorization: Bearer <GROQ_API_KEY>
```

```json
{
  "model": "openai/gpt-oss-120b",
  "temperature": 0,
  "response_format": {"type": "json_object"},
  "reasoning_effort": "low",
  "messages": [
    {"role": "system", "content": "<system prompt>"},
    {"role": "user", "content": "<user prompt>"}
  ]
}
```

The reply is read from `choices[0].message.content`.

`reasoning_effort: low` is sent only when the model id starts with `openai/gpt-oss`. Reasoning tokens count against Groq's token budget, and this task is a classification over five samples, so the low setting was chosen to stay inside the free daily cap. Model size, from OpenAI: 117B total parameters, 5.1B active per token, 36 layers, 128 experts, 4 experts active per token. Groq serves it with a 131,072-token context.

On the day the rate-limit page was checked, Groq's published free-tier limits for `openai/gpt-oss-120b` were 30 requests per minute, 1,000 requests per day, 8,000 tokens per minute, and 200,000 tokens per day. The run stayed inside the daily request and token caps and repeatedly hit the per-minute cap. The log shows waits of a few seconds (`rate limited, waiting 3s` and similar) spread across the 978.7 seconds. Those published limits change; the limits page in the Groq account is the source of truth for a new run.

### How a reply becomes pairs

`parse_match_response` in `parse.py`:

1. If the text contains a ```json fence, use the inside. Otherwise use the substring from the first `{` to the last `}`.
2. Parse it as JSON. If it is not an object with a `matches` list, raise `ParseError` and the driver records the error and moves on. It does not retry a parse failure.
3. For each item, require string `source` and `target`. Drop the item if either id is not a real column in the case. That blocks invented columns.
4. Read `confidence`. Missing or non-numeric becomes 0.5. Values outside 0–1 are clamped. `rationale` is kept for display and is not used in the score.
5. Sort by confidence descending. If the model names the same column twice, keep the higher confidence and record a warning. Duplicate pairs are dropped.

The benchmark then throws away confidence and rationale. It keeps only the set of `(left column, right column)` pairs. Those sets are what `gemini.json` and `groq.json` store.

## 8. How precision, recall, and F1 were computed

The SOTAB numbers do not use "every pair the method emitted." They use the 1,522 labeled candidates, pooled over all 93 test pairs. For each labeled candidate `(left column, right column, label)`:

- the method returned it and `label` is 1: true positive
- the method returned it and `label` is 0: false positive
- the method did not return it and `label` is 1: false negative
- the method returned a pair that is not in the label file: not counted

Then, with TP, FP, FN the pooled counts:

- precision = TP / (TP + FP)
- recall = TP / (TP + FN)
- F1 = 2 × precision × recall / (precision + recall)

There is one F1 for the whole test split, not a macro-average over pairs. The bundled CLI's micro-average is the same pooling idea, but it treats every predicted pair that is absent from the gold list as a false positive. The benchmark cannot do that, because the gold list is a sample of negatives, not the full Cartesian product. Reporting a pair the annotators never judged as a false positive would punish a method for a match that might be correct. `0→0` on the florist pair is the example: both models found the product-name match, and the metric neither rewards nor punishes it.

Worked arithmetic for the published table:

| Method | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Same column index | 49 | 56 | 177 | 49/105 = 46.67% | 49/226 = 21.68% | 29.61% |
| Lexical baseline | 49 | 56 | 177 | 46.67% | 21.68% | 29.61% |
| COMA, values only | 79 | 58 | 147 | 79/137 = 57.66% | 79/226 = 34.96% | 43.53% |
| COMA, names + values | 54 | 55 | 172 | 49.54% | 23.89% | 32.24% |
| Cupid | 67 | 41 | 159 | 62.04% | 29.65% | 40.12% |
| Jaccard-Levenshtein | 60 | 30 | 166 | 66.67% | 26.55% | 37.97% |
| Gemini 3.5 Flash-Lite | 98 | 4 | 128 | 98/102 = 96.08% | 98/226 = 43.36% | 59.76% |
| Groq gpt-oss-120b | 94 | 11 | 132 | 94/105 = 89.52% | 94/226 = 41.59% | 56.80% |

TP + FN is 226 for every row, which is the number of positive test correspondences. That check is how you know recall is "fraction of gold pairs recovered" and not a per-pair average.

Classical settings were frozen before looking at the test labels. The validation split picked the parameter and the cutoff. The test split was scored once with that choice. Gemini and Groq have no fitted threshold: a pair is predicted if the parsed JSON contains it.

## 9. Results against the published numbers

F1 on the SOTAB-SM 100-table test split, in percent. "Published" is Table 4 of the WDC benchmark page. "This run" is `reports/sotab_sm.md`.

| Method | This run | Published |
| --- | ---: | ---: |
| Same column index | 29.61 |  |
| Lexical baseline | 29.61 |  |
| COMA, the authors' Java COMA 3.0 run |  | 29.61 |
| COMA, Valentine port, values only | 43.53 |  |
| COMA, Valentine port, names + values | 32.24 |  |
| Cupid | 40.12 | marked not applicable |
| Jaccard-Levenshtein | 37.97 | 44.29 |
| GPT-3.5, rules prompt |  | 23.03 |
| GPT-3.5, Table-GPT prompt |  | 32.54 |
| GPT-4, Table-GPT prompt |  | 55.42 |
| GPT-4, rules prompt |  | 55.89 |
| RoBERTa fine-tuned on the 100-table training split |  | 56.35 |
| Groq gpt-oss-120b, this project's prompt, five samples | 56.80 |  |
| Gemini 3.5 Flash-Lite, this project's prompt, five samples | 59.76 |  |

The authors' COMA F1, 29.61, is the same number as the same-index rule, down to the hundredth. A likely reading is that their Java COMA configuration, faced with nameless columns, collapsed to matching by position. This run's value-only COMA did not: 43.53, with 79 true positives against the rule's 49. The two COMA numbers are different programs, different matchers switched on, and different tuning. They should not be quoted as a replication of the paper's COMA cell.

Jaccard-Levenshtein landed 6 points under the published 44.29. Same algorithm family, different Valentine version and a different threshold selected on this validation split. Close enough to show the setup is in the right range, not close enough to claim bit-level reproduction.

RoBERTa at 56.35 was trained on the 911 positive and 5,148 negative training correspondences. GPT-4 at 55.89 was zero-shot but with the authors' prompts and, from their description, column values serialized into the prompt rather than five samples. Gemini at 59.76 and Groq at 56.80 are zero-shot, untrained on this data, with a different prompt and a five-value sample. Gemini is above every published cell. Groq is level with fine-tuned RoBERTa and with GPT-4. That comparison is supportive, and it is not a controlled reimplementation of Table 4. Section 10 lists the differences that block a stricter claim.

## 10. What this experiment did differently

- **Models.** Gemini 3.5 Flash-Lite and Groq-hosted gpt-oss-120b, instead of GPT-3.5, GPT-4, and a fine-tuned RoBERTa.
- **Prompt.** One schema-matching instruction shared with the rest of this tool, asking for `table.column` ids, a confidence, and a rationale. The authors used the Table-GPT prompt (a markdown table and a list of header pairs) and a separate rules prompt. Both of those are written for column headers. This prompt is written for values, which is the only signal SOTAB-SM provides.
- **Evidence per column.** Five distinct values, 80 characters each. Classical matchers saw the full tables (Valentine samples at most 1,000 non-empty rows). The authors' LLM runs serialized column values; the page does not say they truncated to five.
- **No training.** RoBERTa's published number uses the training split. These two models did not.
- **COMA implementation.** Valentine's Python port with a validation grid, not COMA 3.0 Community Edition in Java with the authors' grid.
- **Cupid was run anyway.** The paper excludes it. The run shows what it does on digit column names: it behaves like the index rule on easy pairs and still reaches 40.12 overall, above the index rule, because data-type blocking and the threshold keep some of the diagonal and drop some of it.
- **Free-tier execution.** Serial calls, cache, and retry, so the result can be reproduced without a paid quota. The whole LLM portion cost no money. It cost about 5 minutes for Gemini and about 16 minutes for Groq.

The useful contribution is a measured point, not a new matcher algorithm. On a public, headerless, cross-topic benchmark, two current free-tier models, given five examples and told to abstain when unsure, beat a tuned value-based COMA by 13 to 16 F1 points and land at or above the published GPT-4 and fine-tuned RoBERTa figures, with precision above 89%. The supporting engineering makes that point rerunnable: one script, a validation-tuned classical baseline, cached answers, and a score that follows the benchmark's candidate file rather than treating every unlisted pair as wrong.

## 11. Why the pattern looks like this

Precision is high and recall is low for both models. Gemini's 4 false positives out of 102 predicted labeled pairs means that when it commits, it is almost always on a pair the annotators marked true. It still misses 128 of 226 true pairs. The prompt says to omit a column with no counterpart and not to match on type alone. Many true pairs are cross-topic: the same kind of value (a name, a date, a rating) sitting in tables about different schema.org classes. Five samples are often enough to see that two columns are both dates, and the instruction to abstain pushes the model to skip them unless the values look like the same attribute and not merely the same type. That is the precision/recall trade the prompt encodes. COMA, which has no such instruction, predicts more labeled pairs (137 versus Gemini's 102) and is wrong on 58 of them.

The florist pair is the easy end of the distribution. Shared URIs and `UFN` codes are enough for COMA, Jaccard, and both models. The recall gap lives in the pairs where the samples are related but not copies.

The lexical baseline matching the index rule is a finding about the dataset, not a bug in the baseline. Delete the headers, name the columns by position, and a name matcher becomes a position matcher. Adding COMA's name matcher on top of its value matcher made COMA worse (43.53 down to 32.24). On this benchmark, name features are noise.

## 12. Limitations and drawbacks

- **The GPT and RoBERTa comparison is indirect.** Different prompts, different amounts of cell text, and no shared decoding settings. A 3-point F1 edge over the published GPT-4 number is not a claim that Gemini 3.5 Flash-Lite beats GPT-4 at schema matching in general.
- **The classical numbers are not a replication of Table 4.** COMA's published 29.61 was not reproduced; a different implementation scored 43.53. Jaccard moved from 44.29 to 37.97. The classical column is "Valentine, tuned on this validation split."
- **The label file is a sample.** Six negatives per positive, four of them near misses. Precision is "how often a predicted labeled pair is a positive," not "how often an arbitrary predicted pair is right." Unlabeled predictions, including some that look correct, do not affect the score.
- **One split, one run.** No second seed, no bootstrap, no significance test. Groq at temperature 0 still produced a different, partly unparsable reply on a later call for the same prompt. The scored Groq file is one sample.
- **Five samples throw away information the classical methods used.** A column whose first five values are empty or repetitive can look nothing like the rest of the column. The models can also be right for a shallow reason (a shared URI prefix) that would not survive a less obvious pair.
- **JSON is a fragile contract.** The parser recovers from fences and from extra prose around one object. It cannot repair a broken string in the middle of the document. The later Groq call lost two true pairs that way. The scored run happened not to hit this. A production run needs a retry on `ParseError`, which this driver does not do.
- **Gemini's temperature was ignored.** The request sends `temperature: 0`. Google's documentation for Gemini 3.5 Flash-Lite says that parameter is ignored and that thinking defaults to minimal. The run did not set a thinking level. Repeatability is weaker than the request body suggests.
- **Free-tier rate limits make the Groq run slow and brittle.** About 90,000 input tokens against an 8,000-token-per-minute cap means the wall clock is dominated by waiting. A daily cap of 200,000 tokens leaves little room for a second full run on the same day.
- **Serial calls.** 93 requests per model. No batch API was used. A failure stops the provider but keeps the cache, so the failure mode is "resume later," not "start over."
- **Cupid and the lexical baseline are the wrong tools for headerless tables.** Their numbers are in the table so the comparison the experiment asked for is complete. Quoting them as evidence about Cupid or about name matching in general would be a misuse.
- **No dollar cost was measured beyond "the free tier accepted the traffic."** Gemini's first key in this project was a prepaid key with no credits and failed with HTTP 402. The successful key was a free-tier key. A paid deployment would need a separate cost measurement; this run does not provide a price per match.

## 13. Is the tradeoff worth it?

For this benchmark, yes, under the constraints that were actually in force: no training labels at inference, no column headers, and a free API budget.

What you spend:

- About 93 short requests per model, on the order of 90,000 input tokens.
- Gemini finished in 290 seconds with no throttling visible in the log. Groq took 979 seconds because of the per-minute token cap.
- Zero money on the keys that worked. The operational cost is quota management, a cache, and the occasional malformed JSON.
- You give up recall. The best model still misses 128 of 226 true matches. A user who needs every correspondence found would not ship this prompt as-is.

What you get, relative to the classical methods in the same run:

- 16 F1 points over the best classical method (59.76 against COMA's 43.53), and 13 points for Groq (56.80).
- An order-of-magnitude drop in false positives among labeled predictions: 4 and 11, against COMA's 58 and Jaccard's 30.
- No training pipeline. RoBERTa's similar F1 needed the training split, a fine-tune of 50 epochs, and a GPU. The published GPT-4 number is in the same band and was a paid frontier model in 2023. This run lands there with free-tier models from 2025–2026 and a prompt that already existed for a different dataset.

What was learned, in a form you can say out loud:

1. On headerless web tables, column names are not a feature. A careful name matcher and a "match column i to column i" rule got the same 29.61 F1. Turning names back on inside COMA lowered F1.
2. Value-based classical matching is real but limited. Tuned COMA on cell TF-IDF reached 43.53. The remaining errors are mostly missed matches, not wild guesses.
3. A general instruction plus five sample values is enough for a current small or open model to pass both that classical bar and the published 2023 language-model numbers on this one test split, with precision above 89%.
4. The prompt's abstention rule is doing the work on precision, and it is also the reason recall stays near 43%. If the goal moves from "be right when you speak" to "find every true pair," the prompt has to change, and precision will fall. That experiment was not run.
5. The engineering around the model matters as much as the model. Parsing, one-to-one conflict resolution, caching, and rate-limit handling are what made a free-tier sweep finish and stay auditable. A single broken JSON object is enough to drop true pairs on the floor, so a scored run should be read together with its error count. This one had zero.

## 14. Sources

- Der and Bizer, WDC Schema Matching Benchmark, 29 November 2023. https://webdatacommons.org/structureddata/smb/
- Benchmark files and the two GPT prompts. https://github.com/wbsg-uni-mannheim/wdc-smb
- Korini, Peeters, and Bizer, SOTAB, SemTab@ISWC 2022. https://webdatacommons.org/structureddata/sotab/
- Rahm and Bernstein, "A survey of approaches to automatic schema matching," *VLDB Journal* 10 (2001).
- Do and Rahm, COMA, VLDB 2002. Do and Rahm, "Matching large schemas," *Information Systems* 32 (2007). Engmann and Maßmann, "Instance Matching with COMA++," BTW 2007.
- Madhavan, Bernstein, and Rahm, Cupid, VLDB 2001.
- Koutras et al., Valentine, ICDE 2021. Code: https://github.com/delftdata/valentine
- Liu et al., RoBERTa, arXiv:1907.11692, 2019.
- Li et al., Table-GPT, arXiv:2310.09263, 2023.
- OpenAI, "Introducing gpt-oss," 5 August 2025. https://openai.com/index/introducing-gpt-oss/
- Groq, GPT-OSS 120B model page. https://console.groq.com/docs/model/openai/gpt-oss-120b
- Groq rate limits. https://console.groq.com/docs/rate-limits
- Google, Gemini 3.5 Flash-Lite. https://aistudio.google.com/docs/models/gemini-3.5-flash-lite and https://deepmind.google/models/model-cards/gemini-3-5-flash-lite/
- Google, sampling-parameter changes for Gemini 3.5 Flash-Lite and later. https://aistudio.google.com/docs/whats-new-gemini-3.6
