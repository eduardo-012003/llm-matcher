# SOTAB-SM sample-size sweep: local gpt-oss-20b

Each setting is one fresh run of all 93 test pairs, scored on the same 1,522 labeled candidates. Only the number of distinct sample values shown per column changes; the instructions, the 80-character cut per value, reasoning effort (low), and the 16,384-token context window stay the same.

For scale, the 10-run baseline at 5 samples has F1 59.08 ± 1.42 (standard deviation across 10 runs). A single-run difference smaller than about twice that spread is within run-to-run noise.

## Accuracy

| Samples per column | Runs | TP | FP | FN | Precision | Recall | F1 | Failed calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 1 | 101.0 | 14.0 | 125.0 | 87.83 | 44.69 | 59.24 | 2.0 |
| 8 | 1 | 106.0 | 13.0 | 120.0 | 89.08 | 46.90 | 61.45 | 0.0 |
| 11 | 1 | 108.0 | 16.0 | 118.0 | 87.10 | 47.79 | 61.71 | 2.0 |
| 14 | 1 | 106.0 | 14.0 | 120.0 | 88.33 | 46.90 | 61.27 | 1.0 |
| 19 | 1 | 102.0 | 18.0 | 124.0 | 85.00 | 45.13 | 58.96 | 1.0 |
| 5 (10-run baseline) | 10 | 100.6 | 13.9 | 125.4 | 87.85 | 44.51 | 59.08 ± 1.42 | 2.2 |

## Speed and prompt size

| Samples per column | Mean latency (s) | Median (s) | Max (s) | Wall time per run (min) | Prompt tokens per call | Output tokens per call | Generation speed (tokens/s) | Most context used |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 8.22 | 7.94 | 28.7 | 12.7 | 1,286 | 315 | 39.1 | 3,764 |
| 8 | 9.87 | 9.80 | 30.5 | 15.3 | 1,696 | 321 | 38.8 | 4,882 |
| 11 | 10.69 | 10.31 | 47.4 | 16.6 | 1,982 | 338 | 38.7 | 6,462 |
| 14 | 11.40 | 10.72 | 65.1 | 17.7 | 2,323 | 352 | 38.5 | 6,726 |
| 19 | 12.54 | 11.35 | 89.7 | 19.4 | 2,854 | 367 | 38.1 | 9,093 |
| 5 (10-run baseline) | 8.95 | 8.05 | 128.9 | 13.9 | 1,285 | 332 | 38.9 | 6,308 |

Failed calls are replies that could not be parsed (for example a bare `{}` for a pair with no matches); they contribute no predicted pairs. Most context used is the largest prompt plus reply in tokens; it must stay under 16,384 or Ollama would silently drop part of the prompt.
