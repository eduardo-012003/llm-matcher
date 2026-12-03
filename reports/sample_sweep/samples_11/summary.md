# SOTAB-SM repeated runs

Each run is 93 fresh calls per model on the same test pairs, scored on the same 1,522 labeled candidates. The naive average keeps a pair only when Gemini and Groq both returned it and their mean confidence is above 0.50.

- Gemini 3.5 Flash-Lite: 0 of 1 runs complete
- Groq gpt-oss-120b: 0 of 1 runs complete
- Local gpt-oss-20b (Ollama): 1 of 1 runs complete
- Naive average of Gemini and Groq (> 0.50): 0 of 1 runs complete

## Accuracy, mean and standard deviation across runs

| Method | Runs | TP | FP | FN | Precision | Recall | F1 | F1 range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local gpt-oss-20b (Ollama) | 1 | 108.0 ± 0.0 | 16.0 ± 0.0 | 118.0 ± 0.0 | 87.10 ± 0.00 | 47.79 ± 0.00 | 61.71 ± 0.00 | 61.71 to 61.71 |

## Speed and reliability, averaged across runs

Latency is the time of the successful HTTP request for one table pair. Wait is time spent sleeping after a rate-limit reply. Wall time per run is the sum over the 93 pairs.

| Model | Mean latency (s) | Median (s) | p95 (s) | Max (s) | Rate-limit retries per run | Wait per run (s) | Wall time per run (s) | Errors per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local gpt-oss-20b (Ollama) | 10.69 | 10.31 | 21.58 | 47.35 | 0.0 | 0 | 995 ± 0 | 2.0 |

Token throughput reported by the local server, averaged per run:

| Model | Prompt tokens per run | Output tokens per run | Output tokens per call | Generation speed (tokens/s) | Largest prompt (tokens) | Most context used (tokens) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Local gpt-oss-20b (Ollama) | 184,372 | 31,399 | 338 | 38.7 | 4,838 | 6,462 |

## Every run

| Run | Method | TP | FP | FN | Precision | Recall | F1 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Local gpt-oss-20b (Ollama) | 108 | 16 | 118 | 87.10 | 47.79 | 61.71 |

## Every run, timing

| Run | Model | Calls | Errors | Parse errors | Retries | Mean latency (s) | API time (s) | Wait (s) | Wall time (s) | Daily-quota sleep (min) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 10.69 | 995 | 0 | 995 | 0 |

Wall time leaves out the daily-quota sleeps, which are listed separately because they measure the free tier's token budget rather than the API.

A call that ended in an error contributes no pairs for that table pair, so its gold matches count as false negatives in that run.
