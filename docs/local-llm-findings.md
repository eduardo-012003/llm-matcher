# Local LLM findings: gpt-oss-20b on a laptop

Slide-ready summary of the local-model experiments on SOTAB-SM V100 (test split: 93 table pairs,
1,522 labeled column pairs, 226 true matches). Each section below is one slide: a title, the
points to show, and speaker notes. All numbers come from `reports/repeats/summary.md` and
`reports/sample_sweep/summary.md`.

---

## Slide 1: Running the matcher fully on a laptop

**Message:** An open-weight 20B model, hosted on the laptop itself, matches columns as well as the
cloud models, with no API key, no quota, and no data leaving the machine.

- Model: OpenAI **gpt-oss-20b** (open weights, 21B parameters, about 3.6B active per token, MXFP4 quantized to 13 GB)
- Host: **Ollama 0.40.19** serving a local HTTP API at `127.0.0.1:11434`
- Hardware: laptop with **AMD Ryzen AI Max PRO 390**, **Radeon 8050S** integrated GPU, **48 GB** unified memory
- The model ran **100% on the GPU** at about **39 output tokens per second**

**Speaker notes:** The schema-matching tool already talked to Gemini and Groq over HTTP. I added an
`ollama` provider that sends the identical prompt to the local server, so only the model changes.
The laptop's GPU shares system memory, which is what lets a 13 GB model fit without a discrete GPU.

---

## Slide 2: How it was executed

**Pipeline, unchanged from the cloud experiments:**

1. Load each of the 93 test table pairs (column headers removed; columns identified by position)
2. Build the prompt: shared instructions plus each column's type and its first *N* distinct sample values (80 characters max each)
3. Send one request per table pair to the local model and save the raw reply
4. Parse the JSON, keep a one-to-one mapping, and score it against the labeled candidates (TP, FP, FN, precision, recall, F1)

**Model settings:** temperature 0, JSON output, reasoning effort *low* (same as the cloud gpt-oss-120b on Groq), 16,384-token context window.

**Reliability built in:**

- Every call is saved the moment it returns, so an interrupted run resumes without repeating work
- Timing per call: latency, retries, and token counts reported by the server
- If the server stops answering, the run pauses and restarts it instead of scoring the pair as a miss

**Speaker notes:** The context window was raised from Ollama's small default on purpose: with the
largest prompts plus the model's reasoning, a short window would silently cut off part of the
tables. The most context any call used was 9,093 tokens, well inside 16,384.

---

## Slide 3: Ten repeated runs

**Message:** The local 20B model scored slightly higher than both cloud models on F1, mainly through higher recall.

| Model | Where it runs | Runs | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| gpt-oss-20b | Laptop (Ollama) | 10 | 87.85 ± 1.01 | **44.51 ± 1.39** | **59.08 ± 1.42** |
| gpt-oss-120b | Groq cloud | 1 | 88.99 | 42.92 | 57.91 |
| Gemini 3.5 Flash-Lite | Google cloud | 4 | **95.37 ± 1.88** | 40.71 ± 0.36 | 57.05 ± 0.49 |
| COMA (best classical) | Laptop (CPU) | 1 | 57.66 | 34.96 | 43.53 |

Mean ± standard deviation across runs. Local F1 ranged from **56.38 to 61.63** over the 10 runs.

**Speaker notes:** All three LLMs are far above the classical matchers (COMA 43.53, Cupid 40.12).
The three LLMs sit within about two points of each other, and the local model's lead is about one
standard deviation, so treat it as "on par", not "better". Gemini is the most precise; the gpt-oss
models find more true matches. The cloud models have fewer runs because of free-tier quotas.

---

## Slide 4: Run-to-run variation, and a surprise

**Message:** On an otherwise idle machine, the local model was perfectly repeatable.

| Runs | Time (local) | Replies identical to run 5 | F1 |
| --- | --- | ---: | --- |
| 1–3 | 11:27 PM – 12:15 AM | 29–35 of 93 | 56.38, 61.63, 57.31 |
| 4 | 12:15 – 12:29 AM | 80 of 93 | 60.06 |
| 5–10 | 12:29 – 1:46 AM | **93 of 93** | **59.24** every time |
| Sample sweep, 5 samples | 1:49 – 2:02 AM | **93 of 93** | **59.24** |

- Runs 5 to 10 produced byte-for-byte identical replies for all 93 pairs
- Runs 1 to 4 differed while the laptop was still in active use (another local model, qwen3.5:4b, had just been installed in Ollama)
- Likely cause: other work on the shared GPU changes how computations are scheduled, which changes floating-point rounding and occasionally the model's answer

**Speaker notes:** This is a practical difference from the cloud. Cloud models varied from run to
run (earlier Gemini and Groq reruns moved by one to five F1 points) because their servers batch
many users' requests together. A dedicated local model with temperature 0 gives the same answer
every time, which makes results auditable and experiments cheap to reproduce. The 1.42 standard
deviation above comes entirely from the first four runs. The cause of that early variation is my
best explanation, not something I isolated.

---

## Slide 5: Does showing more sample data help?

**Message:** Showing 8 to 14 sample values per column instead of 5 raised F1 by about 2 to 2.5 points; going to 19 gave the gain back.

| Sample values per column | Precision | Recall | F1 | True matches found (of 226) |
| ---: | ---: | ---: | ---: | ---: |
| 5 (default) | 87.83 | 44.69 | 59.24 | 101 |
| 8 | **89.08** | 46.90 | 61.45 | 106 |
| 11 | 87.10 | **47.79** | **61.71** | **108** |
| 14 | 88.33 | 46.90 | 61.27 | 106 |
| 19 | 85.00 | 45.13 | 58.96 | 102 |

One fresh run of all 93 pairs per setting; nothing else changed.

**Speaker notes:** More examples help the model recognize what a column holds: 5 to 7 more true
matches at 8–14 samples. At 19, precision drops to its lowest (85.0) and recall falls back,
which suggests the longer prompt starts to distract the model. Because the 5-sample setting
reproduced exactly (59.24) on the idle machine, these differences come from the prompt change,
not from random variation. They are still one model on one benchmark, and a 2-point change is
5 to 7 matches out of 226.

---

## Slide 6: The cost of more sample data

**Message:** Accuracy peaks around 11 samples, but every extra sample makes each call slower.

| Sample values per column | Prompt tokens per call | Mean latency (s) | Slowest call (s) | Minutes per 93-pair run |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 1,286 | 8.2 | 28.7 | 12.7 |
| 8 | 1,696 | 9.9 | 30.5 | 15.3 |
| 11 | 1,982 | 10.7 | 47.4 | 16.6 |
| 14 | 2,323 | 11.4 | 65.1 | 17.7 |
| 19 | 2,854 | 12.5 | 89.7 | 19.4 |

- Prompt size grows steadily: 19 samples is **2.2×** the tokens of 5
- Generation speed stayed at about 38–39 tokens per second at every setting, so the slowdown comes from reading the longer prompt
- **Sweet spot: 8 to 11 samples.** Most of the accuracy gain for about 20–30% more time per call

**Speaker notes:** On a paid cloud API, prompt tokens are what you pay for, so this table is also a
cost curve. Locally it is a time curve: the whole 19-sample run still finished in under 20 minutes.

---

## Slide 7: Local vs cloud, in practice

| | Local gpt-oss-20b | Groq gpt-oss-120b (free tier) | Gemini Flash-Lite (free tier) |
| --- | --- | --- | --- |
| F1 | 59.08 (10 runs) | 57.91 | 57.05 (4 runs) |
| Mean latency per call | 8.95 s | 1.05 s | 0.64 s |
| Time per 93-pair run | ~14 min | ~14 min including rate-limit waits | ~5 min including rate-limit waits |
| Limits | None | 200K tokens per day: about 2/3 of a run per day | 500 requests per day: about 5 runs per day |
| 10 runs | **Done in 2 hours 19 minutes** | About 2 weeks at the daily limit (1 done) | About 2 days at the daily limit (4 done) |
| Repeatable answers | Yes, on an idle machine | No | No |
| Data leaves the machine | **No** | Yes | Yes |
| Cost | Electricity | Free tier | Free tier |

**Speaker notes:** Each local call is about 10 times slower than the cloud, but there are no rate
limits, so a full run takes about the same wall time as Groq's rate-limited free tier. For a data
migration at work, the last two rows matter most: the table contents never leave the laptop, and
the same input always produces the same mapping.

---

## Slide 8: Takeaways

1. **A 20B open model on a laptop is competitive.** F1 59.08 vs 57.91 (Groq 120B) and 57.05 (Gemini), and about 15 points above the best classical matcher
2. **Local inference is repeatable.** On an idle machine, six consecutive runs returned identical answers, which cloud APIs did not
3. **More sample data helps, up to a point.** 8–14 values per column raised F1 to about 61.5; 19 values did not help
4. **Prompt size is the cost lever.** 19 samples means 2.2× the prompt tokens and about 50% more latency for no gain
5. **Privacy and quotas favor local** for real migrations; the cloud still wins on per-call speed

**Next steps:** repeat the sample sweep a few times on the idle machine (and on the cloud models)
to confirm the 8–11 sweet spot; try reasoning effort *medium* locally, which costs only time; and
average the local model's confidence with the cloud models in the naive ensemble.

---

## Notes and caveats

- Precision, recall, and F1 are pooled over all 93 pairs and computed only on the 1,522 labeled candidates, the same scoring as every other method in this project.
- About two replies per run were a bare `{}` for table pairs with nothing in common. They count as "no matches", which is the correct answer for those pairs, and do not change the scores.
- The cloud comparison uses the runs completed so far (Gemini 4, Groq 1). Their rows will update as the free-tier runs finish.
- Hardware details: Windows 11, Ollama 0.40.19 (llama.cpp runner), model tag `gpt-oss:20b`.
