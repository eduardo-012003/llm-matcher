| Method | Precision | Recall | F1 (ours) | F1 (published) |
| --- | ---: | ---: | ---: | ---: |
| Same column index (reference rule) | 46.67 | 21.68 | 29.61 |  |
| COMA (Valentine port, instances) | 57.66 | 34.96 | 43.53 | 29.61 |
| COMA (Valentine port, schema + instances) | 49.54 | 23.89 | 32.24 |  |
| Cupid (Valentine) | 62.04 | 29.65 | 40.12 | n/a (label-based) |
| Jaccard-Levenshtein (Valentine) | 66.67 | 26.55 | 37.97 | 44.29 |
| schema-match baseline (lexical) | 46.67 | 21.68 | 29.61 |  |
| Gemini (gemini-3.5-flash-lite) | 91.75 | 39.38 | 55.11 |  |
| Groq (openai/gpt-oss-120b) | 88.99 | 42.92 | 57.91 |  |
| Naive average confidence (Gemini and gpt-oss, above 0.50) | 97.37 | 32.74 | 49.01 |  |
| RoBERTa (fine-tuned, 100 tables) | | | | 56.35 |
| GPT-3.5, Table-GPT prompt | | | | 32.54 |
| GPT-3.5, rules prompt | | | | 23.03 |
| GPT-4, Table-GPT prompt | | | | 55.42 |
| GPT-4, rules prompt | | | | 55.89 |
