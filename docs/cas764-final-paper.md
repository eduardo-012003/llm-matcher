# A Headerless Schema Matcher That Uses Only a Few Sample Values

Eduardo Salvacion
CAS 764, McMaster University
Fall 2026

## Abstract

I am exploring to build a solution for a first pass schema matcher for data migration. Hand-written scripts can put some columns in the wrong place - since the tables I work with are private, I did not want to upload a full extract to a paid model. The tool in this project sends a language model the column type and five sample values, and asks for a one-to-one mapping and column headers are not required.

I tested it on the header less test split of the WDC SOTAB-SM benchmark (20 tables, 93 table pairs, 1,522 labeled column pairs). COMA, using cell values only, is the classical comparison: F1 43.53. The published GPT-3.5 result on the same benchmark is 32.54, and the published GPT-4 result is 55.89 [1]. For this experiment, Gemini 3.5 Flash-Lite scored F1 55.11, Groq’s gpt-oss-120b scored 57.91, and a local gpt-oss-20b model averaged 59.08 over ten runs. Despite the smaller LLMs to have higher F1 scores, I identified the weaknesses and hallucinations of the skipped matches that inflated these metrics.

## 1. Introduction

During a data migration, my team and I identified duplicate data and mismatched columns. I wanted a check I could run before trusting the script: give it two tables, get back a proposed mapping, and review that list.

Two constraints came from the job: tables do not always have trustworthy headers and the schemas are private. A matcher that wants every row sent to a paid API is not something I can run on a work machine. The version I built keeps the prompt small: five distinct values per column, cut at 80 characters, plus a data type.

This is a matching problem - headers are stripped and only giving 5 samples. COMA and Cupid (benchmarks from the paper) were built to compare column names. A lot of the true matches also cross topics: a book table and a recipe table can both have a title-like column and a date-like column, and string overlap fires on the true pair and on the near misses.

What this project adds, past "use an LLM for schema matching," is the data limit. My experiments assess if free-tier models can get there from five sample values and no training. I am also exploring if increasing the number of samples improves the model's performance and when does it start diminishing.

## 2. Related Work

Schema matching has been an ongoing data problem that can involve using table column names and or table data. The tables and the published model numbers come from Der and Bizer's WDC Schema Matching Benchmark [1]. The cells come from SOTAB, schema.org markup, with the headers replaced by column positions. The 100-table release is split into train (60 tables), validation (20), and test (20). In this paper, I use the test split (20 tables) that has 93 table pairs, 226 true matches, and 1,296 labeled non-matches, 1,522 labeled pairs in total.

I am extending on this paper's idea by using free-tier and smaller LLMs - without fine-tuning, as they did for their GPT and RoBERTa models. COMA combines several small matchers and I applied the matching function in my experiments using the Valentine Python suite as my benchmark [2].

## 3. The tool

The program is a small Python package and a case is two schemas. Each column has a name (or a position, once the header is gone), a type, and sample values. The same instruction goes to every model: a match is the same real-world attribute, pairs are one-to-one, do not invent columns, and return one JSON object. The parser drops items that are not objects, drops ids that are not in the schema, and if a column returned is not labeled, skip.

Three clients send that prompt.

- Gemini 3.5 Flash-Lite, through Google’s generateContent API, with JSON output.
- gpt-oss-120b on Groq, through the chat-completions API, with JSON output.
- gpt-oss-20b on this laptop through Ollama.

Calls are one table pair at a time. There is no training step and no second prompt that repairs a bad answer. The model also returns pairs the label file never judges and are skipped if that pair is unlabeled.

## 4. Where I would use it

Before a migration script is trusted, run the source and target through the matcher and read the JSON. Sample 5 rows - I would use the local model if those samples should not leave the machine.

On my laptop, one pass of gpt-oss-20b over the 93 test pairs took about 13 minutes. Gemini and Groq are the versions allowed to make an API call (free-tier endpoints). I would use the tool as an additional control on a load - but it can miss true matches.

## 5. Experiments

### 5.1 Setup

The scored data is the test split only. COMA sees up to 1,000 non-empty rows per table. The models see five distinct values per column. The test file contains the 20 tables and 93 pairs.

### 5.2 How a pair is counted

A prediction counts only if it is one of the 1,522 labeled candidates.

- True positive: the candidate is a real match and the system returned it.
- False positive: the candidate is a labeled non-match and the system returned it.
- False negative: the candidate is a real match and the system did not return it.

Precision is TP / (TP + FP). Recall is TP / (TP + FN).

Counts are pooled over the 93 pairs - there are 226 true matches and 1296 true non-matches.

A pair the model returns that is not in the label file is uncounted. On the saved local runs, about half of the returned pairs are uncounted. Gemini leaves about a quarter uncounted. Thus, if all uncounted pairs are assumed to be non-matches, this would heavily impact these metrics and increase the number of false positives.

### 5.3 Results

Table 1. Scores on the labeled pairs (P = precision, R = recall).

| Method | TP | FP | FN | P | R | F1 |
|---|--:|--:|--:|--:|--:|--:|
| COMA (instances only) | 79 | 58 | 147 | 57.66 | 34.96 | 43.53 |
| GPT-3.5 (published) | | | | | | 32.54 |
| GPT-4 (published) | | | | | | 55.89 |
| Gemini 3.5 Flash-Lite | 89 | 8 | 137 | 91.75 | 39.38 | 55.11 |
| Groq gpt-oss-120b | 97 | 12 | 129 | 88.99 | 42.92 | 57.91 |
| Local gpt-oss-20b (mean of 10) | 100.6 | 13.9 | 125.4 | 87.85 | 44.51 | 59.08 |

Table 2. How much of each method's output was scored. Returned is every pair the method output; counted is TP + FP; uncounted is returned minus counted.

| Method | Returned | Counted | Uncounted | Uncounted share |
|---|--:|--:|--:|--:|
| COMA (instances only) | 412 | 137 | 275 | 66.7% |
| Gemini 3.5 Flash-Lite | 130 | 97 | 33 | 25.4% |
| Groq gpt-oss-120b | 174 | 109 | 65 | 37.4% |
| Local gpt-oss-20b (mean of 10) | 223.0 | 114.5 | 108.5 | 48.7% |

This is the main weakness of the evaluation. The benchmark only labels 1,522 of the 17,143 possible column pairs, so a large part of every method’s output is never judged. If I assume the worst case, that every uncounted pair is a non-match, each one becomes a false positive. Recall does not change, because the true matches are all labeled. Precision becomes TP / (returned pairs), and F1 falls with it:

Table 3. Worst case: every uncounted pair counted as a false positive.

| Method | FP | P | R | F1 | Change in F1 |
|---|--:|--:|--:|--:|--:|
| COMA (instances only) | 333 | 19.17 | 34.96 | 24.76 | −18.77 |
| Gemini 3.5 Flash-Lite | 41 | 68.46 | 39.38 | 50.00 | −5.11 |
| Groq gpt-oss-120b | 77 | 55.75 | 42.92 | 48.50 | −9.41 |
| Local gpt-oss-20b (mean of 10) | 122.4 | 45.11 | 44.51 | 44.81 | −14.27 |

### 5.4 Finding the sample count

I reran the local model on the full test split with 5, 8, 11, 14, and 19 distinct values per column to identify whether or not increasing the samples will improve the metrics and identify if too many examples can hurt the results.

Table 4. Local gpt-oss-20b scores by number of sample values per column.

| Samples | TP | FP | FN | P | R | F1 |
|--:|--:|--:|--:|--:|--:|--:|
| 5 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 8 | 106 | 13 | 120 | 89.08 | 46.90 | 61.45 |
| 11 | 108 | 16 | 118 | 87.10 | 47.79 | 61.71 |
| 14 | 106 | 14 | 120 | 88.33 | 46.90 | 61.27 |
| 19 | 102 | 18 | 124 | 85.00 | 45.13 | 58.96 |

Table 5. Output volume and worst-case F1 for the same runs.

| Samples | Returned | Uncounted | Worst-case F1 |
|--:|--:|--:|--:|
| 5 | 224 | 109 | 44.89 |
| 8 | 240 | 121 | 45.49 |
| 11 | 253 | 129 | 45.09 |
| 14 | 247 | 127 | 44.82 |
| 19 | 235 | 115 | 44.25 |

The counted F1 rises from 59.24 at five samples to a peak of 61.71 at eleven, then falls back to 58.96 at nineteen - past eleven, the extra values stopped helping the model and started distracting it.

The worst-case column (treating uncounted values as FP) changes how big the gain looks - more samples made the model return more pairs, and most of the extra pairs were unlabeled. With every uncounted pair treated as wrong, F1 only moves between 44.25 and 45.49 across the whole sweep.

## 6. Conclusions

A matcher for this use case does not need the whole table - on the headerless SOTAB-SM test split, 5 - 8 sample values were enough for Gemini, Groq’s gpt-oss-120b, and a local gpt-oss-20b. The local 20B model is the one I would use when the samples themselves are sensitive. I also gained a deeper understanding of the metrics and how skipping unlabeled data can inflate the metrics - although it is difficult to label all test cases.

Generative AI was used to aid in developing the python tool.

GitHub Repository: [https://github.com/eduardo-012003/llm-matcher](https://github.com/eduardo-012003/llm-matcher)

### Future work

1. Label a sample of the pairs the models returned that are not in the 1,522 - as the local model's output can be read as hidden mistakes or as hidden matches.
2. Run the package on a real migration extract with a ground truth dataset to identify true performance in its intended use case - tables I can score carefully.
3. Develop some algorithm to reconcile results between conflicting matches of the smaller models. Test if a combination of smaller models can outperform 1 larger model.

## References

[1] R. C. Der and C. Bizer, "WDC Schema Matching Benchmark (SMB)," Web Data Commons, Nov. 29, 2023. [Online]. Available: [https://webdatacommons.org/structureddata/smb/](https://webdatacommons.org/structureddata/smb/)

[2] C. Koutras et al., "Valentine: Evaluating Matching Techniques for Dataset Discovery," 2021 IEEE 37th International Conference on Data Engineering (ICDE), Chania, Greece, 2021, pp. 468-479, doi: 10.1109/ICDE51399.2021.00047. [Online]. Available: [https://pypi.org/project/valentine/](https://pypi.org/project/valentine/)