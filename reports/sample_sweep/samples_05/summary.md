# SOTAB-SM repeated runs

Each run is 93 fresh calls per model on the same test pairs, scored on the same 1,522 labeled candidates. The naive average keeps a pair only when Gemini and Groq both returned it and their mean confidence is above 0.50.

- Gemini 3.5 Flash-Lite: 0 of 1 runs complete
- Groq gpt-oss-120b: 0 of 1 runs complete
- Local gpt-oss-20b (Ollama): 1 of 1 runs complete
- Naive average of Gemini and Groq (> 0.50): 0 of 1 runs complete

## Accuracy, mean and standard deviation across runs

| Method | Runs | TP | FP | FN | Precision | Recall | F1 | F1 range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local gpt-oss-20b (Ollama) | 1 | 101.0 ± 0.0 | 14.0 ± 0.0 | 125.0 ± 0.0 | 87.83 ± 0.00 | 44.69 ± 0.00 | 59.24 ± 0.00 | 59.24 to 59.24 |

## Speed and reliability, averaged across runs

Latency is the time of the successful HTTP request for one table pair. Wait is time spent sleeping after a rate-limit reply. Wall time per run is the sum over the 93 pairs.

| Model | Mean latency (s) | Median (s) | p95 (s) | Max (s) | Rate-limit retries per run | Wait per run (s) | Wall time per run (s) | Errors per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local gpt-oss-20b (Ollama) | 8.22 | 7.94 | 18.13 | 28.72 | 0.0 | 0 | 765 ± 0 | 2.0 |

Token throughput reported by the local server, averaged per run:

| Model | Prompt tokens per run | Output tokens per run | Output tokens per call | Generation speed (tokens/s) | Largest prompt (tokens) | Most context used (tokens) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Local gpt-oss-20b (Ollama) | 119,603 | 29,255 | 315 | 39.1 | 2,783 | 3,764 |

## Every run

| Run | Method | TP | FP | FN | Precision | Recall | F1 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Local gpt-oss-20b (Ollama) | 101 | 14 | 125 | 87.83 | 44.69 | 59.24 |

## Every run, timing

| Run | Model | Calls | Errors | Parse errors | Retries | Mean latency (s) | API time (s) | Wait (s) | Wall time (s) | Daily-quota sleep (min) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Local gpt-oss-20b (Ollama) | 93 | 2 | 2 | 0 | 8.22 | 765 | 0 | 765 | 0 |

Wall time leaves out the daily-quota sleeps, which are listed separately because they measure the free tier's token budget rather than the API.

A call that ended in an error contributes no pairs for that table pair, so its gold matches count as false negatives in that run.
