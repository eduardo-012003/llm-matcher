# Energy, time, and whether the tradeoff is worth it

This note covers the SOTAB-SM run saved in `reports/sotab_sm.json` (27 November 2026): the same-index rule, the lexical baseline, four Valentine matchers, Gemini 3.5 Flash-Lite, and Groq-hosted `openai/gpt-oss-120b`. Scores and the procedure are in `docs/sotab-sm-experiment.md`. The test split is 93 table pairs.

The run recorded wall-clock time. It did not record joules, watt-hours, CPU package power, or anything the APIs might know about accelerator energy. Sections 2 and 3 keep those two facts apart: measured times first, then energy estimates built from those times and from published figures. An estimate is labeled as one wherever it appears.

## 1. Where the energy goes

Classical methods run on the machine that launches `benchmarks/sotab_sm.py`. Their energy is local CPU time: read a gzipped table, score column pairs, assign a one-to-one matching. There is no GPU and no network in that path.

The two language models do the matching in someone else's data center. The local machine builds a prompt, waits on HTTP, and parses JSON. For Groq, most of the 978.7 seconds is sleep between rate-limit windows, which draws idle-laptop power, not model power. The energy that actually runs the model is Gemini's serving fleet and Groq's LPU fleet. Neither provider returned that number with the response.

A fine-tune is a third category, and this run did not do one. The published RoBERTa result on this benchmark was trained for 50 epochs on the training split. That training energy is outside this experiment. It is the cost these two models avoided by staying zero-shot.

## 2. How long the 93 test pairs took

`seconds` in `reports/sotab_sm.json` is the clock around the whole method, from `time.perf_counter()` in `benchmarks/sotab_sm.py`. For the same-index rule, the lexical baseline, Gemini, and Groq, that clock is the 93 test pairs and nothing else. Gemini's 289.8 seconds and Groq's 978.7 seconds include retries and, for Groq, the published per-minute token cap. Both finished all 93 pairs with zero API errors.

For COMA, Cupid, and Jaccard-Levenshtein the same field also includes the validation search. The script runs every parameter setting on all 73 validation pairs, picks the setting with the best validation F1, then runs that one setting on the 93 test pairs. Threshold sweeps after a matcher has already produced scores are cheap. The expensive step is `classical_scores`, once per parameter setting on validation and once more on test.

The file does not split those phases. The test-only column below scales the recorded clock by the share of matcher calls that were test pairs, assuming a validation pair and a test pair cost the same. They do not: tables differ in width and row count, so this column is a proportional estimate and can easily be off by a factor of two. The recorded clock is the measurement.

Call counts:

- COMA, either configuration: 5 parameter settings × 73 validation pairs + 93 test pairs = 458 calls. Test share 93/458 = 20.3%.
- Cupid: 4 × 73 + 93 = 385 calls. Test share 93/385 = 24.2%.
- Jaccard-Levenshtein: 5 × 73 + 93 = 458 calls. Test share 20.3%.

| Method | Recorded clock | What that clock includes | Time for the 93 test pairs |
| --- | ---: | --- | ---: |
| Same column index | 0.0 s | 93 test pairs | 0.0 s (under 0.05 s, rounded) |
| Lexical baseline | 1.0 s | 93 test pairs | 1.0 s, about 11 ms per pair |
| COMA, values only | 52.1 s | validation grid and test | about 10.6 s |
| COMA, names + values | 52.7 s | validation grid and test | about 10.7 s |
| Cupid | 5.1 s | validation grid and test | about 1.2 s |
| Jaccard-Levenshtein | 80.8 s | validation grid and test | about 16.4 s |
| Gemini 3.5 Flash-Lite | 289.8 s | 93 API calls | 289.8 s, about 3.1 s per pair |
| Groq gpt-oss-120b | 978.7 s | 93 API calls, including rate-limit waits | 978.7 s, about 10.5 s per pair |

Read as a race, the classical test pass is seconds. Gemini is about five minutes. Groq is about sixteen minutes, and the extra eleven minutes are mostly waiting on an 8,000-token-per-minute free-tier cap, not extra model work. The prompts themselves are short: across all 93 pairs the system text plus the user text is about 352,000 characters, roughly 90,000 tokens.

Accuracy on those same 93 pairs, for the tradeoff in section 4:

| Method | Precision | Recall | F1 | True positives | False positives |
| --- | ---: | ---: | ---: | ---: | ---: |
| Same column index | 46.67 | 21.68 | 29.61 | 49 | 56 |
| Lexical baseline | 46.67 | 21.68 | 29.61 | 49 | 56 |
| COMA, values only | 57.66 | 34.96 | 43.53 | 79 | 58 |
| COMA, names + values | 49.54 | 23.89 | 32.24 | 54 | 55 |
| Cupid | 62.04 | 29.65 | 40.12 | 67 | 41 |
| Jaccard-Levenshtein | 66.67 | 26.55 | 37.97 | 60 | 30 |
| Gemini 3.5 Flash-Lite | 96.08 | 43.36 | 59.76 | 98 | 4 |
| Groq gpt-oss-120b | 89.52 | 41.59 | 56.80 | 94 | 11 |

## 3. Energy of each method

### Local methods

Local energy is average wall power times time. This machine's wall power was not measured, and the result file does not name the CPU. The table uses three assumed draws for a plugged-in laptop running one Python process: 15 W, 30 W, and 45 W. Watt-hours = watts × seconds / 3600. The time used is the estimated 93-pair time from section 2, so the validation grid is left out. At 30 W the whole classical test pass, all six methods added together, is about 0.3 Wh. That is a few minutes of the same laptop.

| Method | 93-pair time | 15 W | 30 W | 45 W |
| --- | ---: | ---: | ---: | ---: |
| Same column index | 0.0 s | ~0 | ~0 | ~0 |
| Lexical baseline | 1.0 s | 0.004 Wh | 0.008 Wh | 0.013 Wh |
| COMA, values only | 10.6 s | 0.044 Wh | 0.088 Wh | 0.133 Wh |
| COMA, names + values | 10.7 s | 0.045 Wh | 0.089 Wh | 0.134 Wh |
| Cupid | 1.2 s | 0.005 Wh | 0.010 Wh | 0.015 Wh |
| Jaccard-Levenshtein | 16.4 s | 0.068 Wh | 0.137 Wh | 0.205 Wh |

Jaccard-Levenshtein is the hungry classical method because every value is compared with Jaccard and Levenshtein. Cupid is cheap here because the columns are nameless digits and the tables are flat, so the algorithm has little linguistic or structural work. COMA sits in between: a TF-IDF pass over the cells, then a match combination. Adding COMA's name matcher barely changes the energy and lowers F1 from 43.53 to 32.24, because the headers were removed and the name signal is the column index.

The recorded clocks, which include tuning, are the right figure for "what this script spent." At the same 30 W assumption that is 0.43 Wh for value-only COMA (52.1 s), 0.44 Wh for COMA with names (52.7 s), 0.04 Wh for Cupid (5.1 s), and 0.67 Wh for Jaccard-Levenshtein (80.8 s). Still under 2 Wh for every classical method put together.

While the laptop waits on Gemini or Groq it also draws power. At an assumed 10 W idle, the client side is about 0.8 Wh during Gemini's 289.8 seconds and about 2.7 Wh during Groq's 978.7 seconds. That client energy is real and small. It is not the model.

### Gemini 3.5 Flash-Lite

Google's serving telemetry for May 2025 puts the median Gemini Apps text prompt at 0.24 Wh under their comprehensive boundary (active accelerators, host CPU and memory, idle machines, and data-center overhead). The narrower figure, active accelerators in the most efficient tenth of data centers, is 0.10 Wh. The paper is Elsworth et al., "Measuring the environmental impact of delivering AI at Google Scale," arXiv:2508.15734, and the matching Google Cloud post of 21 August 2025.

Applied to 93 prompts, those medians are 22 Wh and 9 Wh. Both numbers describe a typical Gemini Apps text prompt in May 2025, across the models Apps was serving that month. They do not describe `gemini-3.5-flash-lite`, they do not describe a 1,000-token schema-matching prompt with a short JSON answer, and Google's documentation for this model says the default thinking level is minimal. A small model with minimal thinking on a short classification prompt should sit below the Apps median. Treat 9–22 Wh as a published scale for 93 Gemini-family prompts, and treat this run's true serving energy as unknown and likely lower.

Nine to twenty-two watt-hours is the electricity a 30 W laptop uses in 18–44 minutes. It is about 100 to 250 times the 0.09 Wh estimate for value-only COMA on the same 93 pairs, at the 30 W assumption. It is also a one-time inference cost. There is no 50-epoch fine-tune underneath it.

### Groq, gpt-oss-120b

Groq has not published joules per token for `openai/gpt-oss-120b`. Two public measurements of the same weights on GPUs show why a single borrowed number would mislead.

- ML.ENERGY leaderboard, version 3.0, updated 23 September 2026: gpt-oss-120b (117B total, 5B active, mxfp4) on one NVIDIA B200 uses 0.0397 J per token and 71.15 J per response at that leaderboard's energy-optimal point. 71.15 J is 0.020 Wh. Ninety-three responses at that length would be 1.8 Wh. The leaderboard response is not this project's prompt, and one B200 is not a Groq LPU.
- Sasha Luccioni, "The GPT-OSS models are here… and they're energy-efficient!," Hugging Face blog, 7 August 2025, measured with CodeCarbon on a node of eight NVIDIA A100s, 100 prompts, no indication of large-batch serving. gpt-oss-120b used 1.84 Wh per query at 25 output tokens, 3.83 Wh at 50, and 8.31 Wh at 100. Ninety-three queries at the 25-token point would be about 170 Wh, and at the 100-token point about 770 Wh. That measurement includes the node those queries sat on. An unbatched multi-GPU node spends energy staying resident between tokens. It is a ceiling for a careless deployment, not a description of Groq.

Groq's own architecture note (Raghavan, Arsovski, and Maheshwari, 2024) says an LPU is up to 10× more energy-efficient than a GPU because weights stay in on-chip SRAM instead of moving to off-chip memory at every layer. The claim is about the chip, it was not measured on this model, and it is a vendor claim. Combined with the two GPU figures, the honest statement is: serving these 93 calls on Groq was not metered; a single modern GPU at a published efficient point is on the order of 2 Wh for 93 responses; an eight-A100 node measured prompt-by-prompt is hundreds of watt-hours; Groq's design goal is the low end of that span.

gpt-oss-120b is a mixture of experts, 5.1 billion parameters active per token out of 117 billion. That is why a 120B model can be cheaper per token than a dense model a fraction of its size. Luccioni's table shows the 120B model using less energy per query than Llama-3.1 70B on the same eight-A100 node. The active-parameter count is the reason. It does not make the Groq bill in this run a known quantity.

`reasoning_effort` was set to `low` because reasoning tokens count against Groq's token budget. A higher effort would have lengthened the generation and raised serving energy. The scored run did not try that setting.

### Side by side

| Method | Energy for the 93 test pairs | Basis |
| --- | --- | --- |
| Same column index | ~0 | local arithmetic, under 0.05 s |
| Lexical baseline | about 0.01 Wh | 1.0 s at an assumed 30 W |
| COMA, values only | about 0.09 Wh | estimated 10.6 s at 30 W |
| COMA, names + values | about 0.09 Wh | estimated 10.7 s at 30 W |
| Cupid | about 0.01 Wh | estimated 1.2 s at 30 W |
| Jaccard-Levenshtein | about 0.14 Wh | estimated 16.4 s at 30 W |
| Gemini 3.5 Flash-Lite | on the order of 10–20 Wh, likely less | Google's May 2025 Apps median, 0.10–0.24 Wh per prompt, times 93; this model was not the measured one |
| Groq gpt-oss-120b | not measured; about 2 Wh on one published GPU point, hundreds of Wh on an unbatched 8×A100 node | ML.ENERGY and Luccioni, neither of them Groq |

Order of magnitude is the part that survives the assumptions. Classical matching of these 93 pairs is a fraction of a watt-hour on a laptop. Language-model matching is single-digit to low tens of watt-hours per model if the serving stack is efficient, and it can be a few hundred watt-hours if a large GPU node is held open for unbatched requests. Both are small next to training. Groq's sixteen minutes of wall clock feel expensive because a person is waiting. The chip time inside those minutes is much shorter than the clock.

## 4. Is the tradeoff worth it?

For this benchmark, under the constraints that were actually in force, yes. The constraints were: no column headers, no training labels at inference, and a free API budget. Energy is not the part that makes the choice difficult. The absolute electricity is small on every row of the table above. What you trade is recall, latency, and a dependence on a remote quota.

What the classical methods buy is simplicity. Value-only COMA, the best of them, finishes the 93 pairs in about ten seconds, uses on the order of a tenth of a watt-hour, and needs no key. It is the right tool when the job is a repeatable local baseline. It is also the ceiling of the local methods in this run: F1 43.53, with 58 false positives among the labeled predictions. Turning names on spends the same energy and does worse, because the names are column numbers. The same-index rule and the lexical baseline are essentially free and tie each other at F1 29.61. Spending COMA's extra tenth of a watt-hour over that rule is worth it. Spending Cupid's energy is not, on this dataset: the algorithm is built for named schema elements, and the benchmark removed them.

What the models buy is precision and a higher F1, with no training pipeline. Gemini gains 16 F1 points over value-only COMA (59.76 against 43.53) and cuts labeled false positives from 58 to 4. Groq gains 13 points (56.80) and cuts false positives to 11. Both land at or above the published GPT-4 band (55.42–55.89) and the published fine-tuned RoBERTa figure (56.35). The published RoBERTa number required the training split and a GPU fine-tune. This run did not. The energy premium over COMA, using the Google median as a stand-in, is a few tens of watt-hours for the whole test split: real, and small beside that avoided training run.

What the models do not buy is coverage. Gemini still misses 128 of 226 true pairs. Groq misses 132. Recall stays near 43% because the prompt says to omit a column with no counterpart and not to match on type alone. Many true pairs in this benchmark are cross-topic: the same kind of value in tables about different schema.org classes. Five samples plus an abstention rule produce a matcher that is right when it speaks and silent on the ambiguous half. A user who needs every correspondence found would not ship this prompt. Changing the prompt to chase those misses would spend similar energy per call and would give up the precision that justifies the call. That prompt was not run.

Latency is the practical cost. Ten seconds for COMA against five minutes for Gemini and sixteen for Groq, on 93 pairs, serially, on a free tier. The Groq clock is quota, not model size. A paid tier with a higher token cap would shrink the wait without changing the pairs. It would not shrink the recall gap.

So the split is:

- Worth it when a false match is expensive, a missed match can be reviewed later, there are no headers and no training labels, and a few minutes per hundred pairs is acceptable. That is this benchmark. The energy spent to get there is modest, and the false-positive drop (58 down to 4 for Gemini) is the result that pays for it.
- A poor trade when the matcher has to run offline, in under a second, or has to return every plausible pair. COMA already does the first two. Neither COMA nor these models does the third. Energy does not decide that case. The output contract does.
- A poor trade if the only goal is to beat the same-index rule by a little. COMA already does that locally, for a tenth of a watt-hour.

The dollar cost of the successful keys was zero. A prepaid Gemini key had failed earlier with HTTP 402. Zero dollars is a property of the free tier on the day of the run, not a property of the models. Energy and price will move when the same prompts run on a paid deployment. This file cannot price that deployment. It can say that the electricity implied by the best public per-prompt figures is still in the range of running a laptop for part of an hour.

## 5. Three limitations

1. **Energy and repeatability were not measured on this run.** Wall-clock time is in the results file. Watt-hours are not, and neither is a second seed. The local figures assume 15–45 W because the CPU was never logged. The Gemini figures borrow a median from a different product surface. The Groq figures borrow GPU measurements of the same weights on different hardware. Groq at temperature 0 still returned a different, partly unparsable reply on a later call for one prompt. The scored file is one sample, and its energy is an order-of-magnitude argument.

2. **The comparison with published numbers is indirect, and the label file is a sample.** Gemini and Groq used this project's prompt and five sample values. The published GPT-3.5, GPT-4, and RoBERTa cells used other prompts, other amounts of cell text, and, for RoBERTa, the training split. Valentine's COMA scored 43.53; the authors' Java COMA 3.0 cell is 29.61. Jaccard-Levenshtein landed at 37.97 against a published 44.29. Precision is computed on 1,522 labeled candidates, six negatives per positive, not on every pair a method might emit. A prediction the annotators never judged, including some that look correct, does not move the score.

3. **The models see less than the classical matchers, and the output channel is brittle.** Five values, cut at 80 characters, throw away rows that COMA and Jaccard-Levenshtein read (Valentine samples up to 1,000 non-empty rows). A column whose first distinct values are empty or repetitive can look unlike the rest of the column. The parser keeps well-formed match objects and drops the rest of a broken JSON document. A later Groq reply lost two true pairs that way. The scored run happened to record zero parse errors. The driver does not retry a parse failure. Cupid and the lexical baseline are also a weak spot in the table itself: with the headers deleted they mostly rediscover the column index, so their scores say little about those algorithms on schemas that still have names.

## 6. Three areas of improvement

1. **Measure the energy on the next run, and split the clock.** Log package power or wall power with something like CodeCarbon for the local methods, and log input and output token counts on every API call so a published joules-per-token figure can be scaled to these prompts instead of to a median Apps prompt. Time the validation grid and the 93 test pairs separately. The proportional column in section 2 would then be a measurement. One repeat of the Groq file, after a parse-error retry, would also show how much of the scored F1 is a single sample.

2. **Probe the recall gap on purpose.** Run a second prompt that asks the model to propose softer matches, and score it with the same candidate file, so the precision drop is measured. Feed more than five values on the pairs where the first five are duplicates. Retry `ParseError` instead of accepting a truncated match list. Those three changes test the failure modes section 5 names, and they stay inside the same 93 pairs.

3. **Make the classical column a tighter reference, and add a statistical check.** Run the authors' Java COMA 3.0 configuration beside the Valentine port, so the 29.61 versus 43.53 gap is explained by settings rather than left as two programs. Report a bootstrap or a paired comparison over the 93 pairs before calling a 13-point F1 gap a stable result. A paid-tier or batched repeat of the same cached prompts would separate model latency from free-tier waiting, which is the distinction section 4 needs before anyone quotes sixteen minutes as a property of gpt-oss-120b.

## 7. Sources

- This run: `reports/sotab_sm.json`, `reports/sotab_sm.md`, and `docs/sotab-sm-experiment.md`. Test-pair clocks for the classical methods are scaled from that file by the call counts in `benchmarks/sotab_sm.py`.
- Elsworth et al., "Measuring the environmental impact of delivering AI at Google Scale," arXiv:2508.15734, August 2025. Median Gemini Apps text prompt, May 2025: 0.24 Wh comprehensive, 0.10 Wh under the narrower accelerator boundary. Summary: [Google Cloud blog](https://cloud.google.com/blog/products/infrastructure/measuring-the-environmental-impact-of-ai-inference), 21 August 2025.
- ML.ENERGY leaderboard, version 3.0, updated 23 September 2026. gpt-oss-120b on one B200: 0.0397 J/token, 71.15 J/response. https://ml.energy/leaderboard/
- Sasha Luccioni, "The GPT-OSS models are here… and they're energy-efficient!," Hugging Face, 7 August 2025. gpt-oss-120b on eight A100s: 1.84 / 3.83 / 8.31 Wh per query at 25 / 50 / 100 output tokens. https://huggingface.co/blog/sasha/gpt-oss-energy
- Raghavan, Arsovski, and Maheshwari, Groq thoughts on power, 2024. Vendor claim of up to 10× energy efficiency versus GPUs. https://groq.humain.ai/wp-content/uploads/2024/07/GroqThoughts_PowerPaper_2024.pdf
- Luccioni, Viguier, and Ligozat, "Estimating the Carbon Footprint of BLOOM, a 176B Parameter Language Model," arXiv:2211.02001. Background for why an always-on API node costs more per query than active compute alone: 914 kWh over 230,768 requests, about 4 Wh per request, on 16 A100s.
- Luccioni, Jernite, and Strubell, "Power Hungry Processing: Watts Driving the Cost of AI Deployment?," FAccT 2024, arXiv:2311.16863. Task and model size move inference energy by more than an order of magnitude; text generation sits well above classification.
- Der and Bizer, WDC Schema Matching Benchmark, Table 4. https://webdatacommons.org/structureddata/smb/
- OpenAI, "Introducing gpt-oss," 5 August 2025. 117B total parameters, 5.1B active. https://openai.com/index/introducing-gpt-oss/
