# Uncounted model output, every logged experiment

Built from saved logs only; no model was called. Scoring counts a returned column pair only if it is one of that table pair's labeled candidates (1,522 across the 93 test pairs). Everything else is listed here.

Column meanings:

- **Raw items**: entries in the model's JSON replies before any cleanup (n/a where the raw reply was not saved)
- **Dropped by parser**: entries removed for an unknown column id or for reusing a column already matched
- **Kept**: column pairs left after parsing; **Counted** are labeled candidates (TP + FP)
- **Unlabeled (uncounted)**: kept pairs that are not labeled candidates, so scoring ignores them
- **Failed replies**: replies that could not be parsed; nothing from them is scored
- **Not answered**: calls refused by the server (rate limit) and never answered; such runs are not scored

## Single runs (first run and main results table)

| Run | Model | Calls | Raw items | Dropped by parser | Kept | Counted | Unlabeled (uncounted) | Uncounted share | Failed replies | Not answered | TP | FP | FN | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| First run | Gemini 3.5 Flash-Lite | 93 | n/a | 0 | 140 | 102 | 38 | 27.1% | 0 | 0 | 98 | 4 | 128 | 96.08 | 43.36 | 59.76 |
| First run | Groq gpt-oss-120b | 93 | n/a | 0 | 189 | 105 | 84 | 44.4% | 0 | 0 | 94 | 11 | 132 | 89.52 | 41.59 | 56.80 |
| Main results table | Gemini 3.5 Flash-Lite | 93 | n/a | 0 | 130 | 97 | 33 | 25.4% | 0 | 0 | 89 | 8 | 137 | 91.75 | 39.38 | 55.11 |
| Main results table | Groq gpt-oss-120b | 93 | n/a | 0 | 174 | 109 | 65 | 37.4% | 0 | 0 | 97 | 12 | 129 | 88.99 | 42.92 | 57.91 |

Totals over complete runs:

- Gemini 3.5 Flash-Lite: 2 runs, 270 pairs kept, 71 uncounted (26.3%), 0 dropped by parser, 0 failed replies
- Groq gpt-oss-120b: 2 runs, 363 pairs kept, 149 uncounted (41.0%), 0 dropped by parser, 0 failed replies

## Repeated runs (cloud)

| Run | Model | Calls | Raw items | Dropped by parser | Kept | Counted | Unlabeled (uncounted) | Uncounted share | Failed replies | Not answered | TP | FP | FN | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Gemini 3.5 Flash-Lite | 93 | 129 | 0 | 129 | 99 | 30 | 23.3% | 0 | 0 | 92 | 7 | 134 | 92.93 | 40.71 | 56.62 |
| 1 | Groq gpt-oss-120b | 93 | 190 | 2 | 188 | 109 | 79 | 42.0% | 1 | 0 | 97 | 12 | 129 | 88.99 | 42.92 | 57.91 |
| 1 | Naive average (Gemini + Groq) | 93 | n/a | 0 | 89 | 72 | 17 | 19.1% | 0 | 0 | 71 | 1 | 155 | 98.61 | 31.42 | 47.65 |
| 2 | Gemini 3.5 Flash-Lite | 93 | 134 | 0 | 134 | 94 | 40 | 29.9% | 0 | 0 | 91 | 3 | 135 | 96.81 | 40.27 | 56.88 |
| 2 (partial) | Groq gpt-oss-120b | 4 | 18 | 0 | 18 | 13 | 5 | 27.8% | 0 | 0 | not scored | | | | | |
| 3 | Gemini 3.5 Flash-Lite | 93 | 132 | 0 | 132 | 96 | 36 | 27.3% | 0 | 0 | 93 | 3 | 133 | 96.88 | 41.15 | 57.76 |
| 4 | Gemini 3.5 Flash-Lite | 93 | 127 | 0 | 127 | 97 | 30 | 23.6% | 0 | 0 | 92 | 5 | 134 | 94.85 | 40.71 | 56.97 |
| 5 (partial) | Gemini 3.5 Flash-Lite | 90 | 117 | 0 | 117 | 87 | 30 | 25.6% | 0 | 3 | not scored | | | | | |
| 6 (partial) | Gemini 3.5 Flash-Lite | 7 | 4 | 0 | 4 | 4 | 0 | 0.0% | 0 | 28 | not scored | | | | | |

Totals over complete runs:

- Gemini 3.5 Flash-Lite: 4 runs, 522 pairs kept, 136 uncounted (26.1%), 0 dropped by parser, 0 failed replies
- Groq gpt-oss-120b: 1 runs, 188 pairs kept, 79 uncounted (42.0%), 2 dropped by parser, 1 failed replies
- Naive average (Gemini + Groq): 1 runs, 89 pairs kept, 17 uncounted (19.1%), 0 dropped by parser, 0 failed replies

## Repeated runs (local gpt-oss-20b, 5 samples)

| Run | Model | Calls | Raw items | Dropped by parser | Kept | Counted | Unlabeled (uncounted) | Uncounted share | Failed replies | Not answered | TP | FP | FN | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Local gpt-oss-20b | 93 | 228 | 9 | 219 | 111 | 108 | 49.3% | 4 | 0 | 95 | 16 | 131 | 85.59 | 42.04 | 56.38 |
| 2 | Local gpt-oss-20b | 93 | 244 | 13 | 231 | 118 | 113 | 48.9% | 2 | 0 | 106 | 12 | 120 | 89.83 | 46.90 | 61.63 |
| 3 | Local gpt-oss-20b | 93 | 216 | 5 | 211 | 109 | 102 | 48.3% | 2 | 0 | 96 | 13 | 130 | 88.07 | 42.48 | 57.31 |
| 4 | Local gpt-oss-20b | 93 | 233 | 8 | 225 | 117 | 108 | 48.0% | 2 | 0 | 103 | 14 | 123 | 88.03 | 45.58 | 60.06 |
| 5 | Local gpt-oss-20b | 93 | 232 | 8 | 224 | 115 | 109 | 48.7% | 2 | 0 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 6 | Local gpt-oss-20b | 93 | 232 | 8 | 224 | 115 | 109 | 48.7% | 2 | 0 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 7 | Local gpt-oss-20b | 93 | 232 | 8 | 224 | 115 | 109 | 48.7% | 2 | 0 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 8 | Local gpt-oss-20b | 93 | 232 | 8 | 224 | 115 | 109 | 48.7% | 2 | 0 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 9 | Local gpt-oss-20b | 93 | 232 | 8 | 224 | 115 | 109 | 48.7% | 2 | 0 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 10 | Local gpt-oss-20b | 93 | 232 | 8 | 224 | 115 | 109 | 48.7% | 2 | 0 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |

Totals over complete runs:

- Local gpt-oss-20b: 10 runs, 2,230 pairs kept, 1,085 uncounted (48.7%), 83 dropped by parser, 22 failed replies

## Sample-size sweep (local gpt-oss-20b)

| Run | Model | Calls | Raw items | Dropped by parser | Kept | Counted | Unlabeled (uncounted) | Uncounted share | Failed replies | Not answered | TP | FP | FN | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 samples | Local gpt-oss-20b | 93 | 232 | 8 | 224 | 115 | 109 | 48.7% | 2 | 0 | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 8 samples | Local gpt-oss-20b | 93 | 244 | 4 | 240 | 119 | 121 | 50.4% | 0 | 0 | 106 | 13 | 120 | 89.08 | 46.90 | 61.45 |
| 11 samples | Local gpt-oss-20b | 93 | 287 | 34 | 253 | 124 | 129 | 51.0% | 2 | 0 | 108 | 16 | 118 | 87.10 | 47.79 | 61.71 |
| 14 samples | Local gpt-oss-20b | 93 | 248 | 1 | 247 | 120 | 127 | 51.4% | 1 | 0 | 106 | 14 | 120 | 88.33 | 46.90 | 61.27 |
| 19 samples | Local gpt-oss-20b | 93 | 245 | 10 | 235 | 120 | 115 | 48.9% | 1 | 0 | 102 | 18 | 124 | 85.00 | 45.13 | 58.96 |

Totals over complete runs:

- Local gpt-oss-20b: 5 runs, 1,199 pairs kept, 601 uncounted (50.1%), 57 dropped by parser, 6 failed replies

Every uncounted pair, by run and table pair: `docs/uncounted-predictions-detail.md`.
