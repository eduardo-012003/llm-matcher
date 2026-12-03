# SOTAB-SM repeated runs

Each run is 93 fresh calls per model on the same test pairs, scored on the same 1,522 labeled candidates. The naive average keeps a pair only when Gemini and Groq both returned it and their mean confidence is above 0.50.

- Gemini 3.5 Flash-Lite: 4 of 10 runs complete
- Groq gpt-oss-120b: 1 of 10 runs complete
- Local gpt-oss-20b (Ollama): 10 of 10 runs complete
- Naive average of Gemini and Groq (> 0.50): 1 of 10 runs complete

## Accuracy, mean and standard deviation across runs

| Method | Runs | TP | FP | FN | Precision | Recall | F1 | F1 range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 3.5 Flash-Lite | 4 | 92.0 ± 0.8 | 4.5 ± 1.9 | 134.0 ± 0.8 | 95.37 ± 1.88 | 40.71 ± 0.36 | 57.05 ± 0.49 | 56.62 to 57.76 |
| Groq gpt-oss-120b | 1 | 97.0 ± 0.0 | 12.0 ± 0.0 | 129.0 ± 0.0 | 88.99 ± 0.00 | 42.92 ± 0.00 | 57.91 ± 0.00 | 57.91 to 57.91 |
| Local gpt-oss-20b (Ollama) | 10 | 100.6 ± 3.1 | 13.9 ± 1.0 | 125.4 ± 3.1 | 87.85 ± 1.01 | 44.51 ± 1.39 | 59.08 ± 1.42 | 56.38 to 61.63 |
| Naive average of Gemini and Groq (> 0.50) | 1 | 71.0 ± 0.0 | 1.0 ± 0.0 | 155.0 ± 0.0 | 98.61 ± 0.00 | 31.42 ± 0.00 | 47.65 ± 0.00 | 47.65 to 47.65 |

## Speed and reliability, averaged across runs

Latency is the time of the successful HTTP request for one table pair. Wait is time spent sleeping after a rate-limit reply. Wall time per run is the sum over the 93 pairs.

| Model | Mean latency (s) | Median (s) | p95 (s) | Max (s) | Rate-limit retries per run | Wait per run (s) | Wall time per run (s) | Errors per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 3.5 Flash-Lite | 0.64 | 0.57 | 1.07 | 2.67 | 24.0 | 215 | 278 ± 22 | 0.0 |
| Groq gpt-oss-120b | 1.05 | 0.96 | 1.85 | 2.76 | 90.0 | 738 | 844 ± 0 | 1.0 |
| Local gpt-oss-20b (Ollama) | 8.95 | 8.05 | 20.00 | 128.86 | 0.0 | 0 | 832 ± 89 | 2.2 |

Token throughput reported by the local server, averaged per run:

| Model | Prompt tokens per run | Output tokens per run | Output tokens per call | Generation speed (tokens/s) | Largest prompt (tokens) | Most context used (tokens) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Local gpt-oss-20b (Ollama) | 119,469 | 30,892 | 332 | 38.9 | 2,783 | 6,308 |

## Every run

| Run | Method | TP | FP | FN | Precision | Recall | F1 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Gemini 3.5 Flash-Lite | 92 | 7 | 134 | 92.93 | 40.71 | 56.62 |
| 1 | Groq gpt-oss-120b | 97 | 12 | 129 | 88.99 | 42.92 | 57.91 |
| 1 | Local gpt-oss-20b (Ollama) | 95 | 16 | 131 | 85.59 | 42.04 | 56.38 |
| 1 | Naive average of Gemini and Groq (> 0.50) | 71 | 1 | 155 | 98.61 | 31.42 | 47.65 |
| 2 | Gemini 3.5 Flash-Lite | 91 | 3 | 135 | 96.81 | 40.27 | 56.87 |
| 2 | Local gpt-oss-20b (Ollama) | 106 | 12 | 120 | 89.83 | 46.90 | 61.63 |
| 3 | Gemini 3.5 Flash-Lite | 93 | 3 | 133 | 96.88 | 41.15 | 57.76 |
| 3 | Local gpt-oss-20b (Ollama) | 96 | 13 | 130 | 88.07 | 42.48 | 57.31 |
| 4 | Gemini 3.5 Flash-Lite | 92 | 5 | 134 | 94.85 | 40.71 | 56.97 |
| 4 | Local gpt-oss-20b (Ollama) | 103 | 14 | 123 | 88.03 | 45.58 | 60.06 |
| 5 | Local gpt-oss-20b (Ollama) | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 6 | Local gpt-oss-20b (Ollama) | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 7 | Local gpt-oss-20b (Ollama) | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 8 | Local gpt-oss-20b (Ollama) | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 9 | Local gpt-oss-20b (Ollama) | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |
| 10 | Local gpt-oss-20b (Ollama) | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |

## Every run, timing

| Run | Model | Calls | Errors | Parse errors | Retries | Mean latency (s) | API time (s) | Wait (s) | Wall time (s) | Daily-quota sleep (min) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Gemini 3.5 Flash-Lite | 93 | 0 | 0 | 20 | 0.64 | 62 | 205 | 267 | 0 |
| 1 | Groq gpt-oss-120b | 93 | 1 | 0 | 90 | 1.05 | 106 | 738 | 844 | 167 |
| 1 | Local gpt-oss-20b (Ollama) | 93 | 4 | 4 | 0 | 10.71 | 996 | 0 | 996 | 0 |
| 2 | Gemini 3.5 Flash-Lite | 93 | 0 | 0 | 24 | 0.65 | 64 | 189 | 253 | 0 |
| 2 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 9.73 | 905 | 0 | 905 | 0 |
| 3 | Gemini 3.5 Flash-Lite | 93 | 0 | 0 | 25 | 0.62 | 61 | 230 | 291 | 0 |
| 3 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 10.22 | 950 | 0 | 950 | 0 |
| 4 | Gemini 3.5 Flash-Lite | 93 | 0 | 0 | 27 | 0.65 | 63 | 237 | 300 | 0 |
| 4 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 9.26 | 861 | 0 | 861 | 0 |
| 5 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 8.25 | 767 | 0 | 767 | 0 |
| 6 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 8.26 | 768 | 0 | 768 | 0 |
| 7 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 8.26 | 769 | 0 | 769 | 0 |
| 8 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 8.25 | 767 | 0 | 767 | 0 |
| 9 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 8.26 | 768 | 0 | 768 | 0 |
| 10 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 8.31 | 773 | 0 | 773 | 0 |

Wall time leaves out the daily-quota sleeps, which are listed separately because they measure the free tier's token budget rather than the API.

A call that ended in an error contributes no pairs for that table pair, so its gold matches count as false negatives in that run.
