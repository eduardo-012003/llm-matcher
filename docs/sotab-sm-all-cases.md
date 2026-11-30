# Every SOTAB-SM test pair, input and output

This is the pair-by-pair record of the scored run summarized in `reports/sotab_sm.md`.
The pooled counts at the bottom of each method were checked against `reports/sotab_sm.json`
and match it exactly. Nothing here is a second, fresh call to Gemini or Groq.

## What a test case is

The test split has 20 tables and 93 table pairs. A case is one pair of tables.
The driver never sends two pairs in one request, and it never sends a batch.
Each language-model case is one HTTP call. Each classical case is one function call
on that same pair. Pairs are ordered by the sorted table-file names, which is the
order in the sections below and the order the APIs were called.

A column is identified by its position. `left.4` means column index 4 of the first
table. The benchmark deleted the original schema.org property names, so the models
and the name-based matchers never see a header such as `sku` or `title`.

## How the pairs were chosen

This was not a full Cartesian product, and it was not an all-pairs check.

For two tables with *n* and *m* columns there are *n* × *m* possible column pairs.
The WDC authors did not label all of them. Their construction, described in
section 2.1 of the benchmark page, is:

1. Start from the schema.org property labels already annotated on the SOTAB tables.
2. Treat two columns as a positive match when those labels were judged to be the
   same attribute, including equivalent properties from different schema.org classes
   (a book date and a movie date, for example). Each column is used in at most one
   positive match.
3. Down-sample the positives so common headers do not dominate the score.
4. For every remaining positive, draw six negatives from the same table pair:
   four near misses, chosen with a similarity metric picked from three metrics so
   the selection itself is not biased toward one matcher, and two uniform random
   negatives.
5. Split tables into train, validation, and test so that no table appears in more
   than one split. This run scores only the test split.

The test file therefore contains 226 positives and 1,296 negatives, 1,522 labeled
candidates in total. The number of possible pairs across the 93 test cases is larger.
It is computed below from the column counts. A prediction that is not one of the
1,522 labeled candidates is reported in this document as **not counted**. It is not
a true positive, a false positive, or a false negative. The authors left it unlabeled,
so scoring it as wrong would punish a method for a pair nobody judged.

Status meanings used in every table below:

| Status | Meaning |
| --- | --- |
| TP | The method returned this pair, and the label file says it is a match. |
| FP | The method returned this pair, and the label file says it is not a match. |
| FN | The label file says it is a match, and the method did not return it. |
| not counted | The method returned this pair, and the label file does not mention it. |

Precision = TP / (TP + FP), recall = TP / (TP + FN), F1 = 2 × precision × recall /
(precision + recall), with the counts pooled over all 1,522 candidates. A false
negative is a missed gold pair. It is not something the model returned.

## What Gemini and Groq were sent

Both models received the same system prompt and the same user prompt for a case.
The system prompt was sent once per call, as a system instruction. It is printed
once here. The user prompt for each of the 93 calls is printed in that case's section.
It is rebuilt by the same function that built it during the run (`user_prompt`), so
the text is the text that was sent. The calls were serial: the next pair was requested
only after the previous response had been parsed and appended to the cache.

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

The request bodies differed only in the transport and the decoding settings.

Gemini: `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent`
with the system prompt as `systemInstruction`, the user prompt as the user turn,
`temperature` 0, and `responseMimeType` `application/json`. Google documents that
this model ignores `temperature`. The default thinking level, which this run did not
override, is minimal.

Groq: `POST https://api.groq.com/openai/v1/chat/completions` with model
`openai/gpt-oss-120b`, `temperature` 0, `response_format` `json_object`,
`reasoning_effort` `low`, and the same two messages.

The cache stores the parsed column pairs, not the HTTP body. Confidences and
rationales were used only to break one-to-one ties inside the parser, then discarded.
This document therefore shows the scored output, which is the list of pairs, and does
not invent a response body. The scored run recorded zero parse errors for both models.

## What the classical methods were given

The classical methods were also run one pair at a time, in this same order. They
received no prompt. The input was the two tables as column vectors:

- Column names were the index strings `"0"`, `"1"`, and so on.
- Every cell in the gzip file was loaded.
- Valentine then kept the first 1,000 rows that contain at least one non-empty cell
  and dropped the rest. The cap is a prefix, not a random sample. Each case below
  records the file length and how many rows survived that cap.
- Nested JSON cells were flattened to their JSON text before matching.

Parameters are the ones selected on the validation split and then frozen for the
test split. They were not refit here.

| Method | Frozen settings | One-to-one cutoff |
| --- | --- | --- |
| Same column index | predict `i → i` for every labeled candidate whose two indexes are equal | none |
| Lexical baseline | token Jaccard on the column id, threshold 0.40, greedy one-to-one | 0.40 |
| COMA, values only | `use_instances=True`, `use_schema=False`, `delta=0.5` | 0.00 |
| COMA, names and values | `use_instances=True`, `use_schema=True`, `delta=0.05` | 0.00 |
| Cupid | `th_accept=0.5`, `w_struct=0.2` | 0.70 |
| Jaccard-Levenshtein | `threshold_dist=0.6` | 0.00 |

The same-index row only needs to emit pairs that appear in the label file. An
unlabeled `i → i` would be not counted, so it cannot change TP, FP, or FN. The
lexical baseline and the Valentine matchers can and do emit unlabeled pairs. Those
are listed under not counted.

Inlining every cell of every table would repeat the same 20 files across the 93
pairs and would bury the outputs. The cells are the JSON lines in the two files
named in each case, under `benchmarks/data/sotab_sm_v100/test/tables/`. The language
model did not receive those cells. It received the five samples inside its user prompt.

## Index of the 93 calls

| # | Case | Cols | Possible pairs | Labeled | Gold | Gemini TP/FP/FN | Groq TP/FP/FN |
| ---: | --- | ---: | ---: | ---: | ---: | --- | --- |
| 1 | Book_helpp.me.uk × Book_jasabandarq.co | 10×10 | 100 | 56 | 9 | 7/0/2 | 7/2/2 |
| 2 | Book_helpp.me.uk × CreativeWork_cdyer.co.uk | 10×8 | 80 | 20 | 3 | 1/0/2 | 1/0/2 |
| 3 | Book_helpp.me.uk × Event_datingagencyconference.com | 10×16 | 160 | 14 | 2 | 1/0/1 | 1/0/1 |
| 4 | Book_helpp.me.uk × Event_idate2029.com | 10×16 | 160 | 20 | 3 | 0/0/3 | 2/0/1 |
| 5 | Book_helpp.me.uk × Hotel_trivago.com.ph | 10×14 | 140 | 7 | 1 | 0/0/1 | 0/0/1 |
| 6 | Book_helpp.me.uk × LocalBusiness_bricklayersnearme.com.au | 10×21 | 210 | 13 | 2 | 0/0/2 | 0/0/2 |
| 7 | Book_helpp.me.uk × Movie_bollywoodmdb.com | 10×15 | 150 | 14 | 2 | 1/1/1 | 1/1/1 |
| 8 | Book_helpp.me.uk × MusicAlbum_epitaph.com | 10×6 | 60 | 7 | 1 | 0/0/1 | 0/0/1 |
| 9 | Book_helpp.me.uk × MusicRecording_fourfreshmen.com | 10×5 | 50 | 7 | 1 | 0/0/1 | 1/0/0 |
| 10 | Book_helpp.me.uk × Recipe_amycaseycooks.com | 10×28 | 280 | 14 | 2 | 0/0/2 | 0/0/2 |
| 11 | Book_helpp.me.uk × Recipe_contentednesscooking.com | 10×28 | 280 | 14 | 2 | 0/0/2 | 0/0/2 |
| 12 | Book_jasabandarq.co × CreativeWork_cdyer.co.uk | 10×8 | 80 | 14 | 2 | 0/0/2 | 1/1/1 |
| 13 | Book_jasabandarq.co × Event_datingagencyconference.com | 10×16 | 160 | 7 | 1 | 1/0/0 | 1/0/0 |
| 14 | Book_jasabandarq.co × Event_idate2029.com | 10×16 | 160 | 14 | 2 | 0/0/2 | 0/0/2 |
| 15 | Book_jasabandarq.co × Hotel_trivago.com.ph | 10×14 | 140 | 7 | 1 | 0/0/1 | 1/0/0 |
| 16 | Book_jasabandarq.co × LocalBusiness_bricklayersnearme.com.au | 10×21 | 210 | 7 | 1 | 0/0/1 | 0/0/1 |
| 17 | Book_jasabandarq.co × LocalBusiness_seedtechnologies.com | 10×18 | 180 | 7 | 1 | 0/0/1 | 0/0/1 |
| 18 | Book_jasabandarq.co × Movie_bollywoodmdb.com | 10×15 | 150 | 20 | 3 | 1/0/2 | 2/0/1 |
| 19 | Book_jasabandarq.co × MusicAlbum_epitaph.com | 10×6 | 60 | 7 | 1 | 1/0/0 | 1/0/0 |
| 20 | Book_jasabandarq.co × MusicRecording_fourfreshmen.com | 10×5 | 50 | 12 | 2 | 0/0/2 | 1/0/1 |
| 21 | Book_jasabandarq.co × Product_danvilleflorist.org | 10×5 | 50 | 7 | 1 | 0/0/1 | 0/0/1 |
| 22 | Book_jasabandarq.co × Recipe_amycaseycooks.com | 10×28 | 280 | 14 | 2 | 0/0/2 | 1/0/1 |
| 23 | Book_jasabandarq.co × Recipe_contentednesscooking.com | 10×28 | 280 | 20 | 3 | 0/0/3 | 1/0/2 |
| 24 | CreativeWork_cdyer.co.uk × Event_datingagencyconference.com | 8×16 | 128 | 7 | 1 | 1/0/0 | 0/0/1 |
| 25 | CreativeWork_cdyer.co.uk × Event_idate2029.com | 8×16 | 128 | 7 | 1 | 1/0/0 | 0/0/1 |
| 26 | CreativeWork_cdyer.co.uk × Hotel_trivago.com.ph | 8×14 | 112 | 7 | 1 | 0/0/1 | 0/0/1 |
| 27 | CreativeWork_cdyer.co.uk × Movie_bollywoodmdb.com | 8×15 | 120 | 27 | 4 | 0/1/4 | 0/0/4 |
| 28 | CreativeWork_cdyer.co.uk × MusicAlbum_epitaph.com | 8×6 | 48 | 7 | 1 | 0/0/1 | 1/0/0 |
| 29 | CreativeWork_cdyer.co.uk × MusicRecording_fourfreshmen.com | 8×5 | 40 | 7 | 1 | 0/0/1 | 0/1/1 |
| 30 | CreativeWork_cdyer.co.uk × Recipe_amycaseycooks.com | 8×28 | 224 | 14 | 2 | 0/0/2 | 2/0/0 |
| 31 | CreativeWork_cdyer.co.uk × Recipe_contentednesscooking.com | 8×28 | 224 | 14 | 2 | 0/0/2 | 2/0/0 |
| 32 | Event_datingagencyconference.com × Event_idate2029.com | 16×16 | 256 | 97 | 15 | 14/0/1 | 15/0/0 |
| 33 | Event_datingagencyconference.com × Hotel_trivago.com.ph | 16×14 | 224 | 14 | 2 | 0/0/2 | 1/0/1 |
| 34 | Event_datingagencyconference.com × LocalBusiness_bricklayersnearme.com.au | 16×21 | 336 | 14 | 2 | 0/0/2 | 0/0/2 |
| 35 | Event_datingagencyconference.com × LocalBusiness_seedtechnologies.com | 16×18 | 288 | 7 | 1 | 0/0/1 | 0/0/1 |
| 36 | Event_datingagencyconference.com × Movie_bollywoodmdb.com | 16×15 | 240 | 14 | 2 | 0/0/2 | 1/0/1 |
| 37 | Event_datingagencyconference.com × MusicAlbum_epitaph.com | 16×6 | 96 | 7 | 1 | 0/0/1 | 0/0/1 |
| 38 | Event_datingagencyconference.com × MusicAlbum_linga.org | 16×6 | 96 | 7 | 1 | 0/0/1 | 0/0/1 |
| 39 | Event_datingagencyconference.com × MusicRecording_fourfreshmen.com | 16×5 | 80 | 14 | 2 | 0/0/2 | 0/0/2 |
| 40 | Event_datingagencyconference.com × Product_danvilleflorist.org | 16×5 | 80 | 7 | 1 | 0/0/1 | 0/0/1 |
| 41 | Event_datingagencyconference.com × Product_flowers-idaho.com | 16×5 | 80 | 7 | 1 | 0/0/1 | 0/0/1 |
| 42 | Event_datingagencyconference.com × Recipe_amycaseycooks.com | 16×28 | 448 | 14 | 2 | 1/0/1 | 1/0/1 |
| 43 | Event_datingagencyconference.com × Recipe_contentednesscooking.com | 16×28 | 448 | 13 | 2 | 1/0/1 | 1/0/1 |
| 44 | Event_datingagencyconference.com × SportsEvent_footballzz.co.uk | 16×9 | 144 | 28 | 4 | 2/0/2 | 2/0/2 |
| 45 | Event_idate2029.com × Hotel_trivago.com.ph | 16×14 | 224 | 7 | 1 | 1/0/0 | 0/0/1 |
| 46 | Event_idate2029.com × LocalBusiness_bricklayersnearme.com.au | 16×21 | 336 | 7 | 1 | 0/0/1 | 0/0/1 |
| 47 | Event_idate2029.com × LocalBusiness_seedtechnologies.com | 16×18 | 288 | 14 | 2 | 0/0/2 | 0/0/2 |
| 48 | Event_idate2029.com × Movie_bollywoodmdb.com | 16×15 | 240 | 21 | 3 | 1/0/2 | 3/0/0 |
| 49 | Event_idate2029.com × MusicAlbum_epitaph.com | 16×6 | 96 | 7 | 1 | 0/0/1 | 0/0/1 |
| 50 | Event_idate2029.com × MusicAlbum_linga.org | 16×6 | 96 | 7 | 1 | 0/0/1 | 0/0/1 |
| 51 | Event_idate2029.com × MusicRecording_fourfreshmen.com | 16×5 | 80 | 7 | 1 | 0/0/1 | 1/0/0 |
| 52 | Event_idate2029.com × Product_danvilleflorist.org | 16×5 | 80 | 7 | 1 | 0/0/1 | 0/0/1 |
| 53 | Event_idate2029.com × Product_flowers-idaho.com | 16×5 | 80 | 7 | 1 | 0/0/1 | 0/0/1 |
| 54 | Event_idate2029.com × Recipe_contentednesscooking.com | 16×28 | 448 | 7 | 1 | 0/0/1 | 0/0/1 |
| 55 | Event_idate2029.com × SportsEvent_footballzz.co.uk | 16×9 | 144 | 27 | 4 | 2/1/2 | 2/0/2 |
| 56 | Hotel_elounda.com × Hotel_trivago.com.ph | 7×14 | 98 | 25 | 4 | 4/0/0 | 0/3/4 |
| 57 | Hotel_elounda.com × LocalBusiness_bricklayersnearme.com.au | 7×21 | 147 | 19 | 3 | 3/0/0 | 0/0/3 |
| 58 | Hotel_elounda.com × LocalBusiness_seedtechnologies.com | 7×18 | 126 | 21 | 3 | 3/0/0 | 3/0/0 |
| 59 | Hotel_elounda.com × MusicAlbum_linga.org | 7×6 | 42 | 7 | 1 | 0/0/1 | 0/0/1 |
| 60 | Hotel_elounda.com × MusicRecording_fourfreshmen.com | 7×5 | 35 | 7 | 1 | 0/0/1 | 0/0/1 |
| 61 | Hotel_trivago.com.ph × LocalBusiness_bricklayersnearme.com.au | 14×21 | 294 | 49 | 7 | 6/0/1 | 0/0/7 |
| 62 | Hotel_trivago.com.ph × LocalBusiness_seedtechnologies.com | 14×18 | 252 | 53 | 8 | 7/0/1 | 4/0/4 |
| 63 | Hotel_trivago.com.ph × Movie_bollywoodmdb.com | 14×15 | 210 | 7 | 1 | 0/0/1 | 0/0/1 |
| 64 | Hotel_trivago.com.ph × Person_fite.tv | 14×12 | 168 | 13 | 2 | 1/0/1 | 0/0/2 |
| 65 | Hotel_trivago.com.ph × Recipe_contentednesscooking.com | 14×28 | 392 | 7 | 1 | 0/0/1 | 0/0/1 |
| 66 | Hotel_trivago.com.ph × SportsEvent_footballzz.co.uk | 14×9 | 126 | 7 | 1 | 0/0/1 | 0/0/1 |
| 67 | LocalBusiness_bricklayersnearme.com.au × LocalBusiness_seedtechnologies.com | 21×18 | 378 | 88 | 13 | 8/0/5 | 5/0/8 |
| 68 | LocalBusiness_bricklayersnearme.com.au × Movie_bollywoodmdb.com | 21×15 | 315 | 24 | 4 | 0/0/4 | 0/0/4 |
| 69 | LocalBusiness_bricklayersnearme.com.au × Person_fite.tv | 21×12 | 252 | 21 | 3 | 0/0/3 | 1/1/2 |
| 70 | LocalBusiness_bricklayersnearme.com.au × Product_flowers-idaho.com | 21×5 | 105 | 7 | 1 | 0/0/1 | 0/0/1 |
| 71 | LocalBusiness_bricklayersnearme.com.au × Recipe_amycaseycooks.com | 21×28 | 588 | 14 | 2 | 0/0/2 | 0/0/2 |
| 72 | LocalBusiness_bricklayersnearme.com.au × Recipe_contentednesscooking.com | 21×28 | 588 | 7 | 1 | 0/0/1 | 0/0/1 |
| 73 | LocalBusiness_seedtechnologies.com × Person_fite.tv | 18×12 | 216 | 13 | 2 | 1/0/1 | 1/0/1 |
| 74 | LocalBusiness_seedtechnologies.com × Recipe_amycaseycooks.com | 18×28 | 504 | 7 | 1 | 0/0/1 | 0/0/1 |
| 75 | Movie_bollywoodmdb.com × MusicAlbum_epitaph.com | 15×6 | 90 | 14 | 2 | 0/0/2 | 1/0/1 |
| 76 | Movie_bollywoodmdb.com × MusicAlbum_linga.org | 15×6 | 90 | 7 | 1 | 0/0/1 | 1/0/0 |
| 77 | Movie_bollywoodmdb.com × MusicRecording_fourfreshmen.com | 15×5 | 75 | 13 | 2 | 1/0/1 | 2/0/0 |
| 78 | Movie_bollywoodmdb.com × Recipe_amycaseycooks.com | 15×28 | 420 | 21 | 3 | 0/0/3 | 1/0/2 |
| 79 | Movie_bollywoodmdb.com × Recipe_contentednesscooking.com | 15×28 | 420 | 7 | 1 | 0/0/1 | 0/0/1 |
| 80 | MusicAlbum_epitaph.com × MusicAlbum_linga.org | 6×6 | 36 | 25 | 4 | 3/0/1 | 3/1/1 |
| 81 | MusicAlbum_epitaph.com × MusicRecording_fourfreshmen.com | 6×5 | 30 | 19 | 3 | 3/0/0 | 2/0/1 |
| 82 | MusicAlbum_epitaph.com × Product_flowers-idaho.com | 6×5 | 30 | 7 | 1 | 0/0/1 | 0/0/1 |
| 83 | MusicAlbum_epitaph.com × Recipe_amycaseycooks.com | 6×28 | 168 | 7 | 1 | 0/0/1 | 0/0/1 |
| 84 | MusicAlbum_linga.org × MusicRecording_fourfreshmen.com | 6×5 | 30 | 14 | 2 | 1/0/1 | 1/0/1 |
| 85 | MusicRecording_fourfreshmen.com × Product_danvilleflorist.org | 5×5 | 25 | 7 | 1 | 0/0/1 | 0/0/1 |
| 86 | MusicRecording_fourfreshmen.com × Recipe_amycaseycooks.com | 5×28 | 140 | 7 | 1 | 0/0/1 | 0/0/1 |
| 87 | Person_fite.tv × Product_flowers-idaho.com | 12×5 | 60 | 7 | 1 | 0/0/1 | 0/0/1 |
| 88 | Person_fite.tv × Recipe_contentednesscooking.com | 12×28 | 336 | 7 | 1 | 0/0/1 | 0/0/1 |
| 89 | Person_fite.tv × TVEpisode_tvnz.co.nz | 12×3 | 36 | 7 | 1 | 0/0/1 | 0/0/1 |
| 90 | Product_danvilleflorist.org × Product_flowers-idaho.com | 5×5 | 25 | 24 | 4 | 4/0/0 | 4/0/0 |
| 91 | Product_danvilleflorist.org × SportsEvent_footballzz.co.uk | 5×9 | 45 | 7 | 1 | 0/0/1 | 0/0/1 |
| 92 | Product_flowers-idaho.com × SportsEvent_footballzz.co.uk | 5×9 | 45 | 7 | 1 | 0/0/1 | 0/0/1 |
| 93 | Recipe_amycaseycooks.com × Recipe_contentednesscooking.com | 28×28 | 784 | 146 | 22 | 16/1/6 | 11/1/11 |

Across the 93 cases the Cartesian product contains 17,143 possible pairs. The label file contains 1,522 of them (226 positives and 1,296 negatives). 15,621 possible pairs were never judged.

## Pooled counts

These are the sums of the case sections. They match `reports/sotab_sm.json`.

| Method | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Same column index | 49 | 56 | 177 | 46.67 | 21.68 | 29.61 |
| Lexical baseline | 49 | 56 | 177 | 46.67 | 21.68 | 29.61 |
| COMA, values only | 79 | 58 | 147 | 57.66 | 34.96 | 43.53 |
| COMA, names and values | 54 | 55 | 172 | 49.54 | 23.89 | 32.24 |
| Cupid | 67 | 41 | 159 | 62.04 | 29.65 | 40.12 |
| Jaccard-Levenshtein | 60 | 30 | 166 | 66.67 | 26.55 | 37.97 |
| Gemini 3.5 Flash-Lite | 98 | 4 | 128 | 96.08 | 43.36 | 59.76 |
| Groq gpt-oss-120b | 94 | 11 | 132 | 89.52 | 41.59 | 56.80 |

## How to present the procedure

The experiment has four steps, and each step was kept separate from the test labels.

1. **Fix the cases.** The 93 pairs, the column positions, and the 1,522 labels come
   from the published test split. This project did not draw new negatives and did not
   move a table between splits.
2. **Fit only the classical knobs, and only on validation.** COMA's `delta`, Cupid's
   thresholds, Jaccard's distance threshold, and the final one-to-one cutoff were
   chosen by validation F1. The test labels were not looked at during that choice.
   Gemini and Groq have no fitted threshold.
3. **Run each method once per test pair.** Language models saw five sample values and
   the shared instruction. Classical methods saw up to 1,000 non-empty rows and no
   instruction. Neither family saw the label of the pair it was scoring.
4. **Score only labeled candidates, pooled.** One precision, one recall, and one F1
   per method, from the sums in the table above. Per-case counts in the index are the
   breakdown of those sums, not a second metric.


## Case 1: Book_helpp.me.uk × Book_jasabandarq.co

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 100.
- Labeled candidates: 56, of which 9 are positives and 47 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.2 | negative |
| left.0 → right.3 | negative |
| left.0 → right.5 | negative |
| left.0 → right.8 | negative |
| left.0 → right.9 | negative |
| left.1 → right.1 | positive |
| left.1 → right.2 | negative |
| left.1 → right.4 | negative |
| left.1 → right.6 | negative |
| left.1 → right.8 | negative |
| left.2 → right.0 | negative |
| left.2 → right.2 | positive |
| left.2 → right.7 | negative |
| left.2 → right.8 | negative |
| left.3 → right.1 | negative |
| left.3 → right.3 | negative |
| left.3 → right.4 | negative |
| left.3 → right.7 | negative |
| left.3 → right.8 | positive |
| left.3 → right.9 | negative |
| left.4 → right.0 | negative |
| left.4 → right.3 | positive |
| left.4 → right.7 | negative |
| left.4 → right.8 | negative |
| left.4 → right.9 | negative |
| left.5 → right.0 | negative |
| left.5 → right.1 | negative |
| left.5 → right.5 | positive |
| left.5 → right.6 | negative |
| left.5 → right.7 | negative |
| left.5 → right.8 | negative |
| left.6 → right.1 | negative |
| left.6 → right.4 | negative |
| left.6 → right.5 | negative |
| left.6 → right.6 | positive |
| left.6 → right.7 | negative |
| left.6 → right.8 | negative |
| left.6 → right.9 | negative |
| left.7 → right.0 | negative |
| left.7 → right.2 | negative |
| left.7 → right.4 | negative |
| left.7 → right.7 | positive |
| left.7 → right.8 | negative |
| left.8 → right.0 | negative |
| left.8 → right.1 | negative |
| left.8 → right.2 | negative |
| left.8 → right.3 | negative |
| left.8 → right.4 | negative |
| left.8 → right.5 | negative |
| left.8 → right.6 | negative |
| left.8 → right.7 | negative |
| left.8 → right.8 | negative |
| left.8 → right.9 | positive |
| left.9 → right.4 | positive |
| left.9 → right.7 | negative |
| left.9 → right.9 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__Book_jasabandarq.co
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - right.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - right.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - right.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - right.4 (number)  samples: 224, 194, 269, 115, 421
  - right.5 (text)  samples: English
  - right.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - right.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - right.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - right.9 (number)  samples: 310, 164, 236, 674, 321
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.1 | TP |
| left.2 → right.2 | TP |
| left.3 → right.8 | TP |
| left.4 → right.3 | TP |
| left.5 → right.5 | TP |
| left.6 → right.6 | TP |
| left.7 → right.7 | TP |

- True positives (7): left.1 → right.1, left.2 → right.2, left.3 → right.8, left.4 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.7
- False positives (0): none
- False negatives (2): left.8 → right.9, left.9 → right.4
- Returned but not counted (1): left.0 → right.0

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.1 | TP |
| left.2 → right.2 | TP |
| left.3 → right.8 | TP |
| left.4 → right.3 | TP |
| left.5 → right.5 | TP |
| left.6 → right.6 | TP |
| left.7 → right.7 | TP |
| left.8 → right.4 | FP |
| left.9 → right.9 | FP |

- True positives (7): left.1 → right.1, left.2 → right.2, left.3 → right.8, left.4 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.7
- False positives (2): left.8 → right.4, left.9 → right.9
- False negatives (2): left.8 → right.9, left.9 → right.4
- Returned but not counted (1): left.0 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 |  | TP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | FP |
| left.5 → right.5 |  | TP |
| left.6 → right.6 |  | TP |
| left.7 → right.7 |  | TP |
| left.8 → right.8 |  | FP |
| left.9 → right.9 |  | FP |

- True positives (5): left.1 → right.1, left.2 → right.2, left.5 → right.5, left.6 → right.6, left.7 → right.7
- False positives (3): left.3 → right.3, left.8 → right.8, left.9 → right.9
- False negatives (4): left.3 → right.8, left.4 → right.3, left.8 → right.9, left.9 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | TP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | TP |
| left.6 → right.6 |  | TP |
| left.7 → right.7 |  | TP |
| left.8 → right.8 |  | FP |
| left.9 → right.9 |  | FP |

- True positives (5): left.1 → right.1, left.2 → right.2, left.5 → right.5, left.6 → right.6, left.7 → right.7
- False positives (3): left.3 → right.3, left.8 → right.8, left.9 → right.9
- False negatives (4): left.3 → right.8, left.4 → right.3, left.8 → right.9, left.9 → right.4
- Returned but not counted (2): left.0 → right.0, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.328 | not counted |
| left.1 → right.1 | 0.467 | TP |
| left.2 → right.2 | 0.186 | TP |
| left.3 → right.8 | 0.556 | TP |
| left.4 → right.3 | 0.993 | TP |
| left.5 → right.5 | 1.000 | TP |
| left.6 → right.6 | 0.467 | TP |
| left.7 → right.7 | 1.000 | TP |
| left.8 → right.9 | 0.626 | TP |
| left.9 → right.4 | 0.842 | TP |

- True positives (9): left.1 → right.1, left.2 → right.2, left.3 → right.8, left.4 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.9, left.9 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.664 | not counted |
| left.1 → right.1 | 0.733 | TP |
| left.2 → right.2 | 0.593 | TP |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 1.000 | TP |
| left.6 → right.6 | 0.733 | TP |
| left.7 → right.7 | 1.000 | TP |
| left.8 → right.8 | 0.500 | FP |
| left.9 → right.9 | 0.735 | FP |

- True positives (5): left.1 → right.1, left.2 → right.2, left.5 → right.5, left.6 → right.6, left.7 → right.7
- False positives (3): left.3 → right.3, left.8 → right.8, left.9 → right.9
- False negatives (4): left.3 → right.8, left.4 → right.3, left.8 → right.9, left.9 → right.4
- Returned but not counted (2): left.0 → right.0, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | TP |
| left.2 → right.2 | 0.866 | TP |
| left.3 → right.8 | 0.766 | TP |
| left.4 → right.3 | 0.766 | TP |
| left.5 → right.5 | 0.866 | TP |
| left.6 → right.6 | 0.866 | TP |
| left.7 → right.7 | 0.866 | TP |
| left.8 → right.4 | 0.766 | FP |
| left.9 → right.9 | 0.866 | FP |

- True positives (7): left.1 → right.1, left.2 → right.2, left.3 → right.8, left.4 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.7
- False positives (2): left.8 → right.4, left.9 → right.9
- False negatives (2): left.8 → right.9, left.9 → right.4
- Returned but not counted (1): left.0 → right.0

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.053 | not counted |
| left.1 → right.1 | 0.208 | TP |
| left.2 → right.2 | 0.962 | TP |
| left.3 → right.8 | 1.000 | TP |
| left.4 → right.3 | 0.591 | TP |
| left.5 → right.5 | 1.000 | TP |
| left.6 → right.6 | 0.208 | TP |
| left.7 → right.7 | 1.000 | TP |
| left.8 → right.4 | 1.000 | FP |
| left.9 → right.9 | 1.000 | FP |

- True positives (7): left.1 → right.1, left.2 → right.2, left.3 → right.8, left.4 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.7
- False positives (2): left.8 → right.4, left.9 → right.9
- False negatives (2): left.8 → right.9, left.9 → right.4
- Returned but not counted (1): left.0 → right.0


## Case 2: Book_helpp.me.uk × CreativeWork_cdyer.co.uk

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 20, of which 3 are positives and 17 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.1 → right.4 | negative |
| left.1 → right.6 | negative |
| left.3 → right.0 | negative |
| left.3 → right.1 | positive |
| left.3 → right.3 | negative |
| left.3 → right.7 | negative |
| left.4 → right.3 | negative |
| left.5 → right.0 | negative |
| left.5 → right.4 | positive |
| left.5 → right.7 | negative |
| left.6 → right.0 | negative |
| left.6 → right.2 | negative |
| left.6 → right.6 | positive |
| left.6 → right.7 | negative |
| left.7 → right.1 | negative |
| left.8 → right.1 | negative |
| left.8 → right.4 | negative |
| left.8 → right.6 | negative |
| left.9 → right.7 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__CreativeWork_cdyer.co.uk
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - right.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - right.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - right.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - right.4 (text)  samples: en-gb
  - right.5 (text)  samples: 2020.0
  - right.6 (text)  samples: Chris Dyer
  - right.7 (text)  samples: Chris Dyer
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.3 → right.1 | TP |

- True positives (1): left.3 → right.1
- False positives (0): none
- False negatives (2): left.5 → right.4, left.6 → right.6
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.4 | TP |

- True positives (1): left.5 → right.4
- False positives (0): none
- False negatives (2): left.3 → right.1, left.6 → right.6
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | FP |
| left.6 → right.6 |  | TP |

- True positives (1): left.6 → right.6
- False positives (1): left.3 → right.3
- False negatives (2): left.3 → right.1, left.5 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | TP |
| left.7 → right.7 |  | not counted |

- True positives (1): left.6 → right.6
- False positives (1): left.3 → right.3
- False negatives (2): left.3 → right.1, left.5 → right.4
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.2 | 0.005 | not counted |
| left.1 → right.0 | 0.007 | not counted |
| left.3 → right.1 | 0.210 | TP |
| left.6 → right.6 | 0.004 | TP |

- True positives (2): left.3 → right.1, left.6 → right.6
- False positives (0): none
- False negatives (1): left.5 → right.4
- Returned but not counted (2): left.0 → right.2, left.1 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.503 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.597 | FP |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.502 | TP |
| left.7 → right.7 | 0.500 | not counted |

- True positives (1): left.6 → right.6
- False positives (1): left.3 → right.3
- False negatives (2): left.3 → right.1, left.5 → right.4
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.7 | 0.766 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | FP |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | TP |

- True positives (1): left.6 → right.6
- False positives (1): left.3 → right.3
- False negatives (2): left.3 → right.1, left.5 → right.4
- Returned but not counted (5): left.0 → right.0, left.1 → right.7, left.2 → right.2, left.4 → right.4, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.1 | 0.999 | TP |

- True positives (1): left.3 → right.1
- False positives (0): none
- False negatives (2): left.5 → right.4, left.6 → right.6
- Returned but not counted (0): none


## Case 3: Book_helpp.me.uk × Event_datingagencyconference.com

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 160.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | positive |
| left.0 → right.3 | negative |
| left.0 → right.8 | negative |
| left.0 → right.10 | negative |
| left.1 → right.6 | negative |
| left.3 → right.2 | negative |
| left.3 → right.3 | negative |
| left.3 → right.14 | negative |
| left.5 → right.0 | negative |
| left.5 → right.8 | positive |
| left.5 → right.10 | negative |
| left.7 → right.1 | negative |
| left.8 → right.1 | negative |
| left.8 → right.8 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__Event_datingagencyconference.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: 2021-05-21T07:00:00
  - right.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - right.2 (text)  samples: 2021-05-22T17:00:00
  - right.3 (text)  samples: I.B.C. LTD.
  - right.4 (text)  samples: P0Y0M2DT0H0M0S
  - right.5 (text)  samples: 24-78, 24-82, 25-81
  - right.6 (text)  samples: Internet Dating Conference
  - right.7 (text)  samples: T07:00
  - right.8 (text)  samples: en-US
  - right.9 (text)  samples: To Be Announced
  - right.10 (text)  samples: http://schema.org/LimitedAvailability
  - right.11 (text)  samples: EURO
  - right.12 (text)  samples: 1970-01-01T12:00:00
  - right.13 (number)  samples: 280
  - right.14 (number)  samples: 1500
  - right.15 (number)  samples: 4.7
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.8 | TP |

- True positives (1): left.5 → right.8
- False positives (0): none
- False negatives (1): left.0 → right.1
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.8 | TP |

- True positives (1): left.5 → right.8
- False positives (0): none
- False negatives (1): left.0 → right.1
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | FP |
| left.8 → right.8 |  | FP |

- True positives (0): none
- False positives (2): left.3 → right.3, left.8 → right.8
- False negatives (2): left.0 → right.1, left.5 → right.8
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | FP |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (2): left.3 → right.3, left.8 → right.8
- False negatives (2): left.0 → right.1, left.5 → right.8
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.8 | 0.003 | FP |
| left.1 → right.3 | 0.011 | not counted |
| left.3 → right.0 | 0.094 | not counted |
| left.7 → right.15 | 0.285 | not counted |
| left.9 → right.13 | 0.020 | not counted |

- True positives (0): none
- False positives (1): left.0 → right.8
- False negatives (2): left.0 → right.1, left.5 → right.8
- Returned but not counted (4): left.1 → right.3, left.3 → right.0, left.7 → right.15, left.9 → right.13

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.502 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | FP |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (2): left.3 → right.3, left.8 → right.8
- False negatives (2): left.0 → right.1, left.5 → right.8
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.766 | FP |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.8 | 0.766 | not counted |
| left.3 → right.0 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |

- True positives (0): none
- False positives (1): left.0 → right.3
- False negatives (2): left.0 → right.1, left.5 → right.8
- Returned but not counted (6): left.1 → right.1, left.2 → right.8, left.3 → right.0, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.2 | 0.059 | FP |
| left.7 → right.15 | 0.556 | not counted |
| left.8 → right.14 | 0.002 | not counted |
| left.9 → right.13 | 0.047 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.2
- False negatives (2): left.0 → right.1, left.5 → right.8
- Returned but not counted (3): left.7 → right.15, left.8 → right.14, left.9 → right.13


## Case 4: Book_helpp.me.uk × Event_idate2029.com

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 160.
- Labeled candidates: 20, of which 3 are positives and 17 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.7 | negative |
| left.0 → right.13 | negative |
| left.2 → right.1 | negative |
| left.3 → right.11 | negative |
| left.4 → right.5 | negative |
| left.5 → right.0 | negative |
| left.5 → right.7 | positive |
| left.5 → right.10 | negative |
| left.5 → right.11 | negative |
| left.6 → right.14 | negative |
| left.7 → right.1 | negative |
| left.7 → right.9 | negative |
| left.7 → right.13 | positive |
| left.7 → right.14 | negative |
| left.8 → right.0 | negative |
| left.8 → right.7 | negative |
| left.8 → right.9 | negative |
| left.8 → right.13 | negative |
| left.8 → right.14 | positive |
| left.9 → right.2 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__Event_idate2029.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - right.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - right.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - right.3 (text)  samples: I.B.C. LTD.
  - right.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - right.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - right.6 (text)  samples: T07:00
  - right.7 (text)  samples: en-US
  - right.8 (text)  samples: Internet Dating Conference
  - right.9 (text)  samples: http://schema.org/LimitedAvailability
  - right.10 (text)  samples: EURO
  - right.11 (text)  samples: 1970-01-01T12:00:00
  - right.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - right.13 (text)  samples: 4.7
  - right.14 (text)  samples: 1500.0
  - right.15 (number)  samples: 280
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.5 → right.7, left.7 → right.13, left.8 → right.14
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.7 | TP |
| left.7 → right.13 | TP |
| left.9 → right.14 | not counted |

- True positives (2): left.5 → right.7, left.7 → right.13
- False positives (0): none
- False negatives (1): left.8 → right.14
- Returned but not counted (1): left.9 → right.14

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.5 → right.7, left.7 → right.13, left.8 → right.14
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.5 → right.7, left.7 → right.13, left.8 → right.14
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.3 | 0.017 | not counted |
| left.3 → right.1 | 0.110 | not counted |
| left.7 → right.13 | 0.296 | TP |
| left.9 → right.15 | 0.040 | not counted |

- True positives (1): left.7 → right.13
- False positives (0): none
- False negatives (2): left.5 → right.7, left.8 → right.14
- Returned but not counted (3): left.1 → right.3, left.3 → right.1, left.9 → right.15

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.503 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.5 → right.7, left.7 → right.13, left.8 → right.14
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.3 | 0.766 | not counted |
| left.2 → right.7 | 0.766 | not counted |
| left.3 → right.1 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.8 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.5 → right.7, left.7 → right.13, left.8 → right.14
- Returned but not counted (7): left.0 → right.0, left.1 → right.3, left.2 → right.7, left.3 → right.1, left.4 → right.4, left.5 → right.5, left.6 → right.8

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.2 | 0.059 | not counted |
| left.7 → right.13 | 0.526 | TP |
| left.9 → right.15 | 0.047 | not counted |

- True positives (1): left.7 → right.13
- False positives (0): none
- False negatives (2): left.5 → right.7, left.8 → right.14
- Returned but not counted (2): left.3 → right.2, left.9 → right.15


## Case 5: Book_helpp.me.uk × Hotel_trivago.com.ph

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 140.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.13 | negative |
| left.2 → right.10 | negative |
| left.6 → right.9 | negative |
| left.8 → right.5 | negative |
| left.8 → right.7 | negative |
| left.8 → right.9 | positive |
| left.9 → right.9 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__Hotel_trivago.com.ph
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - right.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - right.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - right.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - right.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - right.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - right.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - right.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - right.8 (text)  samples: 10.0
  - right.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - right.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - right.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - right.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - right.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.9
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.9
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.9 → right.9 |  | FP |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (1): left.8 → right.9
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | FP |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (1): left.8 → right.9
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.051 | not counted |
| left.3 → right.1 | 0.326 | not counted |
| left.7 → right.12 | 0.750 | not counted |
| left.9 → right.9 | 0.114 | FP |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (1): left.8 → right.9
- Returned but not counted (3): left.0 → right.0, left.3 → right.1, left.7 → right.12

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.525 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.631 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.557 | FP |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (1): left.8 → right.9
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.8 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.9
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.8, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.7 | 0.003 | not counted |
| left.7 → right.12 | 0.897 | not counted |
| left.8 → right.9 | 0.011 | TP |
| left.9 → right.6 | 0.172 | not counted |

- True positives (1): left.8 → right.9
- False positives (0): none
- False negatives (0): none
- Returned but not counted (3): left.1 → right.7, left.7 → right.12, left.9 → right.6


## Case 6: Book_helpp.me.uk × LocalBusiness_bricklayersnearme.com.au

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 210.
- Labeled candidates: 13, of which 2 are positives and 11 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.11 | negative |
| left.3 → right.4 | negative |
| left.6 → right.2 | negative |
| left.6 → right.9 | negative |
| left.7 → right.1 | negative |
| left.7 → right.3 | negative |
| left.7 → right.9 | negative |
| left.7 → right.11 | positive |
| left.7 → right.12 | negative |
| left.8 → right.9 | positive |
| left.8 → right.11 | negative |
| left.8 → right.14 | negative |
| left.8 → right.18 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__LocalBusiness_bricklayersnearme.com.au
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: Bricklayers Near Me
  - right.1 (text)  samples: 1300 032 861
  - right.2 (text)  samples: $$$
  - right.3 (number)  samples: 4217
  - right.4 (text)  samples: info@bricklayersnearme.com.au
  - right.5 (text)  samples: AU
  - right.6 (text)  samples: Benowa
  - right.7 (text)  samples: 89 Edinburgh Road
  - right.8 (number)  samples: 1
  - right.9 (number)  samples: 1
  - right.10 (number)  samples: 5
  - right.11 (number)  samples: 5
  - right.12 (number)  samples: 5
  - right.13 (text)  samples: QLD
  - right.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - right.15 (text)  samples: 09:30
  - right.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - right.17 (text)  samples: 17:00
  - right.18 (text)  samples: customer service
  - right.19 (text)  samples: AU Australia
  - right.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.19 | 0.014 | not counted |
| left.3 → right.14 | 0.151 | not counted |
| left.7 → right.8 | 0.128 | not counted |
| left.9 → right.20 | 0.070 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (4): left.0 → right.19, left.3 → right.14, left.7 → right.8, left.9 → right.20

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.505 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.15 | 0.700 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.7 → right.14 | 0.700 | not counted |
| left.8 → right.8 | 0.900 | not counted |
| left.9 → right.9 | 0.900 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.15, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.14, left.8 → right.8, left.9 → right.9

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.9 → right.3 | 0.012 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.7 → right.11, left.8 → right.9
- Returned but not counted (1): left.9 → right.3


## Case 7: Book_helpp.me.uk × Movie_bollywoodmdb.com

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 150.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.2 | negative |
| left.0 → right.3 | negative |
| left.1 → right.2 | negative |
| left.1 → right.5 | negative |
| left.3 → right.1 | negative |
| left.3 → right.2 | positive |
| left.3 → right.8 | negative |
| left.3 → right.14 | negative |
| left.5 → right.0 | negative |
| left.5 → right.3 | positive |
| left.5 → right.8 | negative |
| left.6 → right.0 | negative |
| left.8 → right.2 | negative |
| left.8 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__Movie_bollywoodmdb.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - right.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - right.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - right.3 (text)  samples: Hindi
  - right.4 (text)  samples: India
  - right.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - right.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - right.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - right.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - right.9 (text)  samples: 1.0
  - right.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - right.11 (text)  samples: 5.0
  - right.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - right.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - right.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.3 → right.1 | FP |
| left.5 → right.3 | TP |

- True positives (1): left.5 → right.3
- False positives (1): left.3 → right.1
- False negatives (1): left.3 → right.2
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.6 | not counted |
| left.3 → right.1 | FP |
| left.5 → right.3 | TP |
| left.7 → right.8 | not counted |
| left.9 → right.10 | not counted |

- True positives (1): left.5 → right.3
- False positives (1): left.3 → right.1
- False negatives (1): left.3 → right.2
- Returned but not counted (4): left.0 → right.0, left.1 → right.6, left.7 → right.8, left.9 → right.10

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.3 → right.2, left.5 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.3 → right.2, left.5 → right.3
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.037 | FP |
| left.1 → right.13 | 0.039 | not counted |
| left.3 → right.5 | 0.353 | not counted |
| left.6 → right.6 | 0.046 | not counted |
| left.7 → right.8 | 0.781 | not counted |

- True positives (0): none
- False positives (1): left.0 → right.3
- False negatives (2): left.3 → right.2, left.5 → right.3
- Returned but not counted (4): left.1 → right.13, left.3 → right.5, left.6 → right.6, left.7 → right.8

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.530 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.523 | not counted |
| left.7 → right.7 | 0.697 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.3 → right.2, left.5 → right.3
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.3 | 0.766 | not counted |
| left.3 → right.2 | 0.766 | TP |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |

- True positives (1): left.3 → right.2
- False positives (0): none
- False negatives (1): left.5 → right.3
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.6 | 0.005 | not counted |
| left.3 → right.1 | 0.999 | FP |
| left.6 → right.0 | 0.001 | FP |
| left.7 → right.10 | 0.429 | not counted |
| left.8 → right.11 | 0.015 | not counted |
| left.9 → right.8 | 0.086 | not counted |

- True positives (0): none
- False positives (2): left.3 → right.1, left.6 → right.0
- False negatives (2): left.3 → right.2, left.5 → right.3
- Returned but not counted (4): left.1 → right.6, left.7 → right.10, left.8 → right.11, left.9 → right.8


## Case 8: Book_helpp.me.uk × MusicAlbum_epitaph.com

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 60.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.2 | negative |
| left.3 → right.0 | negative |
| left.3 → right.1 | negative |
| left.3 → right.2 | positive |
| left.3 → right.4 | negative |
| left.8 → right.2 | negative |
| left.9 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__MusicAlbum_epitaph.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - right.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - right.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - right.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - right.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - right.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.2
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.5 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.2
- Returned but not counted (1): left.1 → right.5

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.2
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.2
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.147 | not counted |
| left.3 → right.2 | 0.330 | TP |
| left.7 → right.0 | 0.417 | not counted |

- True positives (1): left.3 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.0 → right.1, left.7 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.517 | not counted |
| left.1 → right.1 | 0.513 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.515 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.2
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.766 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.0 | 0.766 | FP |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.0
- False negatives (1): left.3 → right.2
- Returned but not counted (4): left.0 → right.3, left.1 → right.1, left.4 → right.4, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.5 | 0.002 | not counted |
| left.6 → right.1 | 0.001 | not counted |
| left.7 → right.0 | 0.474 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.2
- Returned but not counted (3): left.1 → right.5, left.6 → right.1, left.7 → right.0


## Case 9: Book_helpp.me.uk × MusicRecording_fourfreshmen.com

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 50.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.0 → right.4 | negative |
| left.3 → right.0 | negative |
| left.3 → right.3 | negative |
| left.3 → right.4 | positive |
| left.8 → right.4 | negative |
| left.9 → right.1 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.4
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.3 → right.4 | TP |

- True positives (1): left.3 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | FP |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (1): left.3 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (1): left.3 → right.4
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.019 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.4
- Returned but not counted (1): left.0 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.509 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (1): left.3 → right.4
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.4 → right.3 | 0.766 | not counted |
| left.8 → right.4 | 0.766 | FP |

- True positives (0): none
- False positives (1): left.8 → right.4
- False negatives (1): left.3 → right.4
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.3

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.9 → right.4 | 0.009 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.3 → right.4
- Returned but not counted (1): left.9 → right.4


## Case 10: Book_helpp.me.uk × Recipe_amycaseycooks.com

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 280.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.11 | negative |
| left.0 → right.12 | negative |
| left.1 → right.8 | negative |
| left.5 → right.22 | negative |
| left.6 → right.1 | negative |
| left.6 → right.3 | negative |
| left.6 → right.11 | positive |
| left.6 → right.20 | negative |
| left.7 → right.2 | negative |
| left.7 → right.12 | positive |
| left.7 → right.16 | negative |
| left.8 → right.11 | negative |
| left.8 → right.12 | negative |
| left.9 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (1): left.0 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.029 | not counted |
| left.1 → right.20 | 0.013 | not counted |
| left.3 → right.4 | 0.344 | not counted |
| left.6 → right.7 | 0.023 | not counted |
| left.7 → right.19 | 0.740 | not counted |
| left.8 → right.15 | 0.066 | not counted |
| left.9 → right.24 | 0.074 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (7): left.0 → right.0, left.1 → right.20, left.3 → right.4, left.6 → right.7, left.7 → right.19, left.8 → right.15, left.9 → right.24

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.515 | not counted |
| left.1 → right.1 | 0.503 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.4 | 0.800 | not counted |
| left.4 → right.3 | 0.800 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.4, left.4 → right.3, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.13 | 0.360 | not counted |
| left.8 → right.18 | 0.021 | not counted |
| left.9 → right.2 | 0.194 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.7 → right.12
- Returned but not counted (3): left.7 → right.13, left.8 → right.18, left.9 → right.2


## Case 11: Book_helpp.me.uk × Recipe_contentednesscooking.com

- Left file: `test/tables/Book_helpp.me.uk_September2020_CPA.json.gz` — 675 rows, 10 columns, 675 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 280.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.3 → right.2 | positive |
| left.3 → right.3 | negative |
| left.3 → right.23 | negative |
| left.4 → right.16 | negative |
| left.5 → right.12 | negative |
| left.5 → right.19 | negative |
| left.6 → right.2 | negative |
| left.6 → right.12 | negative |
| left.6 → right.16 | positive |
| left.6 → right.21 | negative |
| left.7 → right.2 | negative |
| left.7 → right.18 | negative |
| left.8 → right.2 | negative |
| left.8 → right.16 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_helpp.me.uk__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Best Download [Iain Rowan] Nowhere To Go || [Comics Book] PDF, Free Read [Classics Book] George R.R. Martin's Wild Cards: The Hard Call Part 1 , Free Read [Self Help Book] Knitted Vegetables - by Susie Johns, The Regulators || PDF Download by Richard Bachman Stephen King, Best Read [MatthewLewis] The Castle Spectre || [Business Book] PDF
  - left.1 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.2 (text)  samples: -, 9781844485390, 9780451191014, 9781419156175, 9780892724680
  - left.3 (text)  samples: 2020-06-11T12:19:56+00:00, 2020-06-23T03:37:08+00:00, 2020-06-18T12:17:32+00:00, 2020-06-03T13:43:43+00:00, 2020-06-10T06:29:01+00:00
  - left.4 (text)  samples: Kindle Edition, Comic, Paperback, Mass Market Paperback, Hardcover
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Iain Rowan, Daniel Abraham Eric Battle, Susie Johns, Richard Bachman Stephen King, MatthewLewis
  - left.7 (number)  samples: 3.1, 4.5, 3.2, 3.9, 3.7
  - left.8 (number)  samples: 683, 761, 320, 731, 690
  - left.9 (number)  samples: 131, 123, 295, 492, 164

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.13 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.3 → right.2, left.6 → right.16
- Returned but not counted (1): left.7 → right.13

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.3 → right.2, left.6 → right.16
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | FP |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.3 → right.2, left.6 → right.16
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.3 → right.2, left.6 → right.16
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.7 | 0.054 | not counted |
| left.3 → right.23 | 0.282 | FP |
| left.7 → right.1 | 0.729 | not counted |
| left.9 → right.20 | 0.181 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.23
- False negatives (2): left.3 → right.2, left.6 → right.16
- Returned but not counted (3): left.0 → right.7, left.7 → right.1, left.9 → right.20

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.510 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.501 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.3 → right.2, left.6 → right.16
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.3 | 0.800 | not counted |
| left.2 → right.7 | 0.800 | not counted |
| left.3 → right.2 | 0.800 | TP |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.8 → right.1 | 0.800 | not counted |

- True positives (1): left.3 → right.2
- False positives (0): none
- False negatives (1): left.6 → right.16
- Returned but not counted (7): left.0 → right.0, left.1 → right.3, left.2 → right.7, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.1

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.13 | 0.650 | not counted |
| left.8 → right.14 | 0.072 | not counted |
| left.9 → right.1 | 0.248 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.3 → right.2, left.6 → right.16
- Returned but not counted (3): left.7 → right.13, left.8 → right.14, left.9 → right.1


## Case 12: Book_jasabandarq.co × CreativeWork_cdyer.co.uk

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.4 | negative |
| left.1 → right.6 | negative |
| left.2 → right.1 | negative |
| left.2 → right.4 | negative |
| left.4 → right.2 | negative |
| left.5 → right.0 | negative |
| left.5 → right.4 | positive |
| left.5 → right.6 | negative |
| left.5 → right.7 | negative |
| left.6 → right.0 | negative |
| left.6 → right.6 | positive |
| left.6 → right.7 | negative |
| left.8 → right.4 | negative |
| left.8 → right.6 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__CreativeWork_cdyer.co.uk
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - right.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - right.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - right.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - right.4 (text)  samples: en-gb
  - right.5 (text)  samples: 2020.0
  - right.6 (text)  samples: Chris Dyer
  - right.7 (text)  samples: Chris Dyer
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.8 → right.3 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.4, left.6 → right.6
- Returned but not counted (1): left.8 → right.3

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.6 | FP |
| left.5 → right.4 | TP |
| left.8 → right.1 | not counted |

- True positives (1): left.5 → right.4
- False positives (1): left.1 → right.6
- False negatives (1): left.6 → right.6
- Returned but not counted (1): left.8 → right.1

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.6 → right.6 |  | TP |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.5 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | TP |
| left.7 → right.7 |  | not counted |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.5 → right.4
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.012 | not counted |
| left.1 → right.6 | 0.005 | FP |
| left.6 → right.7 | 0.005 | FP |
| left.8 → right.1 | 0.209 | not counted |

- True positives (0): none
- False positives (2): left.1 → right.6, left.6 → right.7
- False negatives (2): left.5 → right.4, left.6 → right.6
- Returned but not counted (2): left.0 → right.0, left.8 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.506 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.503 | TP |
| left.7 → right.7 | 0.500 | not counted |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.5 → right.4
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.4 | 0.766 | FP |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.7 | 0.766 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | TP |
| left.8 → right.1 | 0.766 | not counted |

- True positives (1): left.6 → right.6
- False positives (1): left.1 → right.4
- False negatives (1): left.5 → right.4
- Returned but not counted (5): left.0 → right.0, left.2 → right.2, left.3 → right.7, left.5 → right.5, left.8 → right.1

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.1 | 0.999 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.4, left.6 → right.6
- Returned but not counted (1): left.8 → right.1


## Case 13: Book_jasabandarq.co × Event_datingagencyconference.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 160.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.6 | negative |
| left.0 → right.8 | negative |
| left.0 → right.11 | negative |
| left.5 → right.0 | negative |
| left.5 → right.8 | positive |
| left.5 → right.10 | negative |
| left.8 → right.8 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__Event_datingagencyconference.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: 2021-05-21T07:00:00
  - right.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - right.2 (text)  samples: 2021-05-22T17:00:00
  - right.3 (text)  samples: I.B.C. LTD.
  - right.4 (text)  samples: P0Y0M2DT0H0M0S
  - right.5 (text)  samples: 24-78, 24-82, 25-81
  - right.6 (text)  samples: Internet Dating Conference
  - right.7 (text)  samples: T07:00
  - right.8 (text)  samples: en-US
  - right.9 (text)  samples: To Be Announced
  - right.10 (text)  samples: http://schema.org/LimitedAvailability
  - right.11 (text)  samples: EURO
  - right.12 (text)  samples: 1970-01-01T12:00:00
  - right.13 (number)  samples: 280
  - right.14 (number)  samples: 1500
  - right.15 (number)  samples: 4.7
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.8 | TP |
| left.7 → right.15 | not counted |

- True positives (1): left.5 → right.8
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.7 → right.15

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.8 | TP |
| left.7 → right.15 | not counted |
| left.8 → right.0 | not counted |

- True positives (1): left.5 → right.8
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.7 → right.15, left.8 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.8 |  | FP |

- True positives (0): none
- False positives (1): left.8 → right.8
- False negatives (1): left.5 → right.8
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | FP |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (1): left.8 → right.8
- False negatives (1): left.5 → right.8
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.3 | 0.009 | not counted |
| left.4 → right.13 | 0.015 | not counted |
| left.7 → right.15 | 0.287 | not counted |
| left.8 → right.0 | 0.087 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.5 → right.8
- Returned but not counted (4): left.1 → right.3, left.4 → right.13, left.7 → right.15, left.8 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.501 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.501 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | FP |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.8 → right.8
- False negatives (1): left.5 → right.8
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.766 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.8 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.0 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.5 → right.8
- Returned but not counted (7): left.0 → right.4, left.1 → right.1, left.2 → right.8, left.3 → right.3, left.5 → right.5, left.6 → right.6, left.8 → right.0

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.13 | 0.058 | not counted |
| left.7 → right.15 | 0.556 | not counted |
| left.8 → right.2 | 0.063 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.5 → right.8
- Returned but not counted (3): left.4 → right.13, left.7 → right.15, left.8 → right.2


## Case 14: Book_jasabandarq.co × Event_idate2029.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 160.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.13 | negative |
| left.3 → right.6 | negative |
| left.3 → right.7 | negative |
| left.5 → right.0 | negative |
| left.5 → right.7 | positive |
| left.5 → right.10 | negative |
| left.5 → right.14 | negative |
| left.7 → right.4 | negative |
| left.7 → right.5 | negative |
| left.7 → right.8 | negative |
| left.7 → right.12 | negative |
| left.7 → right.13 | positive |
| left.8 → right.7 | negative |
| left.8 → right.13 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__Event_idate2029.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - right.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - right.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - right.3 (text)  samples: I.B.C. LTD.
  - right.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - right.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - right.6 (text)  samples: T07:00
  - right.7 (text)  samples: en-US
  - right.8 (text)  samples: Internet Dating Conference
  - right.9 (text)  samples: http://schema.org/LimitedAvailability
  - right.10 (text)  samples: EURO
  - right.11 (text)  samples: 1970-01-01T12:00:00
  - right.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - right.13 (text)  samples: 4.7
  - right.14 (text)  samples: 1500.0
  - right.15 (number)  samples: 280
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.7, left.7 → right.13
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.7, left.7 → right.13
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.7, left.7 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.7, left.7 → right.13
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.3 | 0.013 | not counted |
| left.4 → right.15 | 0.028 | not counted |
| left.7 → right.13 | 0.295 | TP |
| left.8 → right.1 | 0.102 | not counted |

- True positives (1): left.7 → right.13
- False positives (0): none
- False negatives (1): left.5 → right.7
- Returned but not counted (3): left.1 → right.3, left.4 → right.15, left.8 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.503 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.7, left.7 → right.13
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.4 | 0.766 | not counted |
| left.2 → right.7 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.8 | 0.766 | not counted |
| left.8 → right.1 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.5 → right.7, left.7 → right.13
- Returned but not counted (7): left.0 → right.0, left.1 → right.4, left.2 → right.7, left.3 → right.3, left.5 → right.5, left.6 → right.8, left.8 → right.1

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.15 | 0.058 | not counted |
| left.7 → right.13 | 0.526 | TP |
| left.8 → right.2 | 0.063 | not counted |

- True positives (1): left.7 → right.13
- False positives (0): none
- False negatives (1): left.5 → right.7
- Returned but not counted (2): left.4 → right.15, left.8 → right.2


## Case 15: Book_jasabandarq.co × Hotel_trivago.com.ph

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 140.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.0 → right.12 | negative |
| left.3 → right.6 | negative |
| left.7 → right.6 | negative |
| left.7 → right.10 | negative |
| left.7 → right.12 | positive |
| left.8 → right.12 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__Hotel_trivago.com.ph
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - right.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - right.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - right.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - right.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - right.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - right.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - right.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - right.8 (text)  samples: 10.0
  - right.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - right.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - right.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - right.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - right.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.12 | TP |
| left.9 → right.9 | not counted |

- True positives (1): left.7 → right.12
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.9 → right.9

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.12
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.055 | not counted |
| left.4 → right.9 | 0.097 | not counted |
| left.7 → right.12 | 0.728 | TP |
| left.8 → right.1 | 0.324 | not counted |

- True positives (1): left.7 → right.12
- False positives (0): none
- False negatives (0): none
- Returned but not counted (3): left.0 → right.0, left.4 → right.9, left.8 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.527 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.519 | not counted |
| left.9 → right.9 | 0.534 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.12
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.12
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5, left.6 → right.6, left.8 → right.8

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.7 | 0.002 | not counted |
| left.4 → right.6 | 0.171 | not counted |
| left.7 → right.12 | 0.897 | TP |
| left.9 → right.9 | 0.017 | not counted |

- True positives (1): left.7 → right.12
- False positives (0): none
- False negatives (0): none
- Returned but not counted (3): left.1 → right.7, left.4 → right.6, left.9 → right.9


## Case 16: Book_jasabandarq.co × LocalBusiness_bricklayersnearme.com.au

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 210.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.11 | negative |
| left.4 → right.13 | negative |
| left.5 → right.14 | negative |
| left.7 → right.10 | negative |
| left.7 → right.11 | positive |
| left.7 → right.12 | negative |
| left.8 → right.11 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__LocalBusiness_bricklayersnearme.com.au
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Bricklayers Near Me
  - right.1 (text)  samples: 1300 032 861
  - right.2 (text)  samples: $$$
  - right.3 (number)  samples: 4217
  - right.4 (text)  samples: info@bricklayersnearme.com.au
  - right.5 (text)  samples: AU
  - right.6 (text)  samples: Benowa
  - right.7 (text)  samples: 89 Edinburgh Road
  - right.8 (number)  samples: 1
  - right.9 (number)  samples: 1
  - right.10 (number)  samples: 5
  - right.11 (number)  samples: 5
  - right.12 (number)  samples: 5
  - right.13 (text)  samples: QLD
  - right.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - right.15 (text)  samples: 09:30
  - right.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - right.17 (text)  samples: 17:00
  - right.18 (text)  samples: customer service
  - right.19 (text)  samples: AU Australia
  - right.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.18 | 0.009 | not counted |
| left.4 → right.20 | 0.057 | not counted |
| left.7 → right.8 | 0.120 | not counted |
| left.8 → right.14 | 0.143 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (4): left.0 → right.18, left.4 → right.20, left.7 → right.8, left.8 → right.14

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.502 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.4 | 0.800 | not counted |
| left.4 → right.3 | 0.800 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.7 → right.14 | 0.700 | not counted |
| left.8 → right.15 | 0.700 | not counted |
| left.9 → right.9 | 0.900 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.4, left.4 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.14, left.8 → right.15, left.9 → right.9

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.3 | 0.011 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.11
- Returned but not counted (1): left.4 → right.3


## Case 17: Book_jasabandarq.co × LocalBusiness_seedtechnologies.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 180.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.17 | negative |
| left.1 → right.4 | negative |
| left.6 → right.12 | negative |
| left.8 → right.12 | negative |
| left.9 → right.1 | negative |
| left.9 → right.2 | negative |
| left.9 → right.12 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__LocalBusiness_seedtechnologies.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Seed Technologies
  - right.1 (text)  samples: (918) 742-0028
  - right.2 (text)  samples: 395 - 8000
  - right.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - right.4 (text)  samples: sales@seedtechnologies.com
  - right.5 (text)  samples: Check, Credit Card
  - right.6 (text)  samples: US
  - right.7 (text)  samples: US Dollars
  - right.8 (text)  samples: OK
  - right.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - right.10 (number)  samples: 74105
  - right.11 (text)  samples: Tulsa
  - right.12 (number)  samples: 13
  - right.13 (number)  samples: -95.964217
  - right.14 (number)  samples: 36.089208
  - right.15 (number)  samples: 5
  - right.16 (text)  samples: customer support
  - right.17 (text)  samples: Seed Technologies Service Area
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.6 | 0.007 | not counted |
| left.1 → right.5 | 0.004 | not counted |
| left.4 → right.2 | 0.018 | not counted |
| left.7 → right.15 | 0.111 | not counted |
| left.8 → right.12 | 0.029 | FP |
| left.9 → right.1 | 0.015 | FP |

- True positives (0): none
- False positives (2): left.8 → right.12, left.9 → right.1
- False negatives (1): left.9 → right.12
- Returned but not counted (4): left.0 → right.6, left.1 → right.5, left.4 → right.2, left.7 → right.15

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.12 | 0.058 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (1): left.4 → right.12


## Case 18: Book_jasabandarq.co × Movie_bollywoodmdb.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 150.
- Labeled candidates: 20, of which 3 are positives and 17 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.2 | negative |
| left.0 → right.3 | negative |
| left.0 → right.8 | negative |
| left.1 → right.10 | negative |
| left.1 → right.14 | negative |
| left.5 → right.0 | negative |
| left.5 → right.3 | positive |
| left.5 → right.8 | negative |
| left.7 → right.0 | negative |
| left.7 → right.2 | negative |
| left.7 → right.6 | negative |
| left.7 → right.8 | positive |
| left.7 → right.10 | negative |
| left.7 → right.13 | negative |
| left.8 → right.1 | negative |
| left.8 → right.2 | positive |
| left.8 → right.3 | negative |
| left.8 → right.5 | negative |
| left.8 → right.8 | negative |
| left.9 → right.7 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__Movie_bollywoodmdb.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - right.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - right.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - right.3 (text)  samples: Hindi
  - right.4 (text)  samples: India
  - right.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - right.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - right.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - right.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - right.9 (text)  samples: 1.0
  - right.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - right.11 (text)  samples: 5.0
  - right.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - right.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - right.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.3 | TP |

- True positives (1): left.5 → right.3
- False positives (0): none
- False negatives (2): left.7 → right.8, left.8 → right.2
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.5 → right.3 | TP |
| left.7 → right.8 | TP |

- True positives (2): left.5 → right.3, left.7 → right.8
- False positives (0): none
- False negatives (1): left.8 → right.2
- Returned but not counted (1): left.0 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.8 |  | FP |

- True positives (0): none
- False positives (1): left.8 → right.8
- False negatives (3): left.5 → right.3, left.7 → right.8, left.8 → right.2
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | FP |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (1): left.8 → right.8
- False negatives (3): left.5 → right.3, left.7 → right.8, left.8 → right.2
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.038 | not counted |
| left.1 → right.6 | 0.045 | not counted |
| left.6 → right.13 | 0.040 | not counted |
| left.7 → right.8 | 0.774 | TP |
| left.8 → right.5 | 0.348 | FP |

- True positives (1): left.7 → right.8
- False positives (1): left.8 → right.5
- False negatives (2): left.5 → right.3, left.8 → right.2
- Returned but not counted (3): left.0 → right.4, left.1 → right.6, left.6 → right.13

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.528 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.522 | not counted |
| left.7 → right.7 | 0.690 | not counted |
| left.8 → right.8 | 0.500 | FP |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.8 → right.8
- False negatives (3): left.5 → right.3, left.7 → right.8, left.8 → right.2
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.4 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.2 | 0.766 | TP |

- True positives (1): left.8 → right.2
- False positives (0): none
- False negatives (2): left.5 → right.3, left.7 → right.8
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.4, left.3 → right.3, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.0 | 0.001 | not counted |
| left.4 → right.8 | 0.094 | not counted |
| left.6 → right.6 | 0.004 | not counted |
| left.7 → right.10 | 0.429 | FP |
| left.8 → right.1 | 0.999 | FP |
| left.9 → right.11 | 0.009 | not counted |

- True positives (0): none
- False positives (2): left.7 → right.10, left.8 → right.1
- False negatives (3): left.5 → right.3, left.7 → right.8, left.8 → right.2
- Returned but not counted (4): left.1 → right.0, left.4 → right.8, left.6 → right.6, left.9 → right.11


## Case 19: Book_jasabandarq.co × MusicAlbum_epitaph.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 60.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.2 | negative |
| left.1 → right.4 | negative |
| left.3 → right.2 | negative |
| left.7 → right.2 | negative |
| left.8 → right.0 | negative |
| left.8 → right.2 | positive |
| left.8 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__MusicAlbum_epitaph.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - right.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - right.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - right.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - right.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - right.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.5 | not counted |
| left.8 → right.2 | TP |

- True positives (1): left.8 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.1 → right.5

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | not counted |
| left.1 → right.5 | not counted |
| left.8 → right.2 | TP |

- True positives (1): left.8 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.0 → right.1, left.1 → right.5

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.2
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.2
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.158 | not counted |
| left.7 → right.0 | 0.425 | not counted |
| left.8 → right.2 | 0.348 | TP |

- True positives (1): left.8 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.0 → right.1, left.7 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.517 | not counted |
| left.1 → right.1 | 0.513 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.512 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.2
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.766 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.8 → right.0 | 0.766 | FP |

- True positives (0): none
- False positives (1): left.8 → right.0
- False negatives (1): left.8 → right.2
- Returned but not counted (4): left.0 → right.4, left.1 → right.1, left.3 → right.3, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.5 | 0.003 | not counted |
| left.3 → right.1 | 0.002 | not counted |
| left.7 → right.0 | 0.474 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.2
- Returned but not counted (3): left.1 → right.5, left.3 → right.1, left.7 → right.0


## Case 20: Book_jasabandarq.co × MusicRecording_fourfreshmen.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 50.
- Labeled candidates: 12, of which 2 are positives and 10 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.3 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | negative |
| left.4 → right.0 | negative |
| left.4 → right.2 | negative |
| left.7 → right.3 | negative |
| left.7 → right.4 | negative |
| left.8 → right.0 | negative |
| left.8 → right.1 | negative |
| left.8 → right.3 | negative |
| left.8 → right.4 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.0 → right.0, left.8 → right.4
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.8 → right.4
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.8 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.8 → right.4
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.018 | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.8 → right.4
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.509 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.8 → right.4
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.8 → right.4
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.4 | 0.014 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.0 → right.0, left.8 → right.4
- Returned but not counted (1): left.4 → right.4


## Case 21: Book_jasabandarq.co × Product_danvilleflorist.org

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/Product_danvilleflorist.org_September2020_CPA.json.gz` — 85 rows, 5 columns, 85 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 50.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.1 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | negative |
| left.3 → right.4 | negative |
| left.8 → right.0 | negative |
| left.8 → right.1 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__Product_danvilleflorist.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Enduring Love Wreath, Unstoppable Romance, Romance Medley, Peace Lily Plant, Cupid's Arrow
  - right.1 (text)  samples: Sympathy and Funeral, Roses Red Birthday for Her Premium Collection Anniversary Love and Romance Valen, Birthday for Her Anniversary Purple Love and Romance Valentine's Day, Green Plants Sympathy and Funeral Business Gifting Lilies Blooming Plants, Pink Valentine's Day Anniversary Love and Romance
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock, OutOfStock
  - right.4 (text)  samples: UFN1188, UFN0991, UFN1861S, UFN1606, UFN1138S
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.043 | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.521 | TP |
| left.1 → right.1 | 0.504 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.4 | 0.766 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.4

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none


## Case 22: Book_jasabandarq.co × Recipe_amycaseycooks.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 280.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.7 | negative |
| left.0 → right.11 | negative |
| left.4 → right.22 | negative |
| left.6 → right.2 | negative |
| left.6 → right.10 | negative |
| left.6 → right.11 | positive |
| left.6 → right.13 | negative |
| left.7 → right.13 | negative |
| left.7 → right.16 | negative |
| left.8 → right.11 | negative |
| left.8 → right.18 | negative |
| left.9 → right.2 | negative |
| left.9 → right.13 | positive |
| left.9 → right.15 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.9 → right.13
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.12 | not counted |
| left.8 → right.4 | not counted |
| left.9 → right.13 | TP |

- True positives (1): left.9 → right.13
- False positives (0): none
- False negatives (1): left.6 → right.11
- Returned but not counted (2): left.7 → right.12, left.8 → right.4

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.9 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.9 → right.13
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.028 | not counted |
| left.1 → right.22 | 0.011 | not counted |
| left.4 → right.15 | 0.074 | not counted |
| left.6 → right.20 | 0.012 | not counted |
| left.7 → right.19 | 0.732 | not counted |
| left.8 → right.4 | 0.344 | not counted |
| left.9 → right.25 | 0.029 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.9 → right.13
- Returned but not counted (7): left.0 → right.0, left.1 → right.22, left.4 → right.15, left.6 → right.20, left.7 → right.19, left.8 → right.4, left.9 → right.25

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.514 | not counted |
| left.1 → right.1 | 0.502 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.9 → right.13
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.8 → right.4 | 0.800 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.11, left.9 → right.13
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5, left.6 → right.6, left.8 → right.4

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.2 | 0.188 | not counted |
| left.7 → right.13 | 0.360 | FP |
| left.9 → right.18 | 0.027 | not counted |

- True positives (0): none
- False positives (1): left.7 → right.13
- False negatives (2): left.6 → right.11, left.9 → right.13
- Returned but not counted (2): left.4 → right.2, left.9 → right.18


## Case 23: Book_jasabandarq.co × Recipe_contentednesscooking.com

- Left file: `test/tables/Book_jasabandarq.co_September2020_CPA.json.gz` — 1188 rows, 10 columns, 1000 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 280.
- Labeled candidates: 20, of which 3 are positives and 17 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.16 | negative |
| left.1 → right.15 | negative |
| left.3 → right.21 | negative |
| left.3 → right.23 | negative |
| left.6 → right.2 | negative |
| left.6 → right.12 | negative |
| left.6 → right.14 | negative |
| left.6 → right.16 | positive |
| left.7 → right.2 | negative |
| left.7 → right.14 | negative |
| left.7 → right.24 | negative |
| left.8 → right.2 | positive |
| left.8 → right.3 | negative |
| left.8 → right.16 | negative |
| left.8 → right.22 | negative |
| left.8 → right.23 | negative |
| left.9 → right.0 | negative |
| left.9 → right.2 | negative |
| left.9 → right.14 | positive |
| left.9 → right.20 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Book_jasabandarq.co__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: [PDF] Unlimited Angela's Ashes/'Tis/Teacher Man : by Frank McCourt, DOWNLOAD KINDLE Delhi - by Khushwant Singh, [AZW] Humboldt's Gift | BY Saul Bellow, [ Cold Cereal || PDF Read by Adam Rex], [KINDLE] Free Read The Maytrees : by Annie Dillard
  - left.1 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.2 (text)  samples: 9780007777341, 9780140126198, 9780140189445, 9780062060020, 9780061239533
  - left.3 (text)  samples: Hardcover, Paperback, Mass Market, Mass Market Paperback, None
  - left.4 (number)  samples: 224, 194, 269, 115, 421
  - left.5 (text)  samples: English
  - left.6 (text)  samples: Frank McCourt, Khushwant Singh, Saul Bellow, Adam Rex, Annie Dillard
  - left.7 (number)  samples: 3.2, 4.9, 4.2, 3.1, 3.7
  - left.8 (text)  samples: 2020-06-09T19:25:45+00:00, 2020-06-25T00:05:09+00:00, 2020-06-04T23:29:34+00:00, 2020-06-17T18:19:59+00:00, 2020-06-14T21:33:58+00:00
  - left.9 (number)  samples: 310, 164, 236, 674, 321

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.13 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.6 → right.16, left.8 → right.2, left.9 → right.14
- Returned but not counted (1): left.7 → right.13

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.13 | not counted |
| left.8 → right.2 | TP |

- True positives (1): left.8 → right.2
- False positives (0): none
- False negatives (2): left.6 → right.16, left.9 → right.14
- Returned but not counted (1): left.7 → right.13

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.6 → right.16, left.8 → right.2, left.9 → right.14
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.6 → right.16, left.8 → right.2, left.9 → right.14
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.7 | 0.037 | not counted |
| left.4 → right.20 | 0.183 | not counted |
| left.7 → right.1 | 0.729 | not counted |
| left.8 → right.23 | 0.276 | FP |

- True positives (0): none
- False positives (1): left.8 → right.23
- False negatives (3): left.6 → right.16, left.8 → right.2, left.9 → right.14
- Returned but not counted (3): left.0 → right.7, left.4 → right.20, left.7 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.507 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.6 → right.16, left.8 → right.2, left.9 → right.14
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.4 | 0.800 | not counted |
| left.2 → right.7 | 0.800 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.1 | 0.800 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.8 → right.2 | 0.800 | TP |

- True positives (1): left.8 → right.2
- False positives (0): none
- False negatives (2): left.6 → right.16, left.9 → right.14
- Returned but not counted (7): left.0 → right.0, left.1 → right.4, left.2 → right.7, left.3 → right.3, left.4 → right.1, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.1 | 0.249 | not counted |
| left.7 → right.13 | 0.650 | not counted |
| left.9 → right.14 | 0.072 | TP |

- True positives (1): left.9 → right.14
- False positives (0): none
- False negatives (2): left.6 → right.16, left.8 → right.2
- Returned but not counted (2): left.4 → right.1, left.7 → right.13


## Case 24: CreativeWork_cdyer.co.uk × Event_datingagencyconference.com

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 128.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.8 | negative |
| left.4 → right.0 | negative |
| left.4 → right.8 | positive |
| left.4 → right.10 | negative |
| left.7 → right.0 | negative |
| left.7 → right.8 | negative |
| left.7 → right.9 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__Event_datingagencyconference.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: 2021-05-21T07:00:00
  - right.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - right.2 (text)  samples: 2021-05-22T17:00:00
  - right.3 (text)  samples: I.B.C. LTD.
  - right.4 (text)  samples: P0Y0M2DT0H0M0S
  - right.5 (text)  samples: 24-78, 24-82, 25-81
  - right.6 (text)  samples: Internet Dating Conference
  - right.7 (text)  samples: T07:00
  - right.8 (text)  samples: en-US
  - right.9 (text)  samples: To Be Announced
  - right.10 (text)  samples: http://schema.org/LimitedAvailability
  - right.11 (text)  samples: EURO
  - right.12 (text)  samples: 1970-01-01T12:00:00
  - right.13 (number)  samples: 280
  - right.14 (number)  samples: 1500
  - right.15 (number)  samples: 4.7
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.8 | TP |

- True positives (1): left.4 → right.8
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.0 | not counted |
| left.3 → right.2 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.8
- Returned but not counted (2): left.1 → right.0, left.3 → right.2

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.8
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.8
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.203 | not counted |
| left.1 → right.7 | 0.121 | not counted |
| left.3 → right.12 | 0.186 | not counted |
| left.4 → right.8 | 0.387 | TP |

- True positives (1): left.4 → right.8
- False positives (0): none
- False negatives (0): none
- Returned but not counted (3): left.0 → right.3, left.1 → right.7, left.3 → right.12

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.543 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.8
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.766 | not counted |
| left.1 → right.0 | 0.766 | not counted |
| left.2 → right.3 | 0.766 | not counted |
| left.3 → right.2 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.8 | 0.766 | FP |

- True positives (0): none
- False positives (1): left.7 → right.8
- False negatives (1): left.4 → right.8
- Returned but not counted (7): left.0 → right.1, left.1 → right.0, left.2 → right.3, left.3 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.2 | 0.100 | not counted |
| left.4 → right.8 | 0.333 | TP |
| left.5 → right.5 | 0.200 | not counted |

- True positives (1): left.4 → right.8
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.1 → right.2, left.5 → right.5


## Case 25: CreativeWork_cdyer.co.uk × Event_idate2029.com

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 128.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.7 | negative |
| left.1 → right.5 | negative |
| left.4 → right.0 | negative |
| left.4 → right.7 | positive |
| left.4 → right.10 | negative |
| left.7 → right.1 | negative |
| left.7 → right.7 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__Event_idate2029.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - right.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - right.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - right.3 (text)  samples: I.B.C. LTD.
  - right.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - right.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - right.6 (text)  samples: T07:00
  - right.7 (text)  samples: en-US
  - right.8 (text)  samples: Internet Dating Conference
  - right.9 (text)  samples: http://schema.org/LimitedAvailability
  - right.10 (text)  samples: EURO
  - right.11 (text)  samples: 1970-01-01T12:00:00
  - right.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - right.13 (text)  samples: 4.7
  - right.14 (text)  samples: 1500.0
  - right.15 (number)  samples: 280
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.7 | TP |

- True positives (1): left.4 → right.7
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.1 | not counted |
| left.3 → right.2 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.7
- Returned but not counted (2): left.1 → right.1, left.3 → right.2

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.7 |  | FP |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (1): left.4 → right.7
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | FP |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (1): left.4 → right.7
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.227 | not counted |
| left.1 → right.6 | 0.109 | not counted |
| left.3 → right.11 | 0.204 | not counted |
| left.4 → right.7 | 0.415 | TP |
| left.5 → right.14 | 0.467 | not counted |

- True positives (1): left.4 → right.7
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.0 → right.3, left.1 → right.6, left.3 → right.11, left.5 → right.14

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.516 | not counted |
| left.1 → right.1 | 0.549 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | FP |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (1): left.4 → right.7
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.3 | 0.766 | not counted |
| left.3 → right.2 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.8 | 0.766 | not counted |
| left.7 → right.7 | 0.866 | FP |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (1): left.4 → right.7
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.3, left.3 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.8

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.7 | 0.091 | FP |
| left.1 → right.8 | 0.091 | not counted |
| left.3 → right.13 | 0.091 | not counted |
| left.4 → right.3 | 0.333 | not counted |
| left.5 → right.6 | 0.333 | not counted |

- True positives (0): none
- False positives (1): left.0 → right.7
- False negatives (1): left.4 → right.7
- Returned but not counted (4): left.1 → right.8, left.3 → right.13, left.4 → right.3, left.5 → right.6


## Case 26: CreativeWork_cdyer.co.uk × Hotel_trivago.com.ph

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 112.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | negative |
| left.2 → right.0 | positive |
| left.2 → right.2 | negative |
| left.2 → right.8 | negative |
| left.5 → right.11 | negative |
| left.7 → right.0 | negative |
| left.7 → right.13 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__Hotel_trivago.com.ph
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - right.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - right.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - right.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - right.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - right.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - right.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - right.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - right.8 (text)  samples: 10.0
  - right.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - right.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - right.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - right.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - right.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |
| left.2 → right.2 |  | FP |

- True positives (0): none
- False positives (2): left.0 → right.0, left.2 → right.2
- False negatives (1): left.2 → right.0
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | FP |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |

- True positives (0): none
- False positives (2): left.0 → right.0, left.2 → right.2
- False negatives (1): left.2 → right.0
- Returned but not counted (6): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.2 | 0.027 | not counted |
| left.1 → right.3 | 0.279 | not counted |
| left.2 → right.13 | 0.023 | not counted |
| left.3 → right.1 | 0.308 | not counted |
| left.5 → right.8 | 0.260 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.0
- Returned but not counted (5): left.0 → right.2, left.1 → right.3, left.2 → right.13, left.3 → right.1, left.5 → right.8

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.502 | FP |
| left.1 → right.1 | 0.642 | not counted |
| left.2 → right.2 | 0.514 | FP |
| left.3 → right.3 | 0.591 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |

- True positives (0): none
- False positives (2): left.0 → right.0, left.2 → right.2
- False negatives (1): left.2 → right.0
- Returned but not counted (6): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | FP |
| left.1 → right.8 | 0.766 | not counted |
| left.2 → right.2 | 0.866 | FP |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |

- True positives (0): none
- False positives (2): left.0 → right.0, left.2 → right.2
- False negatives (1): left.2 → right.0
- Returned but not counted (5): left.1 → right.8, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.062 | not counted |
| left.1 → right.1 | 0.059 | not counted |
| left.3 → right.2 | 0.031 | not counted |
| left.4 → right.8 | 0.333 | not counted |
| left.5 → right.9 | 0.124 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.0
- Returned but not counted (5): left.0 → right.3, left.1 → right.1, left.3 → right.2, left.4 → right.8, left.5 → right.9


## Case 27: CreativeWork_cdyer.co.uk × Movie_bollywoodmdb.com

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 120.
- Labeled candidates: 27, of which 4 are positives and 23 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | negative |
| left.0 → right.3 | negative |
| left.0 → right.9 | negative |
| left.0 → right.12 | negative |
| left.1 → right.2 | positive |
| left.1 → right.5 | negative |
| left.1 → right.7 | negative |
| left.1 → right.10 | negative |
| left.1 → right.13 | negative |
| left.2 → right.0 | positive |
| left.2 → right.1 | negative |
| left.2 → right.7 | negative |
| left.2 → right.12 | negative |
| left.3 → right.2 | negative |
| left.3 → right.5 | positive |
| left.3 → right.7 | negative |
| left.3 → right.8 | negative |
| left.4 → right.0 | negative |
| left.4 → right.3 | positive |
| left.4 → right.5 | negative |
| left.4 → right.8 | negative |
| left.5 → right.6 | negative |
| left.7 → right.0 | negative |
| left.7 → right.2 | negative |
| left.7 → right.3 | negative |
| left.7 → right.5 | negative |
| left.7 → right.6 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__Movie_bollywoodmdb.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - right.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - right.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - right.3 (text)  samples: Hindi
  - right.4 (text)  samples: India
  - right.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - right.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - right.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - right.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - right.9 (text)  samples: 1.0
  - right.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - right.11 (text)  samples: 5.0
  - right.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - right.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - right.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.5 | FP |
| left.3 → right.1 | not counted |

- True positives (0): none
- False positives (1): left.1 → right.5
- False negatives (4): left.1 → right.2, left.2 → right.0, left.3 → right.5, left.4 → right.3
- Returned but not counted (1): left.3 → right.1

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.6 → right.6 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (4): left.1 → right.2, left.2 → right.0, left.3 → right.5, left.4 → right.3
- Returned but not counted (1): left.6 → right.6

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |

- True positives (0): none
- False positives (1): left.0 → right.0
- False negatives (4): left.1 → right.2, left.2 → right.0, left.3 → right.5, left.4 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |

- True positives (0): none
- False positives (1): left.0 → right.0
- False negatives (4): left.1 → right.2, left.2 → right.0, left.3 → right.5, left.4 → right.3
- Returned but not counted (7): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.12 | 0.019 | FP |
| left.1 → right.5 | 0.193 | FP |
| left.3 → right.1 | 0.192 | not counted |
| left.5 → right.11 | 0.385 | not counted |

- True positives (0): none
- False positives (2): left.0 → right.12, left.1 → right.5
- False negatives (4): left.1 → right.2, left.2 → right.0, left.3 → right.5, left.4 → right.3
- Returned but not counted (2): left.3 → right.1, left.5 → right.11

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.501 | FP |
| left.1 → right.1 | 0.592 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.530 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.0 → right.0
- False negatives (4): left.1 → right.2, left.2 → right.0, left.3 → right.5, left.4 → right.3
- Returned but not counted (7): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | FP |
| left.1 → right.2 | 0.766 | TP |
| left.2 → right.1 | 0.766 | FP |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |

- True positives (1): left.1 → right.2
- False positives (2): left.0 → right.0, left.2 → right.1
- False negatives (3): left.2 → right.0, left.3 → right.5, left.4 → right.3
- Returned but not counted (4): left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.9 | 0.091 | FP |
| left.1 → right.1 | 0.930 | not counted |
| left.3 → right.5 | 0.722 | TP |
| left.4 → right.3 | 0.333 | TP |
| left.5 → right.4 | 0.333 | not counted |

- True positives (2): left.3 → right.5, left.4 → right.3
- False positives (1): left.0 → right.9
- False negatives (2): left.1 → right.2, left.2 → right.0
- Returned but not counted (2): left.1 → right.1, left.5 → right.4


## Case 28: CreativeWork_cdyer.co.uk × MusicAlbum_epitaph.com

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 48.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.0 | negative |
| left.1 → right.2 | positive |
| left.1 → right.4 | negative |
| left.2 → right.0 | negative |
| left.3 → right.1 | negative |
| left.3 → right.2 | negative |
| left.7 → right.2 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__MusicAlbum_epitaph.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - right.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - right.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - right.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - right.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - right.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.2
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.2 | TP |
| left.6 → right.5 | not counted |

- True positives (1): left.1 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.6 → right.5

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.2
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.2
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.002 | not counted |
| left.3 → right.2 | 0.157 | FP |
| left.4 → right.1 | 0.006 | not counted |
| left.5 → right.0 | 0.290 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.2
- False negatives (1): left.1 → right.2
- Returned but not counted (3): left.0 → right.3, left.4 → right.1, left.5 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.501 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.501 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.2
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.766 | not counted |
| left.1 → right.0 | 0.766 | FP |
| left.2 → right.3 | 0.766 | not counted |
| left.3 → right.2 | 0.766 | FP |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |

- True positives (0): none
- False positives (2): left.1 → right.0, left.3 → right.2
- False negatives (1): left.1 → right.2
- Returned but not counted (4): left.0 → right.1, left.2 → right.3, left.4 → right.4, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.004 | not counted |
| left.4 → right.5 | 0.011 | not counted |
| left.5 → right.0 | 0.091 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.2
- Returned but not counted (3): left.0 → right.4, left.4 → right.5, left.5 → right.0


## Case 29: CreativeWork_cdyer.co.uk × MusicRecording_fourfreshmen.com

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 40.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.0 | negative |
| left.1 → right.1 | negative |
| left.1 → right.3 | negative |
| left.1 → right.4 | positive |
| left.4 → right.4 | negative |
| left.5 → right.4 | negative |
| left.7 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.4
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.5 → right.4 | FP |

- True positives (0): none
- False positives (1): left.5 → right.4
- False negatives (1): left.1 → right.4
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 |  | FP |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (2): left.1 → right.1, left.4 → right.4
- False negatives (1): left.1 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | FP |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (2): left.1 → right.1, left.4 → right.4
- False negatives (1): left.1 → right.4
- Returned but not counted (3): left.0 → right.0, left.2 → right.2, left.3 → right.3

#### COMA, values only

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.4
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | FP |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | FP |

- True positives (0): none
- False positives (2): left.1 → right.1, left.4 → right.4
- False negatives (1): left.1 → right.4
- Returned but not counted (3): left.0 → right.0, left.2 → right.2, left.3 → right.3

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.4 → right.1 | 0.766 | not counted |
| left.5 → right.3 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.4
- Returned but not counted (4): left.0 → right.0, left.2 → right.2, left.4 → right.1, left.5 → right.3

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.4
- Returned but not counted (0): none


## Case 30: CreativeWork_cdyer.co.uk × Recipe_amycaseycooks.com

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 224.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.11 | negative |
| left.0 → right.27 | negative |
| left.1 → right.2 | negative |
| left.1 → right.4 | positive |
| left.1 → right.21 | negative |
| left.2 → right.25 | negative |
| left.3 → right.4 | negative |
| left.3 → right.9 | negative |
| left.6 → right.0 | negative |
| left.6 → right.3 | negative |
| left.6 → right.11 | positive |
| left.7 → right.4 | negative |
| left.7 → right.5 | negative |
| left.7 → right.11 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.4, left.6 → right.11
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.4 | TP |
| left.6 → right.11 | TP |

- True positives (2): left.1 → right.4, left.6 → right.11
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.4, left.6 → right.11
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.4, left.6 → right.11
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.4 | 0.319 | FP |
| left.5 → right.22 | 0.442 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.4
- False negatives (2): left.1 → right.4, left.6 → right.11
- Returned but not counted (1): left.5 → right.22

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.503 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.4, left.6 → right.11
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.4 | 0.800 | TP |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.15 | 0.700 | not counted |
| left.4 → right.1 | 0.800 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.7 → right.7 | 0.900 | not counted |

- True positives (1): left.1 → right.4
- False positives (0): none
- False negatives (1): left.6 → right.11
- Returned but not counted (7): left.0 → right.0, left.2 → right.2, left.3 → right.15, left.4 → right.1, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.059 | not counted |
| left.1 → right.22 | 0.077 | not counted |
| left.3 → right.13 | 0.059 | not counted |
| left.4 → right.12 | 0.333 | not counted |
| left.5 → right.20 | 0.200 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.4, left.6 → right.11
- Returned but not counted (5): left.0 → right.3, left.1 → right.22, left.3 → right.13, left.4 → right.12, left.5 → right.20


## Case 31: CreativeWork_cdyer.co.uk × Recipe_contentednesscooking.com

- Left file: `test/tables/CreativeWork_cdyer.co.uk_September2020_CPA.json.gz` — 10 rows, 8 columns, 10 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 224.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.10 | negative |
| left.0 → right.16 | negative |
| left.1 → right.2 | positive |
| left.1 → right.3 | negative |
| left.1 → right.10 | negative |
| left.1 → right.19 | negative |
| left.2 → right.14 | negative |
| left.2 → right.22 | negative |
| left.3 → right.2 | negative |
| left.6 → right.0 | negative |
| left.6 → right.3 | negative |
| left.6 → right.16 | positive |
| left.7 → right.2 | negative |
| left.7 → right.16 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: CreativeWork_cdyer.co.uk__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: The Borzoi Bookshop Website, Contact, Intelligent Finishing Systems Website, Dr Laura Corr Website, The Rocksure Club Website
  - left.1 (text)  samples: 2020-02-27T12:21:00+00:00, 2020-02-29T20:16:00+00:00, 2020-02-27T12:10:00+00:00, 2020-02-27T12:22:00+00:00, 2020-02-27T11:47:00+00:00
  - left.2 (text)  samples: The Borzoi Bookshop Website, Contact, Blog, Intelligent Finishing Systems Website, Dr Laura Corr Website
  - left.3 (text)  samples: 2020-08-12T22:11:38+01:00, 2020-08-01T22:37:00+01:00, 2020-08-12T22:07:22+01:00, 2020-08-19T20:31:22+01:00, 2020-09-08T15:53:18+01:00
  - left.4 (text)  samples: en-gb
  - left.5 (text)  samples: 2020.0
  - left.6 (text)  samples: Chris Dyer
  - left.7 (text)  samples: Chris Dyer

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.2, left.6 → right.16
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.2 | TP |
| left.6 → right.16 | TP |

- True positives (2): left.1 → right.2, left.6 → right.16
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.2, left.6 → right.16
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.2, left.6 → right.16
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.2 | 0.263 | FP |
| left.5 → right.14 | 0.337 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.2
- False negatives (2): left.1 → right.2, left.6 → right.16
- Returned but not counted (1): left.5 → right.14

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.514 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.2, left.6 → right.16
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.2 | 0.800 | TP |
| left.2 → right.3 | 0.800 | not counted |
| left.3 → right.13 | 0.700 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.7 → right.7 | 0.900 | not counted |

- True positives (1): left.1 → right.2
- False positives (0): none
- False negatives (1): left.6 → right.16
- Returned but not counted (7): left.0 → right.0, left.2 → right.3, left.3 → right.13, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.14 | 0.045 | not counted |
| left.1 → right.9 | 0.032 | not counted |
| left.3 → right.17 | 0.032 | not counted |
| left.4 → right.11 | 0.333 | not counted |
| left.5 → right.13 | 0.125 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.2, left.6 → right.16
- Returned but not counted (5): left.0 → right.14, left.1 → right.9, left.3 → right.17, left.4 → right.11, left.5 → right.13


## Case 32: Event_datingagencyconference.com × Event_idate2029.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 256.
- Labeled candidates: 97, of which 15 are positives and 82 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | negative |
| left.0 → right.1 | positive |
| left.0 → right.2 | negative |
| left.0 → right.3 | negative |
| left.0 → right.5 | negative |
| left.0 → right.6 | negative |
| left.0 → right.7 | negative |
| left.0 → right.9 | negative |
| left.0 → right.10 | negative |
| left.0 → right.14 | negative |
| left.0 → right.15 | negative |
| left.1 → right.5 | negative |
| left.1 → right.12 | negative |
| left.1 → right.13 | negative |
| left.2 → right.1 | negative |
| left.2 → right.2 | positive |
| left.2 → right.4 | negative |
| left.2 → right.10 | negative |
| left.3 → right.0 | negative |
| left.3 → right.1 | negative |
| left.3 → right.3 | positive |
| left.3 → right.8 | negative |
| left.3 → right.10 | negative |
| left.3 → right.15 | negative |
| left.4 → right.0 | negative |
| left.4 → right.4 | positive |
| left.4 → right.9 | negative |
| left.4 → right.10 | negative |
| left.4 → right.13 | negative |
| left.5 → right.0 | negative |
| left.5 → right.5 | positive |
| left.5 → right.9 | negative |
| left.5 → right.10 | negative |
| left.5 → right.13 | negative |
| left.6 → right.0 | negative |
| left.6 → right.8 | positive |
| left.6 → right.10 | negative |
| left.6 → right.13 | negative |
| left.7 → right.2 | negative |
| left.7 → right.4 | negative |
| left.7 → right.6 | positive |
| left.7 → right.7 | negative |
| left.7 → right.9 | negative |
| left.7 → right.11 | negative |
| left.7 → right.14 | negative |
| left.8 → right.0 | negative |
| left.8 → right.1 | negative |
| left.8 → right.2 | negative |
| left.8 → right.3 | negative |
| left.8 → right.7 | positive |
| left.8 → right.10 | negative |
| left.9 → right.1 | negative |
| left.9 → right.3 | negative |
| left.9 → right.6 | negative |
| left.9 → right.8 | negative |
| left.9 → right.9 | negative |
| left.9 → right.10 | negative |
| left.9 → right.11 | negative |
| left.9 → right.12 | positive |
| left.9 → right.13 | negative |
| left.9 → right.14 | negative |
| left.9 → right.15 | negative |
| left.10 → right.1 | negative |
| left.10 → right.2 | negative |
| left.10 → right.3 | negative |
| left.10 → right.4 | negative |
| left.10 → right.5 | negative |
| left.10 → right.6 | negative |
| left.10 → right.7 | negative |
| left.10 → right.8 | negative |
| left.10 → right.9 | positive |
| left.10 → right.10 | negative |
| left.10 → right.12 | negative |
| left.11 → right.0 | negative |
| left.11 → right.2 | negative |
| left.11 → right.7 | negative |
| left.11 → right.9 | negative |
| left.11 → right.10 | positive |
| left.11 → right.14 | negative |
| left.12 → right.1 | negative |
| left.12 → right.3 | negative |
| left.12 → right.6 | negative |
| left.12 → right.9 | negative |
| left.12 → right.11 | positive |
| left.13 → right.1 | negative |
| left.13 → right.2 | negative |
| left.13 → right.4 | negative |
| left.13 → right.9 | negative |
| left.13 → right.15 | positive |
| left.14 → right.2 | negative |
| left.14 → right.8 | negative |
| left.14 → right.12 | negative |
| left.14 → right.14 | positive |
| left.15 → right.0 | negative |
| left.15 → right.6 | negative |
| left.15 → right.9 | negative |
| left.15 → right.13 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__Event_idate2029.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - right.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - right.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - right.3 (text)  samples: I.B.C. LTD.
  - right.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - right.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - right.6 (text)  samples: T07:00
  - right.7 (text)  samples: en-US
  - right.8 (text)  samples: Internet Dating Conference
  - right.9 (text)  samples: http://schema.org/LimitedAvailability
  - right.10 (text)  samples: EURO
  - right.11 (text)  samples: 1970-01-01T12:00:00
  - right.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - right.13 (text)  samples: 4.7
  - right.14 (text)  samples: 1500.0
  - right.15 (number)  samples: 280
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | TP |
| left.1 → right.0 | not counted |
| left.2 → right.2 | TP |
| left.3 → right.3 | TP |
| left.4 → right.4 | TP |
| left.6 → right.8 | TP |
| left.7 → right.6 | TP |
| left.8 → right.7 | TP |
| left.9 → right.12 | TP |
| left.10 → right.9 | TP |
| left.11 → right.10 | TP |
| left.12 → right.11 | TP |
| left.13 → right.15 | TP |
| left.14 → right.14 | TP |
| left.15 → right.13 | TP |

- True positives (14): left.0 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.6 → right.8, left.7 → right.6, left.8 → right.7, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.12 → right.11, left.13 → right.15, left.14 → right.14, left.15 → right.13
- False positives (0): none
- False negatives (1): left.5 → right.5
- Returned but not counted (1): left.1 → right.0

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | TP |
| left.1 → right.0 | not counted |
| left.2 → right.2 | TP |
| left.3 → right.3 | TP |
| left.4 → right.4 | TP |
| left.5 → right.5 | TP |
| left.6 → right.8 | TP |
| left.7 → right.6 | TP |
| left.8 → right.7 | TP |
| left.9 → right.12 | TP |
| left.10 → right.9 | TP |
| left.11 → right.10 | TP |
| left.12 → right.11 | TP |
| left.13 → right.15 | TP |
| left.14 → right.14 | TP |
| left.15 → right.13 | TP |

- True positives (15): left.0 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.8, left.7 → right.6, left.8 → right.7, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.12 → right.11, left.13 → right.15, left.14 → right.14, left.15 → right.13
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.1 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | TP |
| left.4 → right.4 |  | TP |
| left.5 → right.5 |  | TP |
| left.7 → right.7 |  | FP |
| left.9 → right.9 |  | FP |
| left.10 → right.10 |  | FP |
| left.14 → right.14 |  | TP |

- True positives (5): left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.14 → right.14
- False positives (4): left.0 → right.0, left.7 → right.7, left.9 → right.9, left.10 → right.10
- False negatives (10): left.0 → right.1, left.6 → right.8, left.7 → right.6, left.8 → right.7, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.12 → right.11, left.13 → right.15, left.15 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | TP |
| left.4 → right.4 |  | TP |
| left.5 → right.5 |  | TP |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | FP |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | FP |
| left.10 → right.10 |  | FP |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | TP |
| left.15 → right.15 |  | not counted |

- True positives (5): left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.14 → right.14
- False positives (4): left.0 → right.0, left.7 → right.7, left.9 → right.9, left.10 → right.10
- False negatives (10): left.0 → right.1, left.6 → right.8, left.7 → right.6, left.8 → right.7, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.12 → right.11, left.13 → right.15, left.15 → right.13
- Returned but not counted (7): left.1 → right.1, left.6 → right.6, left.8 → right.8, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.917 | TP |
| left.1 → right.0 | 0.553 | not counted |
| left.2 → right.2 | 0.959 | TP |
| left.3 → right.3 | 1.000 | TP |
| left.4 → right.4 | 0.688 | TP |
| left.5 → right.5 | 0.349 | TP |
| left.6 → right.8 | 1.000 | TP |
| left.7 → right.6 | 1.000 | TP |
| left.8 → right.7 | 1.000 | TP |
| left.9 → right.12 | 0.361 | TP |
| left.10 → right.9 | 1.000 | TP |
| left.11 → right.10 | 1.000 | TP |
| left.12 → right.11 | 1.000 | TP |
| left.13 → right.15 | 1.000 | TP |
| left.14 → right.14 | 0.655 | TP |
| left.15 → right.13 | 1.000 | TP |

- True positives (15): left.0 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.8, left.7 → right.6, left.8 → right.7, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.12 → right.11, left.13 → right.15, left.14 → right.14, left.15 → right.13
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.1 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.513 | FP |
| left.1 → right.1 | 0.538 | not counted |
| left.2 → right.2 | 0.979 | TP |
| left.3 → right.3 | 1.000 | TP |
| left.4 → right.4 | 0.844 | TP |
| left.5 → right.5 | 0.675 | TP |
| left.6 → right.8 | 0.500 | TP |
| left.7 → right.6 | 0.500 | TP |
| left.8 → right.7 | 0.500 | TP |
| left.9 → right.9 | 0.500 | FP |
| left.10 → right.10 | 0.500 | FP |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.15 | 0.500 | TP |
| left.14 → right.14 | 0.828 | TP |
| left.15 → right.13 | 0.500 | TP |

- True positives (10): left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.8, left.7 → right.6, left.8 → right.7, left.13 → right.15, left.14 → right.14, left.15 → right.13
- False positives (3): left.0 → right.0, left.9 → right.9, left.10 → right.10
- False negatives (5): left.0 → right.1, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.12 → right.11
- Returned but not counted (3): left.1 → right.1, left.11 → right.11, left.12 → right.12

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.766 | TP |
| left.1 → right.0 | 0.766 | not counted |
| left.2 → right.2 | 0.866 | TP |
| left.3 → right.3 | 0.866 | TP |
| left.4 → right.4 | 0.866 | TP |
| left.5 → right.5 | 0.866 | TP |
| left.6 → right.7 | 0.766 | not counted |
| left.7 → right.6 | 0.766 | TP |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | FP |
| left.10 → right.10 | 0.866 | FP |
| left.11 → right.12 | 0.766 | not counted |
| left.12 → right.11 | 0.766 | TP |
| left.13 → right.15 | 0.766 | TP |

- True positives (8): left.0 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.6, left.12 → right.11, left.13 → right.15
- False positives (2): left.9 → right.9, left.10 → right.10
- False negatives (7): left.6 → right.8, left.8 → right.7, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.14 → right.14, left.15 → right.13
- Returned but not counted (4): left.1 → right.0, left.6 → right.7, left.8 → right.8, left.11 → right.12

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 1.000 | TP |
| left.1 → right.0 | 0.913 | not counted |
| left.2 → right.2 | 1.000 | TP |
| left.3 → right.3 | 0.500 | TP |
| left.4 → right.4 | 0.667 | TP |
| left.5 → right.5 | 0.545 | TP |
| left.6 → right.8 | 0.500 | TP |
| left.7 → right.6 | 0.500 | TP |
| left.8 → right.7 | 1.000 | TP |
| left.9 → right.12 | 0.125 | TP |
| left.10 → right.9 | 1.000 | TP |
| left.11 → right.10 | 1.000 | TP |
| left.12 → right.11 | 1.000 | TP |
| left.13 → right.15 | 1.000 | TP |
| left.14 → right.14 | 0.500 | TP |
| left.15 → right.13 | 0.500 | TP |

- True positives (15): left.0 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.8, left.7 → right.6, left.8 → right.7, left.9 → right.12, left.10 → right.9, left.11 → right.10, left.12 → right.11, left.13 → right.15, left.14 → right.14, left.15 → right.13
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.1 → right.0


## Case 33: Event_datingagencyconference.com × Hotel_trivago.com.ph

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 224.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.12 | negative |
| left.1 → right.12 | negative |
| left.5 → right.9 | negative |
| left.6 → right.2 | negative |
| left.7 → right.4 | negative |
| left.9 → right.9 | negative |
| left.9 → right.12 | negative |
| left.14 → right.6 | negative |
| left.14 → right.8 | negative |
| left.14 → right.9 | positive |
| left.15 → right.6 | negative |
| left.15 → right.10 | negative |
| left.15 → right.11 | negative |
| left.15 → right.12 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__Hotel_trivago.com.ph
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - right.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - right.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - right.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - right.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - right.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - right.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - right.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - right.8 (text)  samples: 10.0
  - right.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - right.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - right.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - right.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - right.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.9, left.15 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.14 → right.9 | TP |
| left.15 → right.8 | not counted |

- True positives (1): left.14 → right.9
- False positives (0): none
- False negatives (1): left.15 → right.12
- Returned but not counted (1): left.15 → right.8

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.9 → right.9 |  | FP |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (2): left.14 → right.9, left.15 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | FP |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (2): left.14 → right.9, left.15 → right.12
- Returned but not counted (13): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.3 | 0.244 | not counted |
| left.5 → right.9 | 0.032 | FP |
| left.6 → right.13 | 0.088 | not counted |
| left.7 → right.1 | 0.278 | not counted |
| left.15 → right.12 | 0.242 | TP |

- True positives (1): left.15 → right.12
- False positives (1): left.5 → right.9
- False negatives (1): left.14 → right.9
- Returned but not counted (3): left.0 → right.3, left.6 → right.13, left.7 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.505 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | FP |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (2): left.14 → right.9, left.15 → right.12
- Returned but not counted (13): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.8 | 0.766 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.7 | 0.766 | not counted |
| left.9 → right.9 | 0.866 | FP |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.12 → right.12 | 0.866 | not counted |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (2): left.14 → right.9, left.15 → right.12
- Returned but not counted (10): left.0 → right.8, left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.7, left.10 → right.10, left.11 → right.11, left.12 → right.12

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.5 → right.3 | 0.100 | not counted |
| left.8 → right.8 | 0.333 | not counted |
| left.13 → right.9 | 0.010 | not counted |
| left.14 → right.6 | 0.016 | FP |
| left.15 → right.12 | 0.103 | TP |

- True positives (1): left.15 → right.12
- False positives (1): left.14 → right.6
- False negatives (1): left.14 → right.9
- Returned but not counted (3): left.5 → right.3, left.8 → right.8, left.13 → right.9


## Case 34: Event_datingagencyconference.com × LocalBusiness_bricklayersnearme.com.au

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 336.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.11 | negative |
| left.1 → right.9 | negative |
| left.2 → right.7 | negative |
| left.9 → right.9 | negative |
| left.9 → right.11 | negative |
| left.10 → right.0 | negative |
| left.12 → right.19 | negative |
| left.13 → right.18 | negative |
| left.14 → right.9 | positive |
| left.14 → right.11 | negative |
| left.14 → right.12 | negative |
| left.15 → right.0 | negative |
| left.15 → right.11 | positive |
| left.15 → right.12 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__LocalBusiness_bricklayersnearme.com.au
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Bricklayers Near Me
  - right.1 (text)  samples: 1300 032 861
  - right.2 (text)  samples: $$$
  - right.3 (number)  samples: 4217
  - right.4 (text)  samples: info@bricklayersnearme.com.au
  - right.5 (text)  samples: AU
  - right.6 (text)  samples: Benowa
  - right.7 (text)  samples: 89 Edinburgh Road
  - right.8 (number)  samples: 1
  - right.9 (number)  samples: 1
  - right.10 (number)  samples: 5
  - right.11 (number)  samples: 5
  - right.12 (number)  samples: 5
  - right.13 (text)  samples: QLD
  - right.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - right.15 (text)  samples: 09:30
  - right.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - right.17 (text)  samples: 17:00
  - right.18 (text)  samples: customer service
  - right.19 (text)  samples: AU Australia
  - right.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.15 → right.10 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (1): left.15 → right.10

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.15 | not counted |
| left.11 → right.2 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (2): left.7 → right.15, left.11 → right.2

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.9 → right.9 |  | FP |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | FP |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.8 | 0.129 | not counted |
| left.5 → right.14 | 0.059 | not counted |
| left.7 → right.17 | 0.285 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (3): left.1 → right.8, left.5 → right.14, left.7 → right.17

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | FP |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.0 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.2 | 0.766 | not counted |
| left.9 → right.7 | 0.766 | not counted |
| left.10 → right.13 | 0.766 | not counted |
| left.11 → right.18 | 0.766 | not counted |
| left.12 → right.15 | 0.766 | not counted |
| left.13 → right.10 | 0.766 | not counted |
| left.14 → right.11 | 0.766 | FP |
| left.15 → right.14 | 0.766 | not counted |

- True positives (0): none
- False positives (1): left.14 → right.11
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (12): left.1 → right.1, left.3 → right.0, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.2, left.9 → right.7, left.10 → right.13, left.11 → right.18, left.12 → right.15, left.13 → right.10, left.15 → right.14

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.17 | 1.000 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.9, left.15 → right.11
- Returned but not counted (1): left.7 → right.17


## Case 35: Event_datingagencyconference.com × LocalBusiness_seedtechnologies.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 288.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.12 | negative |
| left.6 → right.5 | negative |
| left.9 → right.12 | negative |
| left.12 → right.3 | negative |
| left.14 → right.1 | negative |
| left.14 → right.12 | positive |
| left.14 → right.15 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__LocalBusiness_seedtechnologies.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Seed Technologies
  - right.1 (text)  samples: (918) 742-0028
  - right.2 (text)  samples: 395 - 8000
  - right.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - right.4 (text)  samples: sales@seedtechnologies.com
  - right.5 (text)  samples: Check, Credit Card
  - right.6 (text)  samples: US
  - right.7 (text)  samples: US Dollars
  - right.8 (text)  samples: OK
  - right.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - right.10 (number)  samples: 74105
  - right.11 (text)  samples: Tulsa
  - right.12 (number)  samples: 13
  - right.13 (number)  samples: -95.964217
  - right.14 (number)  samples: 36.089208
  - right.15 (number)  samples: 5
  - right.16 (text)  samples: customer support
  - right.17 (text)  samples: Seed Technologies Service Area
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.11 → right.7 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.12
- Returned but not counted (1): left.11 → right.7

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.12
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.12
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.6 | 0.459 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.12
- Returned but not counted (1): left.8 → right.6

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.12
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.16 | 0.766 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.13 → right.10 | 0.766 | not counted |
| left.14 → right.12 | 0.766 | TP |
| left.15 → right.13 | 0.766 | not counted |

- True positives (1): left.14 → right.12
- False positives (0): none
- False negatives (0): none
- Returned but not counted (11): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.16, left.11 → right.11, left.13 → right.10, left.15 → right.13

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.12
- Returned but not counted (0): none


## Case 36: Event_datingagencyconference.com × Movie_bollywoodmdb.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 240.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.3 | negative |
| left.4 → right.0 | negative |
| left.4 → right.7 | positive |
| left.4 → right.8 | negative |
| left.4 → right.11 | negative |
| left.5 → right.7 | negative |
| left.7 → right.2 | negative |
| left.8 → right.3 | positive |
| left.8 → right.7 | negative |
| left.8 → right.14 | negative |
| left.10 → right.3 | negative |
| left.10 → right.7 | negative |
| left.12 → right.6 | negative |
| left.15 → right.13 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__Movie_bollywoodmdb.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - right.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - right.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - right.3 (text)  samples: Hindi
  - right.4 (text)  samples: India
  - right.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - right.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - right.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - right.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - right.9 (text)  samples: 1.0
  - right.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - right.11 (text)  samples: 5.0
  - right.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - right.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - right.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.15 → right.8 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.7, left.8 → right.3
- Returned but not counted (1): left.15 → right.8

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | not counted |
| left.2 → right.5 | not counted |
| left.3 → right.12 | not counted |
| left.4 → right.7 | TP |
| left.13 → right.10 | not counted |
| left.15 → right.8 | not counted |

- True positives (1): left.4 → right.7
- False positives (0): none
- False negatives (1): left.8 → right.3
- Returned but not counted (5): left.0 → right.1, left.2 → right.5, left.3 → right.12, left.13 → right.10, left.15 → right.8

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.7, left.8 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.7, left.8 → right.3
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.5 | 0.087 | not counted |
| left.1 → right.9 | 0.122 | not counted |
| left.2 → right.2 | 0.121 | not counted |
| left.3 → right.12 | 0.107 | not counted |
| left.5 → right.7 | 0.038 | FP |
| left.12 → right.1 | 0.160 | not counted |
| left.15 → right.8 | 0.298 | not counted |

- True positives (0): none
- False positives (1): left.5 → right.7
- False negatives (2): left.4 → right.7, left.8 → right.3
- Returned but not counted (6): left.0 → right.5, left.1 → right.9, left.2 → right.2, left.3 → right.12, left.12 → right.1, left.15 → right.8

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.509 | not counted |
| left.2 → right.2 | 0.561 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.507 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.7, left.8 → right.3
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.7, left.8 → right.3
- Returned but not counted (10): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.2 | 0.024 | not counted |
| left.2 → right.5 | 0.026 | not counted |
| left.5 → right.4 | 0.200 | not counted |
| left.8 → right.3 | 0.333 | TP |
| left.12 → right.1 | 0.078 | not counted |
| left.13 → right.10 | 0.077 | not counted |

- True positives (1): left.8 → right.3
- False positives (0): none
- False negatives (1): left.4 → right.7
- Returned but not counted (5): left.0 → right.2, left.2 → right.5, left.5 → right.4, left.12 → right.1, left.13 → right.10


## Case 37: Event_datingagencyconference.com × MusicAlbum_epitaph.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 96.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.4 | negative |
| left.4 → right.0 | negative |
| left.4 → right.3 | negative |
| left.4 → right.4 | positive |
| left.10 → right.4 | negative |
| left.12 → right.1 | negative |
| left.15 → right.2 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__MusicAlbum_epitaph.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - right.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - right.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - right.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - right.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - right.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.2 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (1): left.0 → right.2

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.4 |  | TP |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | TP |
| left.5 → right.5 |  | not counted |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.5 → right.2 | 0.031 | not counted |
| left.8 → right.1 | 0.008 | not counted |
| left.10 → right.3 | 0.019 | not counted |
| left.15 → right.0 | 0.039 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (4): left.5 → right.2, left.8 → right.1, left.10 → right.3, left.15 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.501 | not counted |
| left.2 → right.2 | 0.512 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | TP |
| left.5 → right.5 | 0.500 | not counted |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | TP |
| left.5 → right.5 | 0.900 | not counted |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.5 → right.4 | 0.004 | not counted |
| left.8 → right.5 | 0.011 | not counted |
| left.13 → right.0 | 0.045 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (3): left.5 → right.4, left.8 → right.5, left.13 → right.0


## Case 38: Event_datingagencyconference.com × MusicAlbum_linga.org

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_linga.org_September2020_CPA.json.gz` — 24 rows, 6 columns, 24 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 96.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.2 → right.5 | negative |
| left.4 → right.1 | negative |
| left.4 → right.2 | negative |
| left.4 → right.3 | negative |
| left.4 → right.5 | positive |
| left.10 → right.5 | negative |
| left.15 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__MusicAlbum_linga.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Selections, Glory, ancient gates, Christmas Hymns, Amazing Grace
  - right.1 (number)  samples: 9, 10, 13, 18, 19
  - right.2 (text)  samples: Walk the world All Creation Sing Remain You Rescue love like rain Great things H, Higer higher One thing The Risen Son Confidence God Is So Good Jehovah Follow me, King Give Us Peace temple meditation David's Tent Remove the Veil Ancient Gates , Good King Wenceslas Joy to the World Sleigh Ride What Child Is This Away in a Ma, His Name Will Shine How I Got Over I Wish By Your Side Jesus Into my soul When I
  - right.3 (text)  samples: https://tranem.linga.org/320/music-album, https://tranem.linga.org/344/music-album, https://tranem.linga.org/233/music-album, https://tranem.linga.org/298/music-album, https://tranem.linga.org/351/music-album
  - right.4 (text)  samples: Christmas Collection, Praise & Worship, Hillsongs, Barnabasfund, Bill Drake
  - right.5 (text)  samples: PT04M15S PT04M19S PT04M54S PT03M53S PT06M49S PT04M17S PT03M51S PT04M45S PT05M25S, PT184MS PT248MS PT182MS PT241MS PT185MS PT243MS PT129MS PT184MS PT123MS PT249MS, PT06M07S PT04M49S PT02M50S PT06M34S PT04M31S PT06M44S PT04M55S PT05M58S PT07M34S, PT02M57S PT02M10S PT02M34S PT02M56S PT02M58S PT03M41S PT02M11S PT03M14S PT03M31S, PT244MS PT246MS PT120MS PT188MS PT180MS PT183MS PT182MS PT121MS PT189MS PT122MS
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.2 | 0.040 | not counted |
| left.10 → right.3 | 0.090 | not counted |
| left.15 → right.1 | 0.263 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (3): left.8 → right.2, left.10 → right.3, left.15 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.0 | 0.800 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.2 | 0.800 | not counted |
| left.13 → right.1 | 0.700 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (6): left.1 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.2, left.13 → right.1

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.5 → right.0 | 0.037 | not counted |
| left.8 → right.4 | 0.111 | not counted |
| left.13 → right.1 | 0.091 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (3): left.5 → right.0, left.8 → right.4, left.13 → right.1


## Case 39: Event_datingagencyconference.com × MusicRecording_fourfreshmen.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.0 | positive |
| left.1 → right.3 | negative |
| left.1 → right.4 | negative |
| left.2 → right.3 | negative |
| left.4 → right.0 | negative |
| left.4 → right.1 | positive |
| left.4 → right.3 | negative |
| left.4 → right.4 | negative |
| left.9 → right.0 | negative |
| left.9 → right.1 | negative |
| left.10 → right.0 | negative |
| left.10 → right.1 | negative |
| left.15 → right.1 | negative |
| left.15 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (1): left.4 → right.4
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (1): left.4 → right.4
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3

#### COMA, values only

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | FP |

- True positives (0): none
- False positives (1): left.4 → right.4
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.0 | 0.800 | FP |
| left.5 → right.2 | 0.800 | not counted |
| left.13 → right.4 | 0.700 | not counted |

- True positives (0): none
- False positives (1): left.4 → right.0
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (4): left.1 → right.1, left.3 → right.3, left.5 → right.2, left.13 → right.4

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (0): none


## Case 40: Event_datingagencyconference.com × Product_danvilleflorist.org

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/Product_danvilleflorist.org_September2020_CPA.json.gz` — 85 rows, 5 columns, 85 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.3 | negative |
| left.1 → right.1 | negative |
| left.1 → right.2 | negative |
| left.9 → right.3 | negative |
| left.10 → right.2 | negative |
| left.10 → right.3 | positive |
| left.10 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__Product_danvilleflorist.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Enduring Love Wreath, Unstoppable Romance, Romance Medley, Peace Lily Plant, Cupid's Arrow
  - right.1 (text)  samples: Sympathy and Funeral, Roses Red Birthday for Her Premium Collection Anniversary Love and Romance Valen, Birthday for Her Anniversary Purple Love and Romance Valentine's Day, Green Plants Sympathy and Funeral Business Gifting Lilies Blooming Plants, Pink Valentine's Day Anniversary Love and Romance
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock, OutOfStock
  - right.4 (text)  samples: UFN1188, UFN0991, UFN1861S, UFN1606, UFN1138S
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 |  | FP |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | FP |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (1): left.10 → right.3
- Returned but not counted (4): left.0 → right.0, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.10 → right.2 | 0.229 | FP |

- True positives (0): none
- False positives (1): left.10 → right.2
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | FP |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (1): left.10 → right.3
- Returned but not counted (4): left.0 → right.0, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.900 | FP |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.0 | 0.800 | not counted |
| left.6 → right.2 | 0.800 | not counted |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (1): left.10 → right.3
- Returned but not counted (4): left.3 → right.3, left.4 → right.4, left.5 → right.0, left.6 → right.2

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none


## Case 41: Event_datingagencyconference.com × Product_flowers-idaho.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/Product_flowers-idaho.com_September2020_CPA.json.gz` — 333 rows, 5 columns, 333 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.3 | negative |
| left.2 → right.1 | negative |
| left.8 → right.0 | negative |
| left.9 → right.3 | negative |
| left.10 → right.2 | negative |
| left.10 → right.3 | positive |
| left.10 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__Product_flowers-idaho.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Shake Things Up Cocktail Basket, Bistro Chic, Catch Your Heart, Winter Harmony, Exotic Rose Orchid Vase
  - right.1 (text)  samples: UFN1516, UFN1113, UFN1137, UFN1826, UFN1351
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock
  - right.4 (text)  samples: Gift Baskets Birthday Gift Baskets, Any Occasion Spring Birthday Admin's Week I'm Sorry Flowers, Roses Valentine's Day Birthday Love and Romance, Christmas Winter Hanukkah, Roses Anniversary Orchids Love and Romance Valentine's Day I'm Sorry Flowers
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.0 | 0.008 | not counted |
| left.10 → right.2 | 0.177 | FP |

- True positives (0): none
- False positives (1): left.10 → right.2
- False negatives (1): left.10 → right.3
- Returned but not counted (1): left.1 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.0 | 0.800 | not counted |
| left.6 → right.2 | 0.800 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (5): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.0, left.6 → right.2

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.10 → right.3
- Returned but not counted (0): none


## Case 42: Event_datingagencyconference.com × Recipe_amycaseycooks.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 448.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.12 | negative |
| left.0 → right.21 | negative |
| left.0 → right.22 | negative |
| left.1 → right.8 | negative |
| left.1 → right.13 | negative |
| left.9 → right.12 | negative |
| left.9 → right.13 | negative |
| left.14 → right.0 | negative |
| left.14 → right.3 | negative |
| left.14 → right.13 | positive |
| left.14 → right.22 | negative |
| left.15 → right.2 | negative |
| left.15 → right.12 | positive |
| left.15 → right.16 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.15 → right.12 | TP |

- True positives (1): left.15 → right.12
- False positives (0): none
- False negatives (1): left.14 → right.13
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.4 | not counted |
| left.15 → right.12 | TP |

- True positives (1): left.15 → right.12
- False positives (0): none
- False negatives (1): left.14 → right.13
- Returned but not counted (1): left.0 → right.4

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.13, left.15 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.13, left.15 → right.12
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.17 | 0.068 | not counted |
| left.5 → right.15 | 0.033 | not counted |
| left.8 → right.26 | 0.020 | not counted |
| left.12 → right.4 | 0.118 | not counted |
| left.15 → right.19 | 0.314 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.13, left.15 → right.12
- Returned but not counted (5): left.1 → right.17, left.5 → right.15, left.8 → right.26, left.12 → right.4, left.15 → right.19

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.508 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.13, left.15 → right.12
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.766 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.0 | 0.766 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.12 → right.15 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.13, left.15 → right.12
- Returned but not counted (11): left.0 → right.4, left.1 → right.1, left.3 → right.3, left.4 → right.0, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.15

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.5 → right.20 | 0.143 | not counted |
| left.8 → right.12 | 0.333 | not counted |
| left.13 → right.13 | 0.125 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.13, left.15 → right.12
- Returned but not counted (3): left.5 → right.20, left.8 → right.12, left.13 → right.13


## Case 43: Event_datingagencyconference.com × Recipe_contentednesscooking.com

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 448.
- Labeled candidates: 13, of which 2 are positives and 11 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.5 | negative |
| left.3 → right.0 | negative |
| left.5 → right.13 | negative |
| left.6 → right.4 | negative |
| left.8 → right.14 | negative |
| left.9 → right.13 | negative |
| left.14 → right.2 | negative |
| left.14 → right.14 | positive |
| left.14 → right.22 | negative |
| left.15 → right.2 | negative |
| left.15 → right.5 | negative |
| left.15 → right.13 | positive |
| left.15 → right.14 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.15 → right.13 | TP |

- True positives (1): left.15 → right.13
- False positives (0): none
- False negatives (1): left.14 → right.14
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.15 → right.13 | TP |

- True positives (1): left.15 → right.13
- False positives (0): none
- False negatives (1): left.14 → right.14
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.14 → right.14 |  | TP |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (1): left.15 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | TP |
| left.15 → right.15 |  | not counted |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (1): left.15 → right.13
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.13 → right.20 | 0.091 | not counted |
| left.15 → right.13 | 0.331 | TP |

- True positives (1): left.15 → right.13
- False positives (0): none
- False negatives (1): left.14 → right.14
- Returned but not counted (1): left.13 → right.20

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.504 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | TP |
| left.15 → right.15 | 0.570 | not counted |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (1): left.15 → right.13
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.15 → right.15

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.0 | 0.766 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.12 → right.14 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.14 → right.14, left.15 → right.13
- Returned but not counted (11): left.1 → right.0, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.14

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.5 → right.9 | 0.040 | not counted |
| left.8 → right.11 | 0.333 | not counted |
| left.13 → right.1 | 0.091 | not counted |
| left.14 → right.14 | 0.077 | TP |
| left.15 → right.13 | 0.714 | TP |

- True positives (2): left.14 → right.14, left.15 → right.13
- False positives (0): none
- False negatives (0): none
- Returned but not counted (3): left.5 → right.9, left.8 → right.11, left.13 → right.1


## Case 44: Event_datingagencyconference.com × SportsEvent_footballzz.co.uk

- Left file: `test/tables/Event_datingagencyconference.com_September2020_CPA.json.gz` — 11 rows, 16 columns, 11 rows passed to the classical matchers.
- Right file: `test/tables/SportsEvent_footballzz.co.uk_September2020_CPA.json.gz` — 122 rows, 9 columns, 122 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 144.
- Labeled candidates: 28, of which 4 are positives and 24 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | positive |
| left.0 → right.2 | negative |
| left.0 → right.3 | negative |
| left.0 → right.4 | negative |
| left.0 → right.8 | negative |
| left.1 → right.6 | negative |
| left.2 → right.1 | negative |
| left.2 → right.2 | positive |
| left.2 → right.8 | negative |
| left.3 → right.7 | negative |
| left.5 → right.2 | negative |
| left.6 → right.0 | negative |
| left.6 → right.7 | positive |
| left.6 → right.8 | negative |
| left.7 → right.0 | negative |
| left.7 → right.1 | negative |
| left.7 → right.2 | negative |
| left.8 → right.6 | negative |
| left.9 → right.3 | positive |
| left.9 → right.5 | negative |
| left.9 → right.8 | negative |
| left.10 → right.1 | negative |
| left.10 → right.2 | negative |
| left.10 → right.3 | negative |
| left.10 → right.7 | negative |
| left.12 → right.2 | negative |
| left.13 → right.4 | negative |
| left.13 → right.6 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_datingagencyconference.com__SportsEvent_footballzz.co.uk
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 2021-05-21T07:00:00
  - left.1 (text)  samples: May 21-22, 2021 Odessa INTERNET DATING AND DATING INDUSTRY CONFERENCE, May 21-22, 2021 Odessa ONLINE DATING AND DATING INDUSTRY CONFERENCE, INTERNET DATING AND DATING INDUSTRY CONFERENCE - Sponsors and Exhibitors - May 2, To Be Announced and travel info for the May 21-22, 2021 ONLINE DATING AND DATING, INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 
  - left.2 (text)  samples: 2021-05-22T17:00:00
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S
  - left.5 (text)  samples: 24-78, 24-82, 25-81
  - left.6 (text)  samples: Internet Dating Conference
  - left.7 (text)  samples: T07:00
  - left.8 (text)  samples: en-US
  - left.9 (text)  samples: To Be Announced
  - left.10 (text)  samples: http://schema.org/LimitedAvailability
  - left.11 (text)  samples: EURO
  - left.12 (text)  samples: 1970-01-01T12:00:00
  - left.13 (number)  samples: 280
  - left.14 (number)  samples: 1500
  - left.15 (number)  samples: 4.7

TARGET
Schema right
Table right
  - right.0 (text)  samples: Blue Eagles Res. vs. Cumberland United Res. Blue Eagles Res. - Cumberland United, R / L ttir U19 - Thr ttur / SR U19 II R / L ttir U19 vs. Thr ttur / SR U19 II, Al Rabta Kosti vs. Hay Al Wadi Al Rabta Kosti - Hay Al Wadi, LA Galaxy II vs. Orange County SC LA Galaxy II - Orange County SC, B36 (w) vs. F / V kingur / B68 (w) B36 (w) - F / V kingur / B68 (w)
  - right.1 (text)  samples: 2020-10-01T08:30:00, 2020-10-01T20:00:00, 2020-10-01T17:00:00, 2020-10-01T02:00:00, 2020-09-29T21:00:00
  - right.2 (text)  samples: 2020-10-01T10:30:00, 2020-10-01T22:00:00, 2020-10-01T19:00:00, 2020-10-01T04:00:00, 2020-09-29T23:00:00
  - right.3 (text)  samples: Australia, Iceland, Sudan, USA, Faroe Islands
  - right.4 (text)  samples: http://footballzz.co.uk/css/img/fb_img.jpg
  - right.5 (text)  samples: Blue Eagles Res., R / L ttir U19, Al Rabta Kosti, LA Galaxy II, B36 (w)
  - right.6 (text)  samples: primary
  - right.7 (text)  samples: Blue Eagles Res. Cumberland United Res., R / L ttir U19 Thr ttur / SR U19 II, Hay Al Wadi Al Rabta Kosti, Orange County SC LA Galaxy II, B36 (w) F / V kingur / B68 (w)
  - right.8 (text)  samples: Cumberland United Res., Thr ttur / SR U19 II, Hay Al Wadi, Orange County SC, F / V kingur / B68 (w)
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | TP |
| left.2 → right.2 | TP |

- True positives (2): left.0 → right.1, left.2 → right.2
- False positives (0): none
- False negatives (2): left.6 → right.7, left.9 → right.3
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | TP |
| left.2 → right.2 | TP |
| left.10 → right.4 | not counted |

- True positives (2): left.0 → right.1, left.2 → right.2
- False positives (0): none
- False negatives (2): left.6 → right.7, left.9 → right.3
- Returned but not counted (1): left.10 → right.4

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.2 |  | TP |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (3): left.0 → right.1, left.6 → right.7, left.9 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (3): left.0 → right.1, left.6 → right.7, left.9 → right.3
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.1 | 0.088 | FP |
| left.7 → right.2 | 0.094 | FP |
| left.10 → right.4 | 0.085 | not counted |

- True positives (0): none
- False positives (2): left.2 → right.1, left.7 → right.2
- False negatives (4): left.0 → right.1, left.2 → right.2, left.6 → right.7, left.9 → right.3
- Returned but not counted (1): left.10 → right.4

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.503 | not counted |
| left.2 → right.2 | 0.544 | TP |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (3): left.0 → right.1, left.6 → right.7, left.9 → right.3
- Returned but not counted (8): left.0 → right.0, left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.766 | TP |
| left.1 → right.0 | 0.766 | not counted |
| left.2 → right.2 | 0.866 | TP |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.7 | 0.766 | not counted |

- True positives (2): left.0 → right.1, left.2 → right.2
- False positives (0): none
- False negatives (2): left.6 → right.7, left.9 → right.3
- Returned but not counted (7): left.1 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.7

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.982 | TP |
| left.2 → right.2 | 0.982 | TP |

- True positives (2): left.0 → right.1, left.2 → right.2
- False positives (0): none
- False negatives (2): left.6 → right.7, left.9 → right.3
- Returned but not counted (0): none


## Case 45: Event_idate2029.com × Hotel_trivago.com.ph

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 224.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.12 | negative |
| left.9 → right.4 | negative |
| left.9 → right.11 | negative |
| left.9 → right.12 | negative |
| left.13 → right.6 | negative |
| left.13 → right.10 | negative |
| left.13 → right.12 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__Hotel_trivago.com.ph
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - right.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - right.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - right.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - right.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - right.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - right.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - right.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - right.8 (text)  samples: 10.0
  - right.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - right.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - right.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - right.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - right.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.13 → right.12 | TP |

- True positives (1): left.13 → right.12
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.1 | not counted |
| left.2 → right.3 | not counted |
| left.14 → right.9 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.12
- Returned but not counted (3): left.1 → right.1, left.2 → right.3, left.14 → right.9

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.12
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.8 | 0.129 | not counted |
| left.1 → right.1 | 0.288 | not counted |
| left.5 → right.11 | 0.031 | not counted |
| left.6 → right.3 | 0.268 | not counted |
| left.8 → right.13 | 0.095 | not counted |
| left.12 → right.0 | 0.059 | not counted |
| left.13 → right.12 | 0.297 | TP |
| left.14 → right.9 | 0.133 | not counted |

- True positives (1): left.13 → right.12
- False positives (0): none
- False negatives (0): none
- Returned but not counted (7): left.0 → right.8, left.1 → right.1, left.5 → right.11, left.6 → right.3, left.8 → right.13, left.12 → right.0, left.14 → right.9

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.511 | not counted |
| left.1 → right.1 | 0.644 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.503 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.534 | not counted |
| left.13 → right.13 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.12
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.8 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.1 | 0.766 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.12 | 0.766 | not counted |
| left.12 → right.13 | 0.766 | not counted |
| left.14 → right.11 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.12
- Returned but not counted (12): left.0 → right.0, left.1 → right.8, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.1, left.9 → right.9, left.10 → right.10, left.11 → right.12, left.12 → right.13, left.14 → right.11

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 | 0.125 | not counted |
| left.4 → right.7 | 0.009 | not counted |
| left.5 → right.13 | 0.008 | not counted |
| left.6 → right.1 | 0.111 | not counted |
| left.7 → right.2 | 0.042 | not counted |
| left.8 → right.4 | 0.030 | not counted |
| left.13 → right.12 | 0.138 | TP |
| left.14 → right.8 | 1.000 | not counted |
| left.15 → right.9 | 0.010 | not counted |

- True positives (1): left.13 → right.12
- False positives (0): none
- False negatives (0): none
- Returned but not counted (8): left.3 → right.3, left.4 → right.7, left.5 → right.13, left.6 → right.1, left.7 → right.2, left.8 → right.4, left.14 → right.8, left.15 → right.9


## Case 46: Event_idate2029.com × LocalBusiness_bricklayersnearme.com.au

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 336.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.11 | negative |
| left.3 → right.14 | negative |
| left.6 → right.7 | negative |
| left.9 → right.11 | negative |
| left.13 → right.0 | negative |
| left.13 → right.11 | positive |
| left.13 → right.12 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__LocalBusiness_bricklayersnearme.com.au
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Bricklayers Near Me
  - right.1 (text)  samples: 1300 032 861
  - right.2 (text)  samples: $$$
  - right.3 (number)  samples: 4217
  - right.4 (text)  samples: info@bricklayersnearme.com.au
  - right.5 (text)  samples: AU
  - right.6 (text)  samples: Benowa
  - right.7 (text)  samples: 89 Edinburgh Road
  - right.8 (number)  samples: 1
  - right.9 (number)  samples: 1
  - right.10 (number)  samples: 5
  - right.11 (number)  samples: 5
  - right.12 (number)  samples: 5
  - right.13 (text)  samples: QLD
  - right.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - right.15 (text)  samples: 09:30
  - right.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - right.17 (text)  samples: 17:00
  - right.18 (text)  samples: customer service
  - right.19 (text)  samples: AU Australia
  - right.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.13 → right.10 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (1): left.13 → right.10

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.064 | not counted |
| left.1 → right.15 | 0.174 | not counted |
| left.5 → right.14 | 0.087 | not counted |
| left.6 → right.17 | 0.247 | not counted |
| left.12 → right.8 | 0.256 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (5): left.0 → right.4, left.1 → right.15, left.5 → right.14, left.6 → right.17, left.12 → right.8

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.3 → right.1 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.2 | 0.766 | not counted |
| left.9 → right.6 | 0.766 | not counted |
| left.10 → right.13 | 0.766 | not counted |
| left.11 → right.15 | 0.766 | not counted |
| left.12 → right.18 | 0.766 | not counted |
| left.13 → right.16 | 0.766 | not counted |
| left.14 → right.19 | 0.766 | not counted |
| left.15 → right.10 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (13): left.0 → right.0, left.3 → right.1, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.2, left.9 → right.6, left.10 → right.13, left.11 → right.15, left.12 → right.18, left.13 → right.16, left.14 → right.19, left.15 → right.10

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.6 → right.17 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.13 → right.11
- Returned but not counted (1): left.6 → right.17


## Case 47: Event_idate2029.com × LocalBusiness_seedtechnologies.com

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 288.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.12 | negative |
| left.0 → right.15 | negative |
| left.5 → right.16 | negative |
| left.6 → right.7 | negative |
| left.9 → right.12 | negative |
| left.9 → right.15 | negative |
| left.12 → right.3 | negative |
| left.13 → right.1 | negative |
| left.13 → right.10 | negative |
| left.13 → right.15 | positive |
| left.14 → right.0 | negative |
| left.14 → right.2 | negative |
| left.14 → right.12 | positive |
| left.15 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__LocalBusiness_seedtechnologies.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Seed Technologies
  - right.1 (text)  samples: (918) 742-0028
  - right.2 (text)  samples: 395 - 8000
  - right.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - right.4 (text)  samples: sales@seedtechnologies.com
  - right.5 (text)  samples: Check, Credit Card
  - right.6 (text)  samples: US
  - right.7 (text)  samples: US Dollars
  - right.8 (text)  samples: OK
  - right.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - right.10 (number)  samples: 74105
  - right.11 (text)  samples: Tulsa
  - right.12 (number)  samples: 13
  - right.13 (number)  samples: -95.964217
  - right.14 (number)  samples: 36.089208
  - right.15 (number)  samples: 5
  - right.16 (text)  samples: customer support
  - right.17 (text)  samples: Seed Technologies Service Area
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.3 → right.0 | not counted |
| left.10 → right.7 | not counted |
| left.12 → right.9 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (3): left.3 → right.0, left.10 → right.7, left.12 → right.9

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.6 | 0.497 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (1): left.7 → right.6

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.648 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (16): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.11 | 0.766 | not counted |
| left.12 → right.16 | 0.766 | not counted |
| left.14 → right.17 | 0.766 | not counted |
| left.15 → right.15 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (11): left.0 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.11, left.12 → right.16, left.14 → right.17, left.15 → right.15

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.13 → right.15, left.14 → right.12
- Returned but not counted (0): none


## Case 48: Event_idate2029.com × Movie_bollywoodmdb.com

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 240.
- Labeled candidates: 21, of which 3 are positives and 18 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.3 | negative |
| left.0 → right.8 | negative |
| left.4 → right.0 | negative |
| left.4 → right.7 | positive |
| left.4 → right.8 | negative |
| left.4 → right.9 | negative |
| left.4 → right.14 | negative |
| left.5 → right.7 | negative |
| left.5 → right.11 | negative |
| left.6 → right.0 | negative |
| left.6 → right.4 | negative |
| left.7 → right.3 | positive |
| left.7 → right.7 | negative |
| left.7 → right.14 | negative |
| left.9 → right.5 | negative |
| left.9 → right.8 | negative |
| left.10 → right.3 | negative |
| left.10 → right.7 | negative |
| left.13 → right.6 | negative |
| left.13 → right.8 | positive |
| left.13 → right.10 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__Movie_bollywoodmdb.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - right.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - right.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - right.3 (text)  samples: Hindi
  - right.4 (text)  samples: India
  - right.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - right.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - right.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - right.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - right.9 (text)  samples: 1.0
  - right.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - right.11 (text)  samples: 5.0
  - right.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - right.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - right.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.13 → right.8 | TP |

- True positives (1): left.13 → right.8
- False positives (0): none
- False negatives (2): left.4 → right.7, left.7 → right.3
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.1 | not counted |
| left.2 → right.5 | not counted |
| left.4 → right.7 | TP |
| left.7 → right.3 | TP |
| left.13 → right.8 | TP |

- True positives (3): left.4 → right.7, left.7 → right.3, left.13 → right.8
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.1 → right.1, left.2 → right.5

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.7 |  | FP |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (3): left.4 → right.7, left.7 → right.3, left.13 → right.8
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | FP |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (3): left.4 → right.7, left.7 → right.3, left.13 → right.8
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.5 | 0.108 | not counted |
| left.2 → right.2 | 0.150 | not counted |
| left.3 → right.12 | 0.158 | not counted |
| left.5 → right.7 | 0.078 | FP |
| left.11 → right.1 | 0.178 | not counted |
| left.12 → right.9 | 0.260 | not counted |
| left.13 → right.8 | 0.365 | TP |
| left.14 → right.11 | 0.292 | not counted |

- True positives (1): left.13 → right.8
- False positives (1): left.5 → right.7
- False negatives (2): left.4 → right.7, left.7 → right.3
- Returned but not counted (6): left.1 → right.5, left.2 → right.2, left.3 → right.12, left.11 → right.1, left.12 → right.9, left.14 → right.11

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.501 | not counted |
| left.1 → right.1 | 0.564 | not counted |
| left.2 → right.2 | 0.575 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.521 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | FP |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (3): left.4 → right.7, left.7 → right.3, left.13 → right.8
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | FP |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.12 → right.12 | 0.866 | not counted |
| left.14 → right.14 | 0.866 | not counted |

- True positives (0): none
- False positives (1): left.7 → right.7
- False negatives (3): left.4 → right.7, left.7 → right.3, left.13 → right.8
- Returned but not counted (10): left.0 → right.0, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.12 → right.12, left.14 → right.14

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.2 | 0.023 | not counted |
| left.2 → right.5 | 0.025 | not counted |
| left.3 → right.3 | 0.333 | not counted |
| left.4 → right.7 | 0.022 | TP |
| left.5 → right.14 | 0.014 | not counted |
| left.6 → right.4 | 0.333 | FP |
| left.7 → right.9 | 0.333 | not counted |
| left.8 → right.11 | 0.333 | not counted |
| left.11 → right.1 | 0.078 | not counted |
| left.13 → right.8 | 0.043 | TP |
| left.14 → right.10 | 0.115 | not counted |

- True positives (2): left.4 → right.7, left.13 → right.8
- False positives (1): left.6 → right.4
- False negatives (1): left.7 → right.3
- Returned but not counted (8): left.1 → right.2, left.2 → right.5, left.3 → right.3, left.5 → right.14, left.7 → right.9, left.8 → right.11, left.11 → right.1, left.14 → right.10


## Case 49: Event_idate2029.com × MusicAlbum_epitaph.com

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 96.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.4 | negative |
| left.2 → right.4 | negative |
| left.4 → right.0 | negative |
| left.4 → right.3 | negative |
| left.4 → right.4 | positive |
| left.8 → right.1 | negative |
| left.10 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__MusicAlbum_epitaph.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - right.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - right.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - right.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - right.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - right.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.2 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (1): left.1 → right.2

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.4 |  | TP |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | TP |
| left.5 → right.5 |  | not counted |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.2 | 0.090 | not counted |
| left.7 → right.1 | 0.010 | not counted |
| left.9 → right.3 | 0.024 | not counted |
| left.14 → right.0 | 0.228 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (4): left.0 → right.2, left.7 → right.1, left.9 → right.3, left.14 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.519 | not counted |
| left.1 → right.1 | 0.501 | not counted |
| left.2 → right.2 | 0.520 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | TP |
| left.5 → right.5 | 0.500 | not counted |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.800 | not counted |
| left.1 → right.0 | 0.800 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | TP |
| left.5 → right.5 | 0.900 | not counted |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (5): left.0 → right.1, left.1 → right.0, left.2 → right.2, left.3 → right.3, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.4 | 0.004 | not counted |
| left.13 → right.5 | 0.011 | not counted |
| left.14 → right.0 | 0.136 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (3): left.3 → right.4, left.13 → right.5, left.14 → right.0


## Case 50: Event_idate2029.com × MusicAlbum_linga.org

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_linga.org_September2020_CPA.json.gz` — 24 rows, 6 columns, 24 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 96.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.5 | negative |
| left.4 → right.0 | negative |
| left.4 → right.3 | negative |
| left.4 → right.5 | positive |
| left.6 → right.4 | negative |
| left.10 → right.2 | negative |
| left.10 → right.5 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__MusicAlbum_linga.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Selections, Glory, ancient gates, Christmas Hymns, Amazing Grace
  - right.1 (number)  samples: 9, 10, 13, 18, 19
  - right.2 (text)  samples: Walk the world All Creation Sing Remain You Rescue love like rain Great things H, Higer higher One thing The Risen Son Confidence God Is So Good Jehovah Follow me, King Give Us Peace temple meditation David's Tent Remove the Veil Ancient Gates , Good King Wenceslas Joy to the World Sleigh Ride What Child Is This Away in a Ma, His Name Will Shine How I Got Over I Wish By Your Side Jesus Into my soul When I
  - right.3 (text)  samples: https://tranem.linga.org/320/music-album, https://tranem.linga.org/344/music-album, https://tranem.linga.org/233/music-album, https://tranem.linga.org/298/music-album, https://tranem.linga.org/351/music-album
  - right.4 (text)  samples: Christmas Collection, Praise & Worship, Hillsongs, Barnabasfund, Bill Drake
  - right.5 (text)  samples: PT04M15S PT04M19S PT04M54S PT03M53S PT06M49S PT04M17S PT03M51S PT04M45S PT05M25S, PT184MS PT248MS PT182MS PT241MS PT185MS PT243MS PT129MS PT184MS PT123MS PT249MS, PT06M07S PT04M49S PT02M50S PT06M34S PT04M31S PT06M44S PT04M55S PT05M58S PT07M34S, PT02M57S PT02M10S PT02M34S PT02M56S PT02M58S PT03M41S PT02M11S PT03M14S PT03M31S, PT244MS PT246MS PT120MS PT188MS PT180MS PT183MS PT182MS PT121MS PT189MS PT122MS
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.2 | 0.045 | not counted |
| left.9 → right.3 | 0.106 | not counted |
| left.13 → right.1 | 0.361 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (3): left.7 → right.2, left.9 → right.3, left.13 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.7 → right.2 | 0.800 | not counted |
| left.15 → right.1 | 0.700 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (6): left.0 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.2, left.15 → right.1

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.4 | 0.111 | not counted |
| left.6 → right.0 | 0.040 | not counted |
| left.15 → right.1 | 0.091 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.5
- Returned but not counted (3): left.3 → right.4, left.6 → right.0, left.15 → right.1


## Case 51: Event_idate2029.com × MusicRecording_fourfreshmen.com

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.2 → right.2 | negative |
| left.3 → right.3 | negative |
| left.4 → right.0 | negative |
| left.4 → right.1 | positive |
| left.4 → right.4 | negative |
| left.10 → right.1 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.1
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.1 | TP |

- True positives (1): left.4 → right.1
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.2 |  | FP |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (3): left.2 → right.2, left.3 → right.3, left.4 → right.4
- False negatives (1): left.4 → right.1
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | FP |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (3): left.2 → right.2, left.3 → right.3, left.4 → right.4
- False negatives (1): left.4 → right.1
- Returned but not counted (2): left.0 → right.0, left.1 → right.1

#### COMA, values only

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.1
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | FP |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | FP |

- True positives (0): none
- False positives (3): left.2 → right.2, left.3 → right.3, left.4 → right.4
- False negatives (1): left.4 → right.1
- Returned but not counted (2): left.0 → right.0, left.1 → right.1

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | FP |
| left.4 → right.1 | 0.800 | TP |
| left.5 → right.2 | 0.800 | not counted |
| left.15 → right.4 | 0.700 | not counted |

- True positives (1): left.4 → right.1
- False positives (1): left.3 → right.3
- False negatives (0): none
- Returned but not counted (3): left.0 → right.0, left.5 → right.2, left.15 → right.4

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.1
- Returned but not counted (0): none


## Case 52: Event_idate2029.com × Product_danvilleflorist.org

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/Product_danvilleflorist.org_September2020_CPA.json.gz` — 85 rows, 5 columns, 85 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.3 | negative |
| left.4 → right.1 | negative |
| left.7 → right.4 | negative |
| left.9 → right.2 | negative |
| left.9 → right.3 | positive |
| left.9 → right.4 | negative |
| left.10 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__Product_danvilleflorist.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Enduring Love Wreath, Unstoppable Romance, Romance Medley, Peace Lily Plant, Cupid's Arrow
  - right.1 (text)  samples: Sympathy and Funeral, Roses Red Birthday for Her Premium Collection Anniversary Love and Romance Valen, Birthday for Her Anniversary Purple Love and Romance Valentine's Day, Green Plants Sympathy and Funeral Business Gifting Lilies Blooming Plants, Pink Valentine's Day Anniversary Love and Romance
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock, OutOfStock
  - right.4 (text)  samples: UFN1188, UFN0991, UFN1861S, UFN1606, UFN1138S
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (1): left.0 → right.1

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.005 | not counted |
| left.9 → right.2 | 0.261 | FP |
| left.12 → right.0 | 0.014 | not counted |

- True positives (0): none
- False positives (1): left.9 → right.2
- False negatives (1): left.9 → right.3
- Returned but not counted (2): left.0 → right.1, left.12 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.1 | 0.800 | not counted |
| left.7 → right.2 | 0.800 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (5): left.0 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.1, left.7 → right.2

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (0): none


## Case 53: Event_idate2029.com × Product_flowers-idaho.com

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/Product_flowers-idaho.com_September2020_CPA.json.gz` — 333 rows, 5 columns, 333 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 80.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.3 → right.2 | negative |
| left.3 → right.3 | negative |
| left.9 → right.2 | negative |
| left.9 → right.3 | positive |
| left.9 → right.4 | negative |
| left.10 → right.3 | negative |
| left.15 → right.1 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__Product_flowers-idaho.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Shake Things Up Cocktail Basket, Bistro Chic, Catch Your Heart, Winter Harmony, Exotic Rose Orchid Vase
  - right.1 (text)  samples: UFN1516, UFN1113, UFN1137, UFN1826, UFN1351
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock
  - right.4 (text)  samples: Gift Baskets Birthday Gift Baskets, Any Occasion Spring Birthday Admin's Week I'm Sorry Flowers, Roses Valentine's Day Birthday Love and Romance, Christmas Winter Hanukkah, Roses Anniversary Orchids Love and Romance Valentine's Day I'm Sorry Flowers
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | FP |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (1): left.9 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (1): left.9 → right.3
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.006 | not counted |
| left.9 → right.2 | 0.205 | FP |

- True positives (0): none
- False positives (1): left.9 → right.2
- False negatives (1): left.9 → right.3
- Returned but not counted (1): left.0 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.503 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (1): left.9 → right.3
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | FP |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.1 | 0.800 | not counted |
| left.7 → right.2 | 0.800 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (1): left.9 → right.3
- Returned but not counted (4): left.0 → right.0, left.4 → right.4, left.5 → right.1, left.7 → right.2

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.3
- Returned but not counted (0): none


## Case 54: Event_idate2029.com × Recipe_contentednesscooking.com

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 448.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.3 → right.15 | negative |
| left.7 → right.25 | negative |
| left.8 → right.14 | negative |
| left.13 → right.14 | negative |
| left.14 → right.2 | negative |
| left.14 → right.14 | positive |
| left.14 → right.18 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.13 → right.13 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.14
- Returned but not counted (1): left.13 → right.13

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.13 → right.13 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.14
- Returned but not counted (1): left.13 → right.13

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.14 → right.14 |  | TP |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | TP |
| left.15 → right.15 |  | not counted |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (0): none
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.15 → right.15

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.2 | 0.088 | not counted |
| left.12 → right.10 | 0.063 | not counted |
| left.13 → right.13 | 0.431 | not counted |
| left.14 → right.14 | 0.241 | TP |
| left.15 → right.20 | 0.168 | not counted |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.0 → right.2, left.12 → right.10, left.13 → right.13, left.15 → right.20

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.503 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.502 | not counted |
| left.13 → right.13 | 0.715 | not counted |
| left.14 → right.14 | 0.620 | TP |
| left.15 → right.15 | 0.500 | not counted |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (0): none
- Returned but not counted (15): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.15 → right.15

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.14 | 0.766 | not counted |
| left.12 → right.12 | 0.866 | not counted |
| left.13 → right.13 | 0.866 | not counted |
| left.14 → right.15 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.14 → right.14
- Returned but not counted (13): left.0 → right.0, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.14, left.12 → right.12, left.13 → right.13, left.14 → right.15

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.7 | 0.031 | not counted |
| left.4 → right.6 | 0.016 | not counted |
| left.5 → right.8 | 0.011 | not counted |
| left.6 → right.17 | 0.043 | not counted |
| left.7 → right.9 | 0.043 | not counted |
| left.8 → right.11 | 0.333 | not counted |
| left.13 → right.13 | 0.857 | not counted |
| left.14 → right.14 | 0.231 | TP |
| left.15 → right.1 | 0.091 | not counted |

- True positives (1): left.14 → right.14
- False positives (0): none
- False negatives (0): none
- Returned but not counted (8): left.3 → right.7, left.4 → right.6, left.5 → right.8, left.6 → right.17, left.7 → right.9, left.8 → right.11, left.13 → right.13, left.15 → right.1


## Case 55: Event_idate2029.com × SportsEvent_footballzz.co.uk

- Left file: `test/tables/Event_idate2029.com_September2020_CPA.json.gz` — 25 rows, 16 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/SportsEvent_footballzz.co.uk_September2020_CPA.json.gz` — 122 rows, 9 columns, 122 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 144.
- Labeled candidates: 27, of which 4 are positives and 23 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.0 → right.3 | negative |
| left.1 → right.1 | positive |
| left.1 → right.2 | negative |
| left.1 → right.3 | negative |
| left.1 → right.8 | negative |
| left.2 → right.1 | negative |
| left.2 → right.2 | positive |
| left.2 → right.8 | negative |
| left.3 → right.7 | negative |
| left.5 → right.0 | negative |
| left.5 → right.8 | negative |
| left.8 → right.0 | negative |
| left.8 → right.7 | positive |
| left.8 → right.8 | negative |
| left.9 → right.3 | negative |
| left.10 → right.1 | negative |
| left.10 → right.2 | negative |
| left.10 → right.7 | negative |
| left.11 → right.6 | negative |
| left.12 → right.2 | negative |
| left.12 → right.3 | positive |
| left.12 → right.5 | negative |
| left.12 → right.8 | negative |
| left.14 → right.2 | negative |
| left.15 → right.3 | negative |
| left.15 → right.8 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Event_idate2029.com__SportsEvent_footballzz.co.uk
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: INTERNET DATING AND DATING INDUSTRY CONFERENCE: To Be Announced May 20-22, 2021 , Register 1 pass for the May 24-25, 2018 Internet Dating Conference in Odessa, SPEAKERS: June 8 - 10, 2016 Los Angeles ONLINE DATING AND DATING INDUSTRY CONFER, AFFILIATE MARKETING FOR MOBILE DATING, FINAL PANEL DEBATE
  - left.1 (text)  samples: 2021-05-21T07:00:00, 2021-05-22T11:00, 2021-05-22T15:30
  - left.2 (text)  samples: 2021-05-22T17:00:00, 2021-05-22T12:00, 2021-05-22T17:00, 2021-05-22T16:30
  - left.3 (text)  samples: I.B.C. LTD.
  - left.4 (text)  samples: P0Y0M2DT0H0M0S, P0Y0M3DT0H0M0S
  - left.5 (text)  samples: 25-84, 20-83, 21-91, 25-91, 21-87
  - left.6 (text)  samples: T07:00
  - left.7 (text)  samples: en-US
  - left.8 (text)  samples: Internet Dating Conference
  - left.9 (text)  samples: http://schema.org/LimitedAvailability
  - left.10 (text)  samples: EURO
  - left.11 (text)  samples: 1970-01-01T12:00:00
  - left.12 (text)  samples: To Be Announced, Bristol Hotel, The Sportsmen's Lodge Events Center, Waterfall Room, Greenwich Room
  - left.13 (text)  samples: 4.7
  - left.14 (text)  samples: 1500.0
  - left.15 (number)  samples: 280

TARGET
Schema right
Table right
  - right.0 (text)  samples: Blue Eagles Res. vs. Cumberland United Res. Blue Eagles Res. - Cumberland United, R / L ttir U19 - Thr ttur / SR U19 II R / L ttir U19 vs. Thr ttur / SR U19 II, Al Rabta Kosti vs. Hay Al Wadi Al Rabta Kosti - Hay Al Wadi, LA Galaxy II vs. Orange County SC LA Galaxy II - Orange County SC, B36 (w) vs. F / V kingur / B68 (w) B36 (w) - F / V kingur / B68 (w)
  - right.1 (text)  samples: 2020-10-01T08:30:00, 2020-10-01T20:00:00, 2020-10-01T17:00:00, 2020-10-01T02:00:00, 2020-09-29T21:00:00
  - right.2 (text)  samples: 2020-10-01T10:30:00, 2020-10-01T22:00:00, 2020-10-01T19:00:00, 2020-10-01T04:00:00, 2020-09-29T23:00:00
  - right.3 (text)  samples: Australia, Iceland, Sudan, USA, Faroe Islands
  - right.4 (text)  samples: http://footballzz.co.uk/css/img/fb_img.jpg
  - right.5 (text)  samples: Blue Eagles Res., R / L ttir U19, Al Rabta Kosti, LA Galaxy II, B36 (w)
  - right.6 (text)  samples: primary
  - right.7 (text)  samples: Blue Eagles Res. Cumberland United Res., R / L ttir U19 Thr ttur / SR U19 II, Hay Al Wadi Al Rabta Kosti, Orange County SC LA Galaxy II, B36 (w) F / V kingur / B68 (w)
  - right.8 (text)  samples: Cumberland United Res., Thr ttur / SR U19 II, Hay Al Wadi, Orange County SC, F / V kingur / B68 (w)
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.1 | TP |
| left.2 → right.2 | TP |
| left.8 → right.0 | FP |

- True positives (2): left.1 → right.1, left.2 → right.2
- False positives (1): left.8 → right.0
- False negatives (2): left.8 → right.7, left.12 → right.3
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.1 | TP |
| left.2 → right.2 | TP |

- True positives (2): left.1 → right.1, left.2 → right.2
- False positives (0): none
- False negatives (2): left.8 → right.7, left.12 → right.3
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 |  | TP |
| left.2 → right.2 |  | TP |
| left.8 → right.8 |  | FP |

- True positives (2): left.1 → right.1, left.2 → right.2
- False positives (1): left.8 → right.8
- False negatives (2): left.8 → right.7, left.12 → right.3
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | TP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | FP |

- True positives (2): left.1 → right.1, left.2 → right.2
- False positives (1): left.8 → right.8
- False negatives (2): left.8 → right.7, left.12 → right.3
- Returned but not counted (6): left.0 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.2 | 0.117 | FP |
| left.2 → right.1 | 0.124 | FP |
| left.9 → right.4 | 0.096 | not counted |
| left.12 → right.5 | 0.027 | FP |

- True positives (0): none
- False positives (3): left.1 → right.2, left.2 → right.1, left.12 → right.5
- False negatives (4): left.1 → right.1, left.2 → right.2, left.8 → right.7, left.12 → right.3
- Returned but not counted (1): left.9 → right.4

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.501 | not counted |
| left.1 → right.1 | 0.558 | TP |
| left.2 → right.2 | 0.561 | TP |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | FP |

- True positives (2): left.1 → right.1, left.2 → right.2
- False positives (1): left.8 → right.8
- False negatives (2): left.8 → right.7, left.12 → right.3
- Returned but not counted (6): left.0 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | TP |
| left.2 → right.2 | 0.866 | TP |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | FP |
| left.9 → right.6 | 0.766 | not counted |

- True positives (2): left.1 → right.1, left.2 → right.2
- False positives (1): left.8 → right.8
- False negatives (2): left.8 → right.7, left.12 → right.3
- Returned but not counted (6): left.0 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.9 → right.6

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.2 | 1.000 | FP |
| left.2 → right.1 | 0.982 | FP |
| left.12 → right.5 | 0.010 | FP |

- True positives (0): none
- False positives (3): left.1 → right.2, left.2 → right.1, left.12 → right.5
- False negatives (4): left.1 → right.1, left.2 → right.2, left.8 → right.7, left.12 → right.3
- Returned but not counted (0): none


## Case 56: Hotel_elounda.com × Hotel_trivago.com.ph

- Left file: `test/tables/Hotel_elounda.com_September2020_CPA.json.gz` — 54 rows, 7 columns, 54 rows passed to the classical matchers.
- Right file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 98.
- Labeled candidates: 25, of which 4 are positives and 21 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.11 | negative |
| left.1 → right.3 | negative |
| left.1 → right.4 | negative |
| left.2 → right.1 | negative |
| left.2 → right.3 | negative |
| left.2 → right.10 | negative |
| left.2 → right.11 | negative |
| left.3 → right.1 | negative |
| left.3 → right.3 | positive |
| left.3 → right.8 | negative |
| left.4 → right.5 | negative |
| left.4 → right.6 | negative |
| left.4 → right.9 | negative |
| left.4 → right.11 | positive |
| left.5 → right.0 | negative |
| left.5 → right.6 | negative |
| left.5 → right.9 | negative |
| left.5 → right.10 | positive |
| left.5 → right.11 | negative |
| left.5 → right.12 | negative |
| left.6 → right.1 | positive |
| left.6 → right.3 | negative |
| left.6 → right.8 | negative |
| left.6 → right.10 | negative |
| left.6 → right.11 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_elounda.com__Hotel_trivago.com.ph
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Lyttos Beach, Elounda Royal Marmin Bay Boutique and Art Hotel, Elounda Mare Hotel - Relais & Chateaux, Marina Hotel, Castro Hotel Superior
  - left.1 (text)  samples: Hersonissos 70014 , Crete, Greece, Elounda Lasithi, 720 53 Crete - Greece, Elounda, Crete, Anogia, Mulopotamos, Rethymno Crete 74051 GR, Kamari, 847 00
  - left.2 (text)  samples: +30-2810-300-330
  - left.3 (text)  samples: 14:00:00, 12:00:00
  - left.4 (number)  samples: 35.335164, 35.281849, 35.245792, 35.291055, 36.377413
  - left.5 (number)  samples: 25.352307, 25.723701, 25.730691, 24.88093, 25.479973
  - left.6 (text)  samples: 12:00:00, 10:00:00, 11:00:00

TARGET
Schema right
Table right
  - right.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - right.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - right.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - right.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - right.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - right.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - right.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - right.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - right.8 (text)  samples: 10.0
  - right.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - right.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - right.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - right.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - right.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.3 → right.3 | TP |
| left.4 → right.11 | TP |
| left.5 → right.10 | TP |
| left.6 → right.1 | TP |

- True positives (4): left.3 → right.3, left.4 → right.11, left.5 → right.10, left.6 → right.1
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.5 | not counted |
| left.3 → right.1 | FP |
| left.4 → right.10 | not counted |
| left.5 → right.11 | FP |
| left.6 → right.3 | FP |

- True positives (0): none
- False positives (3): left.3 → right.1, left.5 → right.11, left.6 → right.3
- False negatives (4): left.3 → right.3, left.4 → right.11, left.5 → right.10, left.6 → right.1
- Returned but not counted (3): left.0 → right.0, left.1 → right.5, left.4 → right.10

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | TP |

- True positives (1): left.3 → right.3
- False positives (0): none
- False negatives (3): left.4 → right.11, left.5 → right.10, left.6 → right.1
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | TP |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |

- True positives (1): left.3 → right.3
- False positives (0): none
- False negatives (3): left.4 → right.11, left.5 → right.10, left.6 → right.1
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.086 | not counted |
| left.3 → right.3 | 0.801 | TP |
| left.4 → right.11 | 0.081 | TP |
| left.5 → right.9 | 0.082 | FP |
| left.6 → right.1 | 0.981 | TP |

- True positives (3): left.3 → right.3, left.4 → right.11, left.6 → right.1
- False positives (1): left.5 → right.9
- False negatives (1): left.5 → right.10
- Returned but not counted (1): left.0 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.543 | not counted |
| left.1 → right.1 | 0.543 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.900 | TP |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.516 | not counted |
| left.6 → right.6 | 0.500 | not counted |

- True positives (1): left.3 → right.3
- False positives (0): none
- False negatives (3): left.4 → right.11, left.5 → right.10, left.6 → right.1
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.8 | 0.766 | FP |

- True positives (0): none
- False positives (1): left.3 → right.8
- False negatives (4): left.3 → right.3, left.4 → right.11, left.5 → right.10, left.6 → right.1
- Returned but not counted (3): left.0 → right.0, left.1 → right.1, left.2 → right.2

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.009 | not counted |
| left.1 → right.8 | 0.020 | not counted |
| left.3 → right.3 | 0.857 | TP |
| left.4 → right.10 | 0.009 | not counted |
| left.5 → right.11 | 0.043 | FP |
| left.6 → right.1 | 0.875 | TP |

- True positives (2): left.3 → right.3, left.6 → right.1
- False positives (1): left.5 → right.11
- False negatives (2): left.4 → right.11, left.5 → right.10
- Returned but not counted (3): left.0 → right.0, left.1 → right.8, left.4 → right.10


## Case 57: Hotel_elounda.com × LocalBusiness_bricklayersnearme.com.au

- Left file: `test/tables/Hotel_elounda.com_September2020_CPA.json.gz` — 54 rows, 7 columns, 54 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 147.
- Labeled candidates: 19, of which 3 are positives and 16 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.0 → right.14 | negative |
| left.0 → right.16 | negative |
| left.1 → right.7 | negative |
| left.2 → right.1 | positive |
| left.2 → right.11 | negative |
| left.2 → right.14 | negative |
| left.2 → right.15 | negative |
| left.2 → right.16 | negative |
| left.2 → right.20 | negative |
| left.4 → right.1 | negative |
| left.4 → right.7 | negative |
| left.4 → right.10 | negative |
| left.4 → right.14 | positive |
| left.4 → right.20 | negative |
| left.5 → right.8 | negative |
| left.5 → right.10 | negative |
| left.5 → right.14 | negative |
| left.5 → right.20 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_elounda.com__LocalBusiness_bricklayersnearme.com.au
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Lyttos Beach, Elounda Royal Marmin Bay Boutique and Art Hotel, Elounda Mare Hotel - Relais & Chateaux, Marina Hotel, Castro Hotel Superior
  - left.1 (text)  samples: Hersonissos 70014 , Crete, Greece, Elounda Lasithi, 720 53 Crete - Greece, Elounda, Crete, Anogia, Mulopotamos, Rethymno Crete 74051 GR, Kamari, 847 00
  - left.2 (text)  samples: +30-2810-300-330
  - left.3 (text)  samples: 14:00:00, 12:00:00
  - left.4 (number)  samples: 35.335164, 35.281849, 35.245792, 35.291055, 36.377413
  - left.5 (number)  samples: 25.352307, 25.723701, 25.730691, 24.88093, 25.479973
  - left.6 (text)  samples: 12:00:00, 10:00:00, 11:00:00

TARGET
Schema right
Table right
  - right.0 (text)  samples: Bricklayers Near Me
  - right.1 (text)  samples: 1300 032 861
  - right.2 (text)  samples: $$$
  - right.3 (number)  samples: 4217
  - right.4 (text)  samples: info@bricklayersnearme.com.au
  - right.5 (text)  samples: AU
  - right.6 (text)  samples: Benowa
  - right.7 (text)  samples: 89 Edinburgh Road
  - right.8 (number)  samples: 1
  - right.9 (number)  samples: 1
  - right.10 (number)  samples: 5
  - right.11 (number)  samples: 5
  - right.12 (number)  samples: 5
  - right.13 (text)  samples: QLD
  - right.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - right.15 (text)  samples: 09:30
  - right.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - right.17 (text)  samples: 17:00
  - right.18 (text)  samples: customer service
  - right.19 (text)  samples: AU Australia
  - right.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.2 → right.1 | TP |
| left.4 → right.14 | TP |
| left.5 → right.20 | TP |

- True positives (3): left.2 → right.1, left.4 → right.14, left.5 → right.20
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.20
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.20
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.20
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.15 | 0.253 | FP |
| left.3 → right.17 | 0.333 | not counted |
| left.5 → right.14 | 0.156 | FP |

- True positives (0): none
- False positives (2): left.2 → right.15, left.5 → right.14
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.20
- Returned but not counted (1): left.3 → right.17

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.20
- Returned but not counted (7): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.15 | 0.700 | not counted |
| left.4 → right.14 | 0.700 | TP |
| left.5 → right.20 | 0.700 | TP |
| left.6 → right.16 | 0.700 | not counted |

- True positives (2): left.4 → right.14, left.5 → right.20
- False positives (0): none
- False negatives (1): left.2 → right.1
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.15, left.6 → right.16

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.14 | 0.023 | TP |

- True positives (1): left.4 → right.14
- False positives (0): none
- False negatives (2): left.2 → right.1, left.5 → right.20
- Returned but not counted (0): none


## Case 58: Hotel_elounda.com × LocalBusiness_seedtechnologies.com

- Left file: `test/tables/Hotel_elounda.com_September2020_CPA.json.gz` — 54 rows, 7 columns, 54 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 126.
- Labeled candidates: 21, of which 3 are positives and 18 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.13 | negative |
| left.0 → right.14 | negative |
| left.1 → right.1 | negative |
| left.2 → right.0 | negative |
| left.2 → right.1 | positive |
| left.2 → right.3 | negative |
| left.2 → right.14 | negative |
| left.2 → right.15 | negative |
| left.3 → right.1 | negative |
| left.3 → right.4 | negative |
| left.3 → right.13 | negative |
| left.3 → right.14 | negative |
| left.4 → right.0 | negative |
| left.4 → right.1 | negative |
| left.4 → right.2 | negative |
| left.4 → right.14 | positive |
| left.5 → right.0 | negative |
| left.5 → right.2 | negative |
| left.5 → right.11 | negative |
| left.5 → right.13 | positive |
| left.6 → right.9 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_elounda.com__LocalBusiness_seedtechnologies.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Lyttos Beach, Elounda Royal Marmin Bay Boutique and Art Hotel, Elounda Mare Hotel - Relais & Chateaux, Marina Hotel, Castro Hotel Superior
  - left.1 (text)  samples: Hersonissos 70014 , Crete, Greece, Elounda Lasithi, 720 53 Crete - Greece, Elounda, Crete, Anogia, Mulopotamos, Rethymno Crete 74051 GR, Kamari, 847 00
  - left.2 (text)  samples: +30-2810-300-330
  - left.3 (text)  samples: 14:00:00, 12:00:00
  - left.4 (number)  samples: 35.335164, 35.281849, 35.245792, 35.291055, 36.377413
  - left.5 (number)  samples: 25.352307, 25.723701, 25.730691, 24.88093, 25.479973
  - left.6 (text)  samples: 12:00:00, 10:00:00, 11:00:00

TARGET
Schema right
Table right
  - right.0 (text)  samples: Seed Technologies
  - right.1 (text)  samples: (918) 742-0028
  - right.2 (text)  samples: 395 - 8000
  - right.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - right.4 (text)  samples: sales@seedtechnologies.com
  - right.5 (text)  samples: Check, Credit Card
  - right.6 (text)  samples: US
  - right.7 (text)  samples: US Dollars
  - right.8 (text)  samples: OK
  - right.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - right.10 (number)  samples: 74105
  - right.11 (text)  samples: Tulsa
  - right.12 (number)  samples: 13
  - right.13 (number)  samples: -95.964217
  - right.14 (number)  samples: 36.089208
  - right.15 (number)  samples: 5
  - right.16 (text)  samples: customer support
  - right.17 (text)  samples: Seed Technologies Service Area
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.9 | not counted |
| left.2 → right.1 | TP |
| left.4 → right.14 | TP |
| left.5 → right.13 | TP |

- True positives (3): left.2 → right.1, left.4 → right.14, left.5 → right.13
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.0 → right.0, left.1 → right.9

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.2 → right.1 | TP |
| left.3 → right.3 | not counted |
| left.4 → right.14 | TP |
| left.5 → right.13 | TP |

- True positives (3): left.2 → right.1, left.4 → right.14, left.5 → right.13
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.0 → right.0, left.3 → right.3

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 |  | FP |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | FP |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.13
- Returned but not counted (6): left.0 → right.0, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.9 | 0.055 | not counted |
| left.4 → right.14 | 0.128 | TP |

- True positives (1): left.4 → right.14
- False positives (0): none
- False negatives (2): left.2 → right.1, left.5 → right.13
- Returned but not counted (1): left.0 → right.9

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | FP |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.13
- Returned but not counted (6): left.0 → right.0, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | FP |
| left.2 → right.2 | 0.900 | not counted |
| left.4 → right.13 | 0.700 | not counted |
| left.5 → right.14 | 0.700 | not counted |

- True positives (0): none
- False positives (1): left.1 → right.1
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.13
- Returned but not counted (4): left.0 → right.0, left.2 → right.2, left.4 → right.13, left.5 → right.14

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.2 → right.1, left.4 → right.14, left.5 → right.13
- Returned but not counted (0): none


## Case 59: Hotel_elounda.com × MusicAlbum_linga.org

- Left file: `test/tables/Hotel_elounda.com_September2020_CPA.json.gz` — 54 rows, 7 columns, 54 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_linga.org_September2020_CPA.json.gz` — 24 rows, 6 columns, 24 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 42.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.3 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | negative |
| left.3 → right.2 | negative |
| left.4 → right.0 | negative |
| left.5 → right.5 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_elounda.com__MusicAlbum_linga.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Lyttos Beach, Elounda Royal Marmin Bay Boutique and Art Hotel, Elounda Mare Hotel - Relais & Chateaux, Marina Hotel, Castro Hotel Superior
  - left.1 (text)  samples: Hersonissos 70014 , Crete, Greece, Elounda Lasithi, 720 53 Crete - Greece, Elounda, Crete, Anogia, Mulopotamos, Rethymno Crete 74051 GR, Kamari, 847 00
  - left.2 (text)  samples: +30-2810-300-330
  - left.3 (text)  samples: 14:00:00, 12:00:00
  - left.4 (number)  samples: 35.335164, 35.281849, 35.245792, 35.291055, 36.377413
  - left.5 (number)  samples: 25.352307, 25.723701, 25.730691, 24.88093, 25.479973
  - left.6 (text)  samples: 12:00:00, 10:00:00, 11:00:00

TARGET
Schema right
Table right
  - right.0 (text)  samples: Selections, Glory, ancient gates, Christmas Hymns, Amazing Grace
  - right.1 (number)  samples: 9, 10, 13, 18, 19
  - right.2 (text)  samples: Walk the world All Creation Sing Remain You Rescue love like rain Great things H, Higer higher One thing The Risen Son Confidence God Is So Good Jehovah Follow me, King Give Us Peace temple meditation David's Tent Remove the Veil Ancient Gates , Good King Wenceslas Joy to the World Sleigh Ride What Child Is This Away in a Ma, His Name Will Shine How I Got Over I Wish By Your Side Jesus Into my soul When I
  - right.3 (text)  samples: https://tranem.linga.org/320/music-album, https://tranem.linga.org/344/music-album, https://tranem.linga.org/233/music-album, https://tranem.linga.org/298/music-album, https://tranem.linga.org/351/music-album
  - right.4 (text)  samples: Christmas Collection, Praise & Worship, Hillsongs, Barnabasfund, Bill Drake
  - right.5 (text)  samples: PT04M15S PT04M19S PT04M54S PT03M53S PT06M49S PT04M17S PT03M51S PT04M45S PT05M25S, PT184MS PT248MS PT182MS PT241MS PT185MS PT243MS PT129MS PT184MS PT123MS PT249MS, PT06M07S PT04M49S PT02M50S PT06M34S PT04M31S PT06M44S PT04M55S PT05M58S PT07M34S, PT02M57S PT02M10S PT02M34S PT02M56S PT02M58S PT03M41S PT02M11S PT03M14S PT03M31S, PT244MS PT246MS PT120MS PT188MS PT180MS PT183MS PT182MS PT121MS PT189MS PT122MS
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.5 → right.5 |  | FP |

- True positives (1): left.0 → right.0
- False positives (1): left.5 → right.5
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | FP |

- True positives (1): left.0 → right.0
- False positives (1): left.5 → right.5
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.2 | 0.013 | not counted |
| left.2 → right.3 | 0.100 | not counted |
| left.6 → right.1 | 0.634 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (3): left.0 → right.2, left.2 → right.3, left.6 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.506 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | FP |

- True positives (1): left.0 → right.0
- False positives (1): left.5 → right.5
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.3 | 0.766 | not counted |
| left.2 → right.2 | 0.866 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.1 → right.3, left.2 → right.2

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.4 | 0.018 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (1): left.1 → right.4


## Case 60: Hotel_elounda.com × MusicRecording_fourfreshmen.com

- Left file: `test/tables/Hotel_elounda.com_September2020_CPA.json.gz` — 54 rows, 7 columns, 54 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 35.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.3 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | negative |
| left.4 → right.0 | negative |
| left.4 → right.4 | negative |
| left.6 → right.0 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_elounda.com__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Lyttos Beach, Elounda Royal Marmin Bay Boutique and Art Hotel, Elounda Mare Hotel - Relais & Chateaux, Marina Hotel, Castro Hotel Superior
  - left.1 (text)  samples: Hersonissos 70014 , Crete, Greece, Elounda Lasithi, 720 53 Crete - Greece, Elounda, Crete, Anogia, Mulopotamos, Rethymno Crete 74051 GR, Kamari, 847 00
  - left.2 (text)  samples: +30-2810-300-330
  - left.3 (text)  samples: 14:00:00, 12:00:00
  - left.4 (number)  samples: 35.335164, 35.281849, 35.245792, 35.291055, 36.377413
  - left.5 (number)  samples: 25.352307, 25.723701, 25.730691, 24.88093, 25.479973
  - left.6 (text)  samples: 12:00:00, 10:00:00, 11:00:00

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.4 → right.4 |  | FP |

- True positives (1): left.0 → right.0
- False positives (1): left.4 → right.4
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | FP |

- True positives (1): left.0 → right.0
- False positives (1): left.4 → right.4
- False negatives (0): none
- Returned but not counted (3): left.1 → right.1, left.2 → right.2, left.3 → right.3

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.037 | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.518 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | FP |

- True positives (1): left.0 → right.0
- False positives (1): left.4 → right.4
- False negatives (0): none
- Returned but not counted (3): left.1 → right.1, left.2 → right.2, left.3 → right.3

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.1 → right.1, left.2 → right.2

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none


## Case 61: Hotel_trivago.com.ph × LocalBusiness_bricklayersnearme.com.au

- Left file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 294.
- Labeled candidates: 49, of which 7 are positives and 42 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.3 | negative |
| left.0 → right.5 | negative |
| left.0 → right.6 | negative |
| left.0 → right.7 | negative |
| left.0 → right.11 | negative |
| left.0 → right.17 | negative |
| left.0 → right.20 | negative |
| left.1 → right.12 | negative |
| left.1 → right.14 | negative |
| left.2 → right.11 | negative |
| left.3 → right.9 | negative |
| left.4 → right.0 | negative |
| left.4 → right.5 | positive |
| left.4 → right.12 | negative |
| left.4 → right.16 | negative |
| left.4 → right.19 | negative |
| left.4 → right.20 | negative |
| left.5 → right.7 | positive |
| left.5 → right.11 | negative |
| left.5 → right.14 | negative |
| left.6 → right.3 | positive |
| left.6 → right.11 | negative |
| left.6 → right.12 | negative |
| left.6 → right.14 | negative |
| left.6 → right.19 | negative |
| left.6 → right.20 | negative |
| left.7 → right.0 | negative |
| left.7 → right.6 | positive |
| left.7 → right.12 | negative |
| left.7 → right.14 | negative |
| left.8 → right.0 | negative |
| left.8 → right.3 | negative |
| left.8 → right.5 | negative |
| left.8 → right.6 | negative |
| left.8 → right.7 | negative |
| left.8 → right.11 | negative |
| left.8 → right.12 | positive |
| left.9 → right.20 | negative |
| left.10 → right.1 | negative |
| left.10 → right.10 | negative |
| left.10 → right.14 | negative |
| left.10 → right.20 | positive |
| left.11 → right.10 | negative |
| left.11 → right.14 | positive |
| left.11 → right.20 | negative |
| left.12 → right.5 | negative |
| left.12 → right.6 | negative |
| left.12 → right.12 | negative |
| left.13 → right.10 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_trivago.com.ph__LocalBusiness_bricklayersnearme.com.au
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - left.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - left.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - left.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - left.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - left.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - left.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - left.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - left.8 (text)  samples: 10.0
  - left.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - left.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - left.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - left.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - left.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi 

TARGET
Schema right
Table right
  - right.0 (text)  samples: Bricklayers Near Me
  - right.1 (text)  samples: 1300 032 861
  - right.2 (text)  samples: $$$
  - right.3 (number)  samples: 4217
  - right.4 (text)  samples: info@bricklayersnearme.com.au
  - right.5 (text)  samples: AU
  - right.6 (text)  samples: Benowa
  - right.7 (text)  samples: 89 Edinburgh Road
  - right.8 (number)  samples: 1
  - right.9 (number)  samples: 1
  - right.10 (number)  samples: 5
  - right.11 (number)  samples: 5
  - right.12 (number)  samples: 5
  - right.13 (text)  samples: QLD
  - right.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - right.15 (text)  samples: 09:30
  - right.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - right.17 (text)  samples: 17:00
  - right.18 (text)  samples: customer service
  - right.19 (text)  samples: AU Australia
  - right.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.5 | TP |
| left.5 → right.7 | TP |
| left.6 → right.3 | TP |
| left.7 → right.6 | TP |
| left.10 → right.20 | TP |
| left.11 → right.14 | TP |

- True positives (6): left.4 → right.5, left.5 → right.7, left.6 → right.3, left.7 → right.6, left.10 → right.20, left.11 → right.14
- False positives (0): none
- False negatives (1): left.8 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.15 | not counted |
| left.3 → right.17 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (7): left.4 → right.5, left.5 → right.7, left.6 → right.3, left.7 → right.6, left.8 → right.12, left.10 → right.20, left.11 → right.14
- Returned but not counted (3): left.0 → right.0, left.1 → right.15, left.3 → right.17

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.10 → right.10 |  | FP |
| left.12 → right.12 |  | FP |

- True positives (0): none
- False positives (2): left.10 → right.10, left.12 → right.12
- False negatives (7): left.4 → right.5, left.5 → right.7, left.6 → right.3, left.7 → right.6, left.8 → right.12, left.10 → right.20, left.11 → right.14
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | FP |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | FP |
| left.13 → right.13 |  | not counted |

- True positives (0): none
- False positives (2): left.10 → right.10, left.12 → right.12
- False negatives (7): left.4 → right.5, left.5 → right.7, left.6 → right.3, left.7 → right.6, left.8 → right.12, left.10 → right.20, left.11 → right.14
- Returned but not counted (12): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.11 → right.11, left.13 → right.13

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.020 | not counted |
| left.1 → right.17 | 0.399 | not counted |
| left.5 → right.7 | 0.051 | TP |
| left.6 → right.1 | 0.109 | not counted |
| left.9 → right.20 | 0.054 | FP |
| left.11 → right.14 | 0.098 | TP |
| left.12 → right.9 | 0.221 | not counted |
| left.13 → right.18 | 0.086 | not counted |

- True positives (2): left.5 → right.7, left.11 → right.14
- False positives (1): left.9 → right.20
- False negatives (5): left.4 → right.5, left.6 → right.3, left.7 → right.6, left.8 → right.12, left.10 → right.20
- Returned but not counted (5): left.0 → right.0, left.1 → right.17, left.6 → right.1, left.12 → right.9, left.13 → right.18

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.510 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.533 | FP |
| left.11 → right.11 | 0.534 | not counted |
| left.12 → right.12 | 0.596 | FP |
| left.13 → right.13 | 0.500 | not counted |

- True positives (0): none
- False positives (2): left.10 → right.10, left.12 → right.12
- False negatives (7): left.4 → right.5, left.5 → right.7, left.6 → right.3, left.7 → right.6, left.8 → right.12, left.10 → right.20, left.11 → right.14
- Returned but not counted (12): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.11 → right.11, left.13 → right.13

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.10 → right.18 | 0.766 | not counted |
| left.11 → right.19 | 0.766 | not counted |
| left.12 → right.15 | 0.766 | not counted |
| left.13 → right.13 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (7): left.4 → right.5, left.5 → right.7, left.6 → right.3, left.7 → right.6, left.8 → right.12, left.10 → right.20, left.11 → right.14
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.10 → right.18, left.11 → right.19, left.12 → right.15, left.13 → right.13

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.10 → right.14 | 0.005 | FP |
| left.11 → right.20 | 0.010 | FP |

- True positives (0): none
- False positives (2): left.10 → right.14, left.11 → right.20
- False negatives (7): left.4 → right.5, left.5 → right.7, left.6 → right.3, left.7 → right.6, left.8 → right.12, left.10 → right.20, left.11 → right.14
- Returned but not counted (0): none


## Case 62: Hotel_trivago.com.ph × LocalBusiness_seedtechnologies.com

- Left file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 252.
- Labeled candidates: 53, of which 8 are positives and 45 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.6 | negative |
| left.0 → right.9 | negative |
| left.0 → right.10 | negative |
| left.0 → right.11 | negative |
| left.1 → right.5 | negative |
| left.1 → right.10 | negative |
| left.1 → right.12 | negative |
| left.2 → right.1 | negative |
| left.2 → right.5 | positive |
| left.2 → right.10 | negative |
| left.2 → right.17 | negative |
| left.3 → right.4 | negative |
| left.4 → right.0 | negative |
| left.4 → right.2 | negative |
| left.4 → right.6 | positive |
| left.4 → right.7 | negative |
| left.5 → right.1 | negative |
| left.5 → right.3 | negative |
| left.5 → right.8 | negative |
| left.5 → right.9 | positive |
| left.5 → right.11 | negative |
| left.5 → right.14 | negative |
| left.6 → right.1 | negative |
| left.6 → right.3 | negative |
| left.6 → right.10 | positive |
| left.6 → right.13 | negative |
| left.6 → right.15 | negative |
| left.7 → right.1 | negative |
| left.7 → right.2 | negative |
| left.7 → right.5 | negative |
| left.7 → right.6 | negative |
| left.7 → right.9 | negative |
| left.7 → right.11 | positive |
| left.7 → right.12 | negative |
| left.7 → right.14 | negative |
| left.8 → right.6 | negative |
| left.8 → right.7 | negative |
| left.8 → right.8 | negative |
| left.8 → right.9 | negative |
| left.8 → right.10 | negative |
| left.8 → right.11 | negative |
| left.9 → right.1 | negative |
| left.9 → right.9 | negative |
| left.9 → right.12 | positive |
| left.10 → right.1 | negative |
| left.10 → right.13 | positive |
| left.10 → right.15 | negative |
| left.11 → right.1 | negative |
| left.11 → right.2 | negative |
| left.11 → right.14 | positive |
| left.12 → right.11 | negative |
| left.12 → right.13 | negative |
| left.13 → right.5 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_trivago.com.ph__LocalBusiness_seedtechnologies.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - left.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - left.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - left.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - left.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - left.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - left.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - left.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - left.8 (text)  samples: 10.0
  - left.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - left.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - left.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - left.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - left.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi 

TARGET
Schema right
Table right
  - right.0 (text)  samples: Seed Technologies
  - right.1 (text)  samples: (918) 742-0028
  - right.2 (text)  samples: 395 - 8000
  - right.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - right.4 (text)  samples: sales@seedtechnologies.com
  - right.5 (text)  samples: Check, Credit Card
  - right.6 (text)  samples: US
  - right.7 (text)  samples: US Dollars
  - right.8 (text)  samples: OK
  - right.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - right.10 (number)  samples: 74105
  - right.11 (text)  samples: Tulsa
  - right.12 (number)  samples: 13
  - right.13 (number)  samples: -95.964217
  - right.14 (number)  samples: 36.089208
  - right.15 (number)  samples: 5
  - right.16 (text)  samples: customer support
  - right.17 (text)  samples: Seed Technologies Service Area
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.2 → right.5 | TP |
| left.4 → right.6 | TP |
| left.5 → right.9 | TP |
| left.6 → right.10 | TP |
| left.7 → right.11 | TP |
| left.10 → right.13 | TP |
| left.11 → right.14 | TP |

- True positives (7): left.2 → right.5, left.4 → right.6, left.5 → right.9, left.6 → right.10, left.7 → right.11, left.10 → right.13, left.11 → right.14
- False positives (0): none
- False negatives (1): left.9 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.6 | TP |
| left.5 → right.9 | TP |
| left.6 → right.10 | TP |
| left.7 → right.11 | TP |

- True positives (4): left.4 → right.6, left.5 → right.9, left.6 → right.10, left.7 → right.11
- False positives (0): none
- False negatives (4): left.2 → right.5, left.9 → right.12, left.10 → right.13, left.11 → right.14
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.8 |  | FP |
| left.9 → right.9 |  | FP |

- True positives (0): none
- False positives (2): left.8 → right.8, left.9 → right.9
- False negatives (8): left.2 → right.5, left.4 → right.6, left.5 → right.9, left.6 → right.10, left.7 → right.11, left.9 → right.12, left.10 → right.13, left.11 → right.14
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | FP |
| left.9 → right.9 |  | FP |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |

- True positives (0): none
- False positives (2): left.8 → right.8, left.9 → right.9
- False negatives (8): left.2 → right.5, left.4 → right.6, left.5 → right.9, left.6 → right.10, left.7 → right.11, left.9 → right.12, left.10 → right.13, left.11 → right.14
- Returned but not counted (12): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.12 | 0.197 | FP |
| left.2 → right.5 | 0.092 | TP |
| left.9 → right.9 | 0.078 | FP |
| left.11 → right.14 | 0.051 | TP |
| left.12 → right.15 | 0.180 | not counted |
| left.13 → right.17 | 0.057 | not counted |

- True positives (2): left.2 → right.5, left.11 → right.14
- False positives (2): left.1 → right.12, left.9 → right.9
- False negatives (6): left.4 → right.6, left.5 → right.9, left.6 → right.10, left.7 → right.11, left.9 → right.12, left.10 → right.13
- Returned but not counted (2): left.12 → right.15, left.13 → right.17

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | FP |
| left.9 → right.9 | 0.539 | FP |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |

- True positives (0): none
- False positives (2): left.8 → right.8, left.9 → right.9
- False negatives (8): left.2 → right.5, left.4 → right.6, left.5 → right.9, left.6 → right.10, left.7 → right.11, left.9 → right.12, left.10 → right.13, left.11 → right.14
- Returned but not counted (12): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | FP |
| left.10 → right.16 | 0.766 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.13 → right.17 | 0.766 | not counted |

- True positives (0): none
- False positives (1): left.9 → right.9
- False negatives (8): left.2 → right.5, left.4 → right.6, left.5 → right.9, left.6 → right.10, left.7 → right.11, left.9 → right.12, left.10 → right.13, left.11 → right.14
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.10 → right.16, left.11 → right.11, left.13 → right.17

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.6 | 0.031 | TP |

- True positives (1): left.4 → right.6
- False positives (0): none
- False negatives (7): left.2 → right.5, left.5 → right.9, left.6 → right.10, left.7 → right.11, left.9 → right.12, left.10 → right.13, left.11 → right.14
- Returned but not counted (0): none


## Case 63: Hotel_trivago.com.ph × Movie_bollywoodmdb.com

- Left file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Right file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 210.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.8 | negative |
| left.2 → right.4 | negative |
| left.6 → right.11 | negative |
| left.8 → right.6 | negative |
| left.8 → right.9 | negative |
| left.8 → right.11 | positive |
| left.12 → right.11 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_trivago.com.ph__Movie_bollywoodmdb.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - left.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - left.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - left.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - left.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - left.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - left.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - left.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - left.8 (text)  samples: 10.0
  - left.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - left.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - left.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - left.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - left.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi 

TARGET
Schema right
Table right
  - right.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - right.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - right.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - right.3 (text)  samples: Hindi
  - right.4 (text)  samples: India
  - right.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - right.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - right.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - right.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - right.9 (text)  samples: 1.0
  - right.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - right.11 (text)  samples: 5.0
  - right.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - right.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - right.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.4 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.11
- Returned but not counted (1): left.4 → right.4

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.4 | not counted |
| left.8 → right.8 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.11
- Returned but not counted (2): left.4 → right.4, left.8 → right.8

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.11
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.11
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.6 | 0.010 | not counted |
| left.1 → right.2 | 0.387 | not counted |
| left.3 → right.7 | 0.301 | not counted |
| left.4 → right.4 | 0.502 | not counted |
| left.6 → right.9 | 0.163 | not counted |
| left.7 → right.13 | 0.006 | not counted |
| left.8 → right.10 | 0.746 | not counted |
| left.9 → right.11 | 0.197 | not counted |
| left.11 → right.5 | 0.190 | not counted |
| left.12 → right.8 | 0.634 | not counted |
| left.13 → right.12 | 0.034 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.11
- Returned but not counted (11): left.0 → right.6, left.1 → right.2, left.3 → right.7, left.4 → right.4, left.6 → right.9, left.7 → right.13, left.8 → right.10, left.9 → right.11, left.11 → right.5, left.12 → right.8, left.13 → right.12

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.510 | not counted |
| left.1 → right.1 | 0.670 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.751 | not counted |
| left.5 → right.5 | 0.537 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.594 | not counted |
| left.10 → right.10 | 0.610 | not counted |
| left.11 → right.11 | 0.545 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.503 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.11
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.8 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.2 | 0.766 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.13 → right.13 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.8 → right.11
- Returned but not counted (13): left.0 → right.0, left.1 → right.1, left.2 → right.8, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.2, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.13 → right.13

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.4 | 0.111 | not counted |
| left.2 → right.8 | 0.023 | not counted |
| left.3 → right.3 | 0.125 | not counted |
| left.4 → right.7 | 0.013 | not counted |
| left.5 → right.6 | 0.003 | not counted |
| left.6 → right.5 | 0.004 | not counted |
| left.7 → right.14 | 0.006 | not counted |
| left.8 → right.9 | 1.000 | FP |
| left.9 → right.10 | 0.670 | not counted |
| left.10 → right.1 | 0.003 | not counted |
| left.11 → right.2 | 0.003 | not counted |
| left.12 → right.11 | 0.103 | FP |
| left.13 → right.12 | 0.005 | not counted |

- True positives (0): none
- False positives (2): left.8 → right.9, left.12 → right.11
- False negatives (1): left.8 → right.11
- Returned but not counted (11): left.1 → right.4, left.2 → right.8, left.3 → right.3, left.4 → right.7, left.5 → right.6, left.6 → right.5, left.7 → right.14, left.9 → right.10, left.10 → right.1, left.11 → right.2, left.13 → right.12


## Case 64: Hotel_trivago.com.ph × Person_fite.tv

- Left file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Right file: `test/tables/Person_fite.tv_September2020_CPA.json.gz` — 326 rows, 12 columns, 326 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 168.
- Labeled candidates: 13, of which 2 are positives and 11 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.7 | negative |
| left.3 → right.2 | negative |
| left.4 → right.2 | negative |
| left.4 → right.6 | positive |
| left.4 → right.9 | negative |
| left.4 → right.11 | negative |
| left.5 → right.9 | negative |
| left.7 → right.2 | negative |
| left.7 → right.6 | negative |
| left.7 → right.7 | positive |
| left.7 → right.11 | negative |
| left.8 → right.6 | negative |
| left.8 → right.7 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_trivago.com.ph__Person_fite.tv
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - left.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - left.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - left.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - left.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - left.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - left.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - left.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - left.8 (text)  samples: 10.0
  - left.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - left.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - left.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - left.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - left.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi 

TARGET
Schema right
Table right
  - right.0 (text)  samples: Yoel Romero, Mark Hunt, Luke Rockhold, Eleider Alvarez, Justin Gaethje
  - right.1 (text)  samples: Athlete
  - right.2 (text)  samples: Romero, Hunt, Rockhold, Alvarez, Gaethje
  - right.3 (text)  samples: 1977-04-30, 1974-03-23, 1984-10-17, 1984-04-08, 1988-11-14
  - right.4 (text)  samples: Soldier of God, The Super Samoan, Storm, The Highlight, No Time
  - right.5 (text)  samples: Yoel, Mark, Luke, Eleider, Justin
  - right.6 (text)  samples: United States, New Zealand, Canada, Portugal, Switzerland
  - right.7 (text)  samples: Miami, Florida, South Auckland, Auckland, San Jose, California, Montreal, Quebec, Safford, Arizona
  - right.8 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - right.9 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - right.10 (text)  samples: 178.0, 190.0, 183.0, 180.0, 165.0
  - right.11 (text)  samples: Mark G. Etess Arena, Hard Rock Hotel & Casino, Atlantic City Top Rank: Alvarez v, RITC - Rage in the Cage 164 UFC on ESPN+ 16 WSOF 19 - Gaethje vs. Palomino UFC -, Lions FC 3 - Lions Fighting Championship 3 WFCA 17 - Grand Prix Akhmat SHC 10 - , PBC: Erislandy Lara vs Greg Vendetti Minneapolis Armory, Minneapolis, Miccosukee Indian Gaming Resort, Miami Foxwoods Resort, Mashantucket Thomas & Ma
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.6 | TP |

- True positives (1): left.4 → right.6
- False positives (0): none
- False negatives (1): left.7 → right.7
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.6, left.7 → right.7
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.7 → right.7 |  | TP |

- True positives (1): left.7 → right.7
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | TP |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |

- True positives (1): left.7 → right.7
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.9 | 0.054 | not counted |
| left.4 → right.6 | 0.401 | TP |
| left.6 → right.10 | 0.249 | not counted |
| left.7 → right.7 | 0.061 | TP |
| left.8 → right.3 | 0.188 | not counted |
| left.12 → right.11 | 0.111 | not counted |
| left.13 → right.8 | 0.028 | not counted |

- True positives (2): left.4 → right.6, left.7 → right.7
- False positives (0): none
- False negatives (0): none
- Returned but not counted (5): left.2 → right.9, left.6 → right.10, left.8 → right.3, left.12 → right.11, left.13 → right.8

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.509 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.581 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.503 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.531 | TP |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.533 | not counted |
| left.11 → right.11 | 0.528 | not counted |

- True positives (1): left.7 → right.7
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.8 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | TP |
| left.8 → right.3 | 0.766 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.12 → right.10 | 0.766 | not counted |

- True positives (1): left.7 → right.7
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.8, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.8 → right.3, left.9 → right.9, left.11 → right.11, left.12 → right.10

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.5 | 0.007 | not counted |
| left.1 → right.11 | 0.008 | not counted |
| left.2 → right.4 | 0.007 | not counted |
| left.3 → right.9 | 0.013 | not counted |
| left.4 → right.6 | 0.312 | TP |
| left.5 → right.7 | 0.005 | not counted |
| left.7 → right.2 | 0.015 | FP |
| left.8 → right.8 | 0.014 | not counted |
| left.9 → right.10 | 0.632 | not counted |
| left.12 → right.3 | 0.004 | not counted |

- True positives (1): left.4 → right.6
- False positives (1): left.7 → right.2
- False negatives (1): left.7 → right.7
- Returned but not counted (8): left.0 → right.5, left.1 → right.11, left.2 → right.4, left.3 → right.9, left.5 → right.7, left.8 → right.8, left.9 → right.10, left.12 → right.3


## Case 65: Hotel_trivago.com.ph × Recipe_contentednesscooking.com

- Left file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 392.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.5 → right.9 | negative |
| left.6 → right.14 | negative |
| left.8 → right.7 | negative |
| left.9 → right.2 | negative |
| left.9 → right.14 | positive |
| left.9 → right.23 | negative |
| left.12 → right.14 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_trivago.com.ph__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - left.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - left.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - left.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - left.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - left.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - left.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - left.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - left.8 (text)  samples: 10.0
  - left.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - left.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - left.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - left.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - left.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi 

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.14
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.14
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.14
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.14
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.8 | 0.018 | not counted |
| left.1 → right.15 | 0.309 | not counted |
| left.2 → right.7 | 0.160 | not counted |
| left.3 → right.24 | 0.263 | not counted |
| left.5 → right.2 | 0.103 | not counted |
| left.6 → right.18 | 0.161 | not counted |
| left.8 → right.14 | 0.805 | not counted |
| left.9 → right.22 | 0.121 | not counted |
| left.11 → right.23 | 0.286 | not counted |
| left.12 → right.1 | 0.606 | not counted |
| left.13 → right.6 | 0.049 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.14
- Returned but not counted (11): left.0 → right.8, left.1 → right.15, left.2 → right.7, left.3 → right.24, left.5 → right.2, left.6 → right.18, left.8 → right.14, left.9 → right.22, left.11 → right.23, left.12 → right.1, left.13 → right.6

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.506 | not counted |
| left.1 → right.1 | 0.581 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.524 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.536 | not counted |
| left.13 → right.13 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.14
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.8 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.2 | 0.766 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.12 → right.13 | 0.766 | not counted |
| left.13 → right.15 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.9 → right.14
- Returned but not counted (13): left.0 → right.0, left.1 → right.8, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.2, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.13, left.13 → right.15

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.17 | 0.034 | not counted |
| left.2 → right.6 | 0.012 | not counted |
| left.3 → right.9 | 0.036 | not counted |
| left.4 → right.7 | 0.050 | not counted |
| left.6 → right.1 | 0.015 | not counted |
| left.7 → right.8 | 0.005 | not counted |
| left.8 → right.11 | 0.333 | not counted |
| left.9 → right.14 | 0.434 | TP |
| left.12 → right.13 | 0.483 | not counted |

- True positives (1): left.9 → right.14
- False positives (0): none
- False negatives (0): none
- Returned but not counted (8): left.1 → right.17, left.2 → right.6, left.3 → right.9, left.4 → right.7, left.6 → right.1, left.7 → right.8, left.8 → right.11, left.12 → right.13


## Case 66: Hotel_trivago.com.ph × SportsEvent_footballzz.co.uk

- Left file: `test/tables/Hotel_trivago.com.ph_September2020_CPA.json.gz` — 174 rows, 14 columns, 174 rows passed to the classical matchers.
- Right file: `test/tables/SportsEvent_footballzz.co.uk_September2020_CPA.json.gz` — 122 rows, 9 columns, 122 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 126.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.4 | negative |
| left.0 → right.7 | negative |
| left.0 → right.8 | negative |
| left.2 → right.0 | negative |
| left.5 → right.0 | negative |
| left.8 → right.0 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Hotel_trivago.com.ph__SportsEvent_footballzz.co.uk
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Eurostars Azahar, Chez Gilles, OYO Home 791 Luxury 2BR Vue Residence, Capital O 26256 Hotel Unity, Hotel Casa Morisca
  - left.1 (text)  samples: 11:00:00, 12:00:00, 10:00:00, 15:00:00, 11:30:00
  - left.2 (text)  samples: Mastercard, American Express, Mastercard, Visa, American Express, Mastercard, JCB Intl., Visa, Cash, Billing to Corporate Accounts, EC / Maestro / Debit card, Mastercard, Visa, Cash, EC / Maestro / Debit card, American Express, Mastercard, Visa
  - left.3 (text)  samples: 14:00:00, 15:00:00, 12:00:00, 10:00:00, 16:00:00
  - left.4 (text)  samples: Spain, Switzerland, India, Hong Kong, USA
  - left.5 (text)  samples: Calle Garc a Lovera, 1, 7, Rue du 1er Mars, 3rd Floor, Shivam Arcade, Opp. Nirman Tower, R.C. Technical Road, Near Aloft hot, Cuesta de la Victoria, 9, E4, Block E, 12nd Floor, Chung King Mansions
  - left.6 (text)  samples: 14002, 2300, 380061, 18010, 14003
  - left.7 (text)  samples: Cordoba, La Chaux-de-Fonds, Ahmedabad, Granada, Hong Kong
  - left.8 (text)  samples: 10.0
  - left.9 (text)  samples: 558.0, 2049.0, 1164.0, 761.0, 4137.0
  - left.10 (text)  samples: 28.044399, 121.533455, 19.703552, 120.643829, 103.989494
  - left.11 (text)  samples: -26.1444, 25.059376, 39.672211, 24.171631, 1.359642
  - left.12 (text)  samples: 9.0, 8.0, 8.4, 8.9, 9.1
  - left.13 (text)  samples: A/C Restaurant Spa Pets Pool Free WiFi in rooms Hotel bar Parking Gym Free WiFi , Restaurant A/C Spa Pets Pool Free WiFi in rooms Parking Hotel bar Gym Free WiFi , A/C Balcony / Terrace Non-smoking rooms Kitchen / Kitchenette Pool WiFi TV / Ent, WiFi in lobby Restaurant A/C Spa Pets WiFi in rooms Pool Parking Hotel bar Gym, A/C Restaurant Spa Pets Pool Parking Hotel bar Free WiFi in rooms Gym Free WiFi 

TARGET
Schema right
Table right
  - right.0 (text)  samples: Blue Eagles Res. vs. Cumberland United Res. Blue Eagles Res. - Cumberland United, R / L ttir U19 - Thr ttur / SR U19 II R / L ttir U19 vs. Thr ttur / SR U19 II, Al Rabta Kosti vs. Hay Al Wadi Al Rabta Kosti - Hay Al Wadi, LA Galaxy II vs. Orange County SC LA Galaxy II - Orange County SC, B36 (w) vs. F / V kingur / B68 (w) B36 (w) - F / V kingur / B68 (w)
  - right.1 (text)  samples: 2020-10-01T08:30:00, 2020-10-01T20:00:00, 2020-10-01T17:00:00, 2020-10-01T02:00:00, 2020-09-29T21:00:00
  - right.2 (text)  samples: 2020-10-01T10:30:00, 2020-10-01T22:00:00, 2020-10-01T19:00:00, 2020-10-01T04:00:00, 2020-09-29T23:00:00
  - right.3 (text)  samples: Australia, Iceland, Sudan, USA, Faroe Islands
  - right.4 (text)  samples: http://footballzz.co.uk/css/img/fb_img.jpg
  - right.5 (text)  samples: Blue Eagles Res., R / L ttir U19, Al Rabta Kosti, LA Galaxy II, B36 (w)
  - right.6 (text)  samples: primary
  - right.7 (text)  samples: Blue Eagles Res. Cumberland United Res., R / L ttir U19 Thr ttur / SR U19 II, Hay Al Wadi Al Rabta Kosti, Orange County SC LA Galaxy II, B36 (w) F / V kingur / B68 (w)
  - right.8 (text)  samples: Cumberland United Res., Thr ttur / SR U19 II, Hay Al Wadi, Orange County SC, F / V kingur / B68 (w)
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.3 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (1): left.4 → right.3

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.4 → right.3 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (1): left.4 → right.3

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (8): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.7 | 0.045 | FP |
| left.1 → right.2 | 0.347 | not counted |
| left.3 → right.1 | 0.308 | not counted |
| left.4 → right.3 | 0.466 | not counted |
| left.5 → right.5 | 0.040 | not counted |
| left.7 → right.0 | 0.038 | not counted |

- True positives (0): none
- False positives (1): left.0 → right.7
- False negatives (1): left.0 → right.0
- Returned but not counted (5): left.1 → right.2, left.3 → right.1, left.4 → right.3, left.5 → right.5, left.7 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.522 | TP |
| left.1 → right.1 | 0.673 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.520 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.519 | not counted |
| left.8 → right.8 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (8): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.8 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.1 | 0.766 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (7): left.1 → right.8, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.1

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.3 | 0.207 | not counted |
| left.7 → right.5 | 0.010 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (2): left.4 → right.3, left.7 → right.5


## Case 67: LocalBusiness_bricklayersnearme.com.au × LocalBusiness_seedtechnologies.com

- Left file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Right file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 378.
- Labeled candidates: 88, of which 13 are positives and 75 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.0 → right.4 | negative |
| left.0 → right.5 | negative |
| left.0 → right.6 | negative |
| left.0 → right.8 | negative |
| left.0 → right.9 | negative |
| left.0 → right.11 | negative |
| left.0 → right.12 | negative |
| left.0 → right.13 | negative |
| left.0 → right.14 | negative |
| left.1 → right.0 | negative |
| left.1 → right.1 | positive |
| left.1 → right.3 | negative |
| left.1 → right.6 | negative |
| left.2 → right.0 | negative |
| left.2 → right.2 | positive |
| left.2 → right.3 | negative |
| left.2 → right.15 | negative |
| left.3 → right.1 | negative |
| left.3 → right.3 | negative |
| left.3 → right.6 | negative |
| left.3 → right.8 | negative |
| left.3 → right.10 | positive |
| left.3 → right.13 | negative |
| left.4 → right.0 | negative |
| left.4 → right.2 | negative |
| left.4 → right.4 | positive |
| left.4 → right.5 | negative |
| left.4 → right.11 | negative |
| left.4 → right.16 | negative |
| left.5 → right.0 | negative |
| left.5 → right.2 | negative |
| left.5 → right.6 | positive |
| left.5 → right.10 | negative |
| left.6 → right.0 | negative |
| left.6 → right.2 | negative |
| left.6 → right.11 | positive |
| left.7 → right.1 | negative |
| left.7 → right.8 | negative |
| left.7 → right.9 | positive |
| left.7 → right.14 | negative |
| left.8 → right.11 | negative |
| left.8 → right.17 | negative |
| left.9 → right.0 | negative |
| left.9 → right.2 | negative |
| left.9 → right.4 | negative |
| left.9 → right.8 | negative |
| left.9 → right.12 | positive |
| left.10 → right.17 | negative |
| left.11 → right.2 | negative |
| left.11 → right.8 | negative |
| left.11 → right.9 | negative |
| left.11 → right.10 | negative |
| left.11 → right.13 | negative |
| left.11 → right.14 | negative |
| left.11 → right.16 | negative |
| left.12 → right.1 | negative |
| left.12 → right.4 | negative |
| left.12 → right.6 | negative |
| left.12 → right.9 | negative |
| left.12 → right.11 | negative |
| left.12 → right.12 | negative |
| left.13 → right.0 | negative |
| left.13 → right.2 | negative |
| left.13 → right.8 | positive |
| left.13 → right.13 | negative |
| left.14 → right.1 | negative |
| left.14 → right.2 | negative |
| left.14 → right.5 | negative |
| left.14 → right.10 | negative |
| left.14 → right.12 | negative |
| left.14 → right.14 | positive |
| left.15 → right.14 | negative |
| left.17 → right.2 | negative |
| left.17 → right.15 | negative |
| left.18 → right.1 | negative |
| left.18 → right.3 | negative |
| left.18 → right.4 | negative |
| left.18 → right.16 | positive |
| left.18 → right.17 | negative |
| left.19 → right.0 | negative |
| left.19 → right.2 | negative |
| left.19 → right.3 | negative |
| left.19 → right.9 | negative |
| left.19 → right.17 | positive |
| left.20 → right.0 | negative |
| left.20 → right.2 | negative |
| left.20 → right.13 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_bricklayersnearme.com.au__LocalBusiness_seedtechnologies.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Bricklayers Near Me
  - left.1 (text)  samples: 1300 032 861
  - left.2 (text)  samples: $$$
  - left.3 (number)  samples: 4217
  - left.4 (text)  samples: info@bricklayersnearme.com.au
  - left.5 (text)  samples: AU
  - left.6 (text)  samples: Benowa
  - left.7 (text)  samples: 89 Edinburgh Road
  - left.8 (number)  samples: 1
  - left.9 (number)  samples: 1
  - left.10 (number)  samples: 5
  - left.11 (number)  samples: 5
  - left.12 (number)  samples: 5
  - left.13 (text)  samples: QLD
  - left.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - left.15 (text)  samples: 09:30
  - left.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - left.17 (text)  samples: 17:00
  - left.18 (text)  samples: customer service
  - left.19 (text)  samples: AU Australia
  - left.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174

TARGET
Schema right
Table right
  - right.0 (text)  samples: Seed Technologies
  - right.1 (text)  samples: (918) 742-0028
  - right.2 (text)  samples: 395 - 8000
  - right.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - right.4 (text)  samples: sales@seedtechnologies.com
  - right.5 (text)  samples: Check, Credit Card
  - right.6 (text)  samples: US
  - right.7 (text)  samples: US Dollars
  - right.8 (text)  samples: OK
  - right.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - right.10 (number)  samples: 74105
  - right.11 (text)  samples: Tulsa
  - right.12 (number)  samples: 13
  - right.13 (number)  samples: -95.964217
  - right.14 (number)  samples: 36.089208
  - right.15 (number)  samples: 5
  - right.16 (text)  samples: customer support
  - right.17 (text)  samples: Seed Technologies Service Area
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.1 | TP |
| left.3 → right.10 | TP |
| left.4 → right.4 | TP |
| left.5 → right.6 | TP |
| left.6 → right.11 | TP |
| left.7 → right.9 | TP |
| left.12 → right.15 | not counted |
| left.13 → right.8 | TP |
| left.18 → right.16 | TP |

- True positives (8): left.1 → right.1, left.3 → right.10, left.4 → right.4, left.5 → right.6, left.6 → right.11, left.7 → right.9, left.13 → right.8, left.18 → right.16
- False positives (0): none
- False negatives (5): left.2 → right.2, left.9 → right.12, left.14 → right.14, left.19 → right.17, left.20 → right.13
- Returned but not counted (2): left.0 → right.0, left.12 → right.15

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.1 | TP |
| left.4 → right.4 | TP |
| left.7 → right.9 | TP |
| left.14 → right.14 | TP |
| left.18 → right.16 | TP |

- True positives (5): left.1 → right.1, left.4 → right.4, left.7 → right.9, left.14 → right.14, left.18 → right.16
- False positives (0): none
- False negatives (8): left.2 → right.2, left.3 → right.10, left.5 → right.6, left.6 → right.11, left.9 → right.12, left.13 → right.8, left.19 → right.17, left.20 → right.13
- Returned but not counted (1): left.0 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 |  | TP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | TP |
| left.12 → right.12 |  | FP |
| left.13 → right.13 |  | FP |
| left.14 → right.14 |  | TP |

- True positives (4): left.1 → right.1, left.2 → right.2, left.4 → right.4, left.14 → right.14
- False positives (3): left.3 → right.3, left.12 → right.12, left.13 → right.13
- False negatives (9): left.3 → right.10, left.5 → right.6, left.6 → right.11, left.7 → right.9, left.9 → right.12, left.13 → right.8, left.18 → right.16, left.19 → right.17, left.20 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | TP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | TP |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | FP |
| left.13 → right.13 |  | FP |
| left.14 → right.14 |  | TP |
| left.15 → right.15 |  | not counted |
| left.16 → right.16 |  | not counted |
| left.17 → right.17 |  | not counted |

- True positives (4): left.1 → right.1, left.2 → right.2, left.4 → right.4, left.14 → right.14
- False positives (3): left.3 → right.3, left.12 → right.12, left.13 → right.13
- False negatives (9): left.3 → right.10, left.5 → right.6, left.6 → right.11, left.7 → right.9, left.9 → right.12, left.13 → right.8, left.18 → right.16, left.19 → right.17, left.20 → right.13
- Returned but not counted (11): left.0 → right.0, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.15 → right.15, left.16 → right.16, left.17 → right.17

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.4 | 0.227 | TP |
| left.10 → right.15 | 1.000 | not counted |
| left.14 → right.14 | 0.156 | TP |
| left.18 → right.16 | 0.434 | TP |

- True positives (3): left.4 → right.4, left.14 → right.14, left.18 → right.16
- False positives (0): none
- False negatives (10): left.1 → right.1, left.2 → right.2, left.3 → right.10, left.5 → right.6, left.6 → right.11, left.7 → right.9, left.9 → right.12, left.13 → right.8, left.19 → right.17, left.20 → right.13
- Returned but not counted (1): left.10 → right.15

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | TP |
| left.2 → right.2 | 0.500 | TP |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.614 | TP |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | FP |
| left.13 → right.13 | 0.500 | FP |
| left.14 → right.14 | 0.578 | TP |
| left.15 → right.15 | 0.500 | not counted |
| left.16 → right.16 | 0.500 | not counted |
| left.17 → right.17 | 0.500 | not counted |

- True positives (4): left.1 → right.1, left.2 → right.2, left.4 → right.4, left.14 → right.14
- False positives (3): left.3 → right.3, left.12 → right.12, left.13 → right.13
- False negatives (9): left.3 → right.10, left.5 → right.6, left.6 → right.11, left.7 → right.9, left.9 → right.12, left.13 → right.8, left.18 → right.16, left.19 → right.17, left.20 → right.13
- Returned but not counted (11): left.0 → right.0, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.15 → right.15, left.16 → right.16, left.17 → right.17

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | TP |
| left.2 → right.2 | 0.866 | TP |
| left.4 → right.4 | 0.866 | TP |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.15 | 0.766 | not counted |
| left.12 → right.12 | 0.866 | FP |
| left.13 → right.11 | 0.766 | not counted |
| left.14 → right.14 | 0.866 | TP |
| left.18 → right.16 | 0.766 | TP |
| left.19 → right.17 | 0.766 | TP |
| left.20 → right.13 | 0.766 | TP |

- True positives (7): left.1 → right.1, left.2 → right.2, left.4 → right.4, left.14 → right.14, left.18 → right.16, left.19 → right.17, left.20 → right.13
- False positives (1): left.12 → right.12
- False negatives (6): left.3 → right.10, left.5 → right.6, left.6 → right.11, left.7 → right.9, left.9 → right.12, left.13 → right.8
- Returned but not counted (7): left.0 → right.0, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.10 → right.10, left.11 → right.15, left.13 → right.11

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.10 → right.15 | 1.000 | not counted |
| left.18 → right.16 | 1.000 | TP |

- True positives (1): left.18 → right.16
- False positives (0): none
- False negatives (12): left.1 → right.1, left.2 → right.2, left.3 → right.10, left.4 → right.4, left.5 → right.6, left.6 → right.11, left.7 → right.9, left.9 → right.12, left.13 → right.8, left.14 → right.14, left.19 → right.17, left.20 → right.13
- Returned but not counted (1): left.10 → right.15


## Case 68: LocalBusiness_bricklayersnearme.com.au × Movie_bollywoodmdb.com

- Left file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Right file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 315.
- Labeled candidates: 24, of which 4 are positives and 20 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.4 → right.5 | negative |
| left.5 → right.6 | negative |
| left.7 → right.11 | negative |
| left.8 → right.0 | negative |
| left.8 → right.6 | negative |
| left.8 → right.9 | negative |
| left.8 → right.10 | positive |
| left.10 → right.6 | negative |
| left.10 → right.8 | negative |
| left.10 → right.9 | positive |
| left.10 → right.11 | negative |
| left.11 → right.0 | negative |
| left.11 → right.6 | negative |
| left.11 → right.8 | positive |
| left.11 → right.10 | negative |
| left.11 → right.11 | negative |
| left.12 → right.5 | negative |
| left.12 → right.6 | negative |
| left.12 → right.8 | negative |
| left.12 → right.9 | negative |
| left.12 → right.11 | positive |
| left.14 → right.10 | negative |
| left.17 → right.1 | negative |
| left.20 → right.9 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_bricklayersnearme.com.au__Movie_bollywoodmdb.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Bricklayers Near Me
  - left.1 (text)  samples: 1300 032 861
  - left.2 (text)  samples: $$$
  - left.3 (number)  samples: 4217
  - left.4 (text)  samples: info@bricklayersnearme.com.au
  - left.5 (text)  samples: AU
  - left.6 (text)  samples: Benowa
  - left.7 (text)  samples: 89 Edinburgh Road
  - left.8 (number)  samples: 1
  - left.9 (number)  samples: 1
  - left.10 (number)  samples: 5
  - left.11 (number)  samples: 5
  - left.12 (number)  samples: 5
  - left.13 (text)  samples: QLD
  - left.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - left.15 (text)  samples: 09:30
  - left.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - left.17 (text)  samples: 17:00
  - left.18 (text)  samples: customer service
  - left.19 (text)  samples: AU Australia
  - left.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174

TARGET
Schema right
Table right
  - right.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - right.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - right.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - right.3 (text)  samples: Hindi
  - right.4 (text)  samples: India
  - right.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - right.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - right.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - right.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - right.9 (text)  samples: 1.0
  - right.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - right.11 (text)  samples: 5.0
  - right.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - right.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - right.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.11 → right.11 |  | FP |

- True positives (0): none
- False positives (1): left.11 → right.11
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | FP |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |

- True positives (0): none
- False positives (1): left.11 → right.11
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.9 | 0.729 | FP |
| left.9 → right.10 | 0.365 | not counted |
| left.11 → right.11 | 0.678 | FP |
| left.12 → right.8 | 0.675 | FP |
| left.14 → right.5 | 0.175 | not counted |
| left.15 → right.7 | 0.140 | not counted |
| left.17 → right.1 | 0.163 | FP |

- True positives (0): none
- False positives (4): left.8 → right.9, left.11 → right.11, left.12 → right.8, left.17 → right.1
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (3): left.9 → right.10, left.14 → right.5, left.15 → right.7

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.647 | not counted |
| left.9 → right.9 | 0.865 | not counted |
| left.10 → right.10 | 0.624 | not counted |
| left.11 → right.11 | 0.839 | FP |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.11 → right.11
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.3 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.13 → right.13 | 0.866 | not counted |
| left.18 → right.10 | 0.766 | not counted |
| left.19 → right.11 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (10): left.0 → right.0, left.1 → right.1, left.2 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.13 → right.13, left.18 → right.10, left.19 → right.11

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (4): left.8 → right.10, left.10 → right.9, left.11 → right.8, left.12 → right.11
- Returned but not counted (0): none


## Case 69: LocalBusiness_bricklayersnearme.com.au × Person_fite.tv

- Left file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Right file: `test/tables/Person_fite.tv_September2020_CPA.json.gz` — 326 rows, 12 columns, 326 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 252.
- Labeled candidates: 21, of which 3 are positives and 18 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.1 | negative |
| left.0 → right.4 | negative |
| left.0 → right.9 | negative |
| left.1 → right.0 | negative |
| left.1 → right.1 | negative |
| left.1 → right.4 | negative |
| left.5 → right.0 | negative |
| left.5 → right.3 | negative |
| left.5 → right.6 | positive |
| left.6 → right.2 | negative |
| left.6 → right.6 | negative |
| left.6 → right.7 | positive |
| left.11 → right.6 | negative |
| left.11 → right.7 | negative |
| left.12 → right.0 | negative |
| left.15 → right.11 | negative |
| left.16 → right.7 | negative |
| left.19 → right.6 | negative |
| left.20 → right.2 | negative |
| left.20 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_bricklayersnearme.com.au__Person_fite.tv
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Bricklayers Near Me
  - left.1 (text)  samples: 1300 032 861
  - left.2 (text)  samples: $$$
  - left.3 (number)  samples: 4217
  - left.4 (text)  samples: info@bricklayersnearme.com.au
  - left.5 (text)  samples: AU
  - left.6 (text)  samples: Benowa
  - left.7 (text)  samples: 89 Edinburgh Road
  - left.8 (number)  samples: 1
  - left.9 (number)  samples: 1
  - left.10 (number)  samples: 5
  - left.11 (number)  samples: 5
  - left.12 (number)  samples: 5
  - left.13 (text)  samples: QLD
  - left.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - left.15 (text)  samples: 09:30
  - left.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - left.17 (text)  samples: 17:00
  - left.18 (text)  samples: customer service
  - left.19 (text)  samples: AU Australia
  - left.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174

TARGET
Schema right
Table right
  - right.0 (text)  samples: Yoel Romero, Mark Hunt, Luke Rockhold, Eleider Alvarez, Justin Gaethje
  - right.1 (text)  samples: Athlete
  - right.2 (text)  samples: Romero, Hunt, Rockhold, Alvarez, Gaethje
  - right.3 (text)  samples: 1977-04-30, 1974-03-23, 1984-10-17, 1984-04-08, 1988-11-14
  - right.4 (text)  samples: Soldier of God, The Super Samoan, Storm, The Highlight, No Time
  - right.5 (text)  samples: Yoel, Mark, Luke, Eleider, Justin
  - right.6 (text)  samples: United States, New Zealand, Canada, Portugal, Switzerland
  - right.7 (text)  samples: Miami, Florida, South Auckland, Auckland, San Jose, California, Montreal, Quebec, Safford, Arizona
  - right.8 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - right.9 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - right.10 (text)  samples: 178.0, 190.0, 183.0, 180.0, 165.0
  - right.11 (text)  samples: Mark G. Etess Arena, Hard Rock Hotel & Casino, Atlantic City Top Rank: Alvarez v, RITC - Rage in the Cage 164 UFC on ESPN+ 16 WSOF 19 - Gaethje vs. Palomino UFC -, Lions FC 3 - Lions Fighting Championship 3 WFCA 17 - Grand Prix Akhmat SHC 10 - , PBC: Erislandy Lara vs Greg Vendetti Minneapolis Armory, Minneapolis, Miccosukee Indian Gaming Resort, Miami Foxwoods Resort, Mashantucket Thomas & Ma
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.0 → right.0, left.5 → right.6, left.6 → right.7
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.6 → right.7 | TP |
| left.19 → right.6 | FP |

- True positives (1): left.6 → right.7
- False positives (1): left.19 → right.6
- False negatives (2): left.0 → right.0, left.5 → right.6
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | FP |
| left.6 → right.6 |  | FP |

- True positives (1): left.0 → right.0
- False positives (2): left.1 → right.1, left.6 → right.6
- False negatives (2): left.5 → right.6, left.6 → right.7
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | FP |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | FP |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (2): left.1 → right.1, left.6 → right.6
- False negatives (2): left.5 → right.6, left.6 → right.7
- Returned but not counted (9): left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.11 | 0.063 | not counted |
| left.10 → right.10 | 0.046 | not counted |
| left.14 → right.3 | 0.123 | not counted |
| left.19 → right.6 | 0.097 | FP |

- True positives (0): none
- False positives (1): left.19 → right.6
- False negatives (3): left.0 → right.0, left.5 → right.6, left.6 → right.7
- Returned but not counted (3): left.8 → right.11, left.10 → right.10, left.14 → right.3

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | TP |
| left.1 → right.1 | 0.500 | FP |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | FP |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.523 | not counted |
| left.11 → right.11 | 0.525 | not counted |

- True positives (1): left.0 → right.0
- False positives (2): left.1 → right.1, left.6 → right.6
- False negatives (2): left.5 → right.6, left.6 → right.7
- Returned but not counted (9): left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.1 | 0.866 | FP |
| left.2 → right.2 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | FP |
| left.7 → right.7 | 0.866 | not counted |
| left.15 → right.10 | 0.766 | not counted |
| left.19 → right.11 | 0.766 | not counted |

- True positives (1): left.0 → right.0
- False positives (2): left.1 → right.1, left.6 → right.6
- False negatives (2): left.5 → right.6, left.6 → right.7
- Returned but not counted (6): left.2 → right.2, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.15 → right.10, left.19 → right.11

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.19 → right.6 | 0.034 | FP |

- True positives (0): none
- False positives (1): left.19 → right.6
- False negatives (3): left.0 → right.0, left.5 → right.6, left.6 → right.7
- Returned but not counted (0): none


## Case 70: LocalBusiness_bricklayersnearme.com.au × Product_flowers-idaho.com

- Left file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Right file: `test/tables/Product_flowers-idaho.com_September2020_CPA.json.gz` — 333 rows, 5 columns, 333 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 105.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.1 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | negative |
| left.12 → right.0 | negative |
| left.18 → right.1 | negative |
| left.20 → right.1 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_bricklayersnearme.com.au__Product_flowers-idaho.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Bricklayers Near Me
  - left.1 (text)  samples: 1300 032 861
  - left.2 (text)  samples: $$$
  - left.3 (number)  samples: 4217
  - left.4 (text)  samples: info@bricklayersnearme.com.au
  - left.5 (text)  samples: AU
  - left.6 (text)  samples: Benowa
  - left.7 (text)  samples: 89 Edinburgh Road
  - left.8 (number)  samples: 1
  - left.9 (number)  samples: 1
  - left.10 (number)  samples: 5
  - left.11 (number)  samples: 5
  - left.12 (number)  samples: 5
  - left.13 (text)  samples: QLD
  - left.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - left.15 (text)  samples: 09:30
  - left.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - left.17 (text)  samples: 17:00
  - left.18 (text)  samples: customer service
  - left.19 (text)  samples: AU Australia
  - left.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174

TARGET
Schema right
Table right
  - right.0 (text)  samples: Shake Things Up Cocktail Basket, Bistro Chic, Catch Your Heart, Winter Harmony, Exotic Rose Orchid Vase
  - right.1 (text)  samples: UFN1516, UFN1113, UFN1137, UFN1826, UFN1351
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock
  - right.4 (text)  samples: Gift Baskets Birthday Gift Baskets, Any Occasion Spring Birthday Admin's Week I'm Sorry Flowers, Roses Valentine's Day Birthday Love and Romance, Christmas Winter Hanukkah, Roses Anniversary Orchids Love and Romance Valentine's Day I'm Sorry Flowers
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | TP |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.3 | 0.800 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.3

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none


## Case 71: LocalBusiness_bricklayersnearme.com.au × Recipe_amycaseycooks.com

- Left file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 588.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.3 | negative |
| left.0 → right.26 | negative |
| left.2 → right.10 | negative |
| left.4 → right.0 | negative |
| left.9 → right.2 | negative |
| left.9 → right.13 | positive |
| left.9 → right.16 | negative |
| left.11 → right.13 | negative |
| left.12 → right.0 | negative |
| left.13 → right.17 | negative |
| left.14 → right.6 | negative |
| left.15 → right.23 | negative |
| left.17 → right.13 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_bricklayersnearme.com.au__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Bricklayers Near Me
  - left.1 (text)  samples: 1300 032 861
  - left.2 (text)  samples: $$$
  - left.3 (number)  samples: 4217
  - left.4 (text)  samples: info@bricklayersnearme.com.au
  - left.5 (text)  samples: AU
  - left.6 (text)  samples: Benowa
  - left.7 (text)  samples: 89 Edinburgh Road
  - left.8 (number)  samples: 1
  - left.9 (number)  samples: 1
  - left.10 (number)  samples: 5
  - left.11 (number)  samples: 5
  - left.12 (number)  samples: 5
  - left.13 (text)  samples: QLD
  - left.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - left.15 (text)  samples: 09:30
  - left.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - left.17 (text)  samples: 17:00
  - left.18 (text)  samples: customer service
  - left.19 (text)  samples: AU Australia
  - left.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.0 → right.0, left.9 → right.13
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.0 → right.0, left.9 → right.13
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.9 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |
| left.16 → right.16 |  | not counted |
| left.17 → right.17 |  | not counted |
| left.18 → right.18 |  | not counted |
| left.19 → right.19 |  | not counted |
| left.20 → right.20 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.9 → right.13
- Returned but not counted (20): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.16 → right.16, left.17 → right.17, left.18 → right.18, left.19 → right.19, left.20 → right.20

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.18 | 0.605 | not counted |
| left.9 → right.16 | 0.478 | FP |
| left.10 → right.13 | 0.535 | not counted |
| left.11 → right.12 | 0.708 | not counted |
| left.12 → right.21 | 0.419 | not counted |
| left.14 → right.27 | 0.239 | not counted |
| left.15 → right.24 | 0.223 | not counted |
| left.17 → right.19 | 0.240 | not counted |
| left.20 → right.25 | 0.084 | not counted |

- True positives (0): none
- False positives (1): left.9 → right.16
- False negatives (2): left.0 → right.0, left.9 → right.13
- Returned but not counted (8): left.8 → right.18, left.10 → right.13, left.11 → right.12, left.12 → right.21, left.14 → right.27, left.15 → right.24, left.17 → right.19, left.20 → right.25

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.521 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.854 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.500 | not counted |
| left.16 → right.16 | 0.500 | not counted |
| left.17 → right.17 | 0.619 | not counted |
| left.18 → right.18 | 0.500 | not counted |
| left.19 → right.19 | 0.500 | not counted |
| left.20 → right.20 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.9 → right.13
- Returned but not counted (20): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.16 → right.16, left.17 → right.17, left.18 → right.18, left.19 → right.19, left.20 → right.20

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.4 → right.3 | 0.766 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.13 → right.13 | 0.866 | not counted |
| left.15 → right.15 | 0.866 | not counted |
| left.18 → right.18 | 0.866 | not counted |
| left.19 → right.19 | 0.866 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (1): left.9 → right.13
- Returned but not counted (10): left.1 → right.1, left.2 → right.2, left.4 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.13 → right.13, left.15 → right.15, left.18 → right.18, left.19 → right.19

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.8 → right.2 | 0.036 | not counted |
| left.9 → right.18 | 0.032 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.0 → right.0, left.9 → right.13
- Returned but not counted (2): left.8 → right.2, left.9 → right.18


## Case 72: LocalBusiness_bricklayersnearme.com.au × Recipe_contentednesscooking.com

- Left file: `test/tables/LocalBusiness_bricklayersnearme.com.au_September2020_CPA.json.gz` — 33 rows, 21 columns, 33 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 588.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.14 | negative |
| left.10 → right.13 | negative |
| left.11 → right.2 | negative |
| left.11 → right.3 | negative |
| left.11 → right.13 | positive |
| left.11 → right.22 | negative |
| left.12 → right.13 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_bricklayersnearme.com.au__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Bricklayers Near Me
  - left.1 (text)  samples: 1300 032 861
  - left.2 (text)  samples: $$$
  - left.3 (number)  samples: 4217
  - left.4 (text)  samples: info@bricklayersnearme.com.au
  - left.5 (text)  samples: AU
  - left.6 (text)  samples: Benowa
  - left.7 (text)  samples: 89 Edinburgh Road
  - left.8 (number)  samples: 1
  - left.9 (number)  samples: 1
  - left.10 (number)  samples: 5
  - left.11 (number)  samples: 5
  - left.12 (number)  samples: 5
  - left.13 (text)  samples: QLD
  - left.14 (number)  samples: -27.3819, -34.4283, -26.6064, -32.9766, -21.1427
  - left.15 (text)  samples: 09:30
  - left.16 (text)  samples: Thursday Friday Monday Tuesday Wednesday
  - left.17 (text)  samples: 17:00
  - left.18 (text)  samples: customer service
  - left.19 (text)  samples: AU Australia
  - left.20 (number)  samples: 152.712, 150.876, 152.934, 151.549, 149.174

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.11 → right.13
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.11 → right.13
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.11 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |
| left.16 → right.16 |  | not counted |
| left.17 → right.17 |  | not counted |
| left.18 → right.18 |  | not counted |
| left.19 → right.19 |  | not counted |
| left.20 → right.20 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.11 → right.13
- Returned but not counted (21): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.16 → right.16, left.17 → right.17, left.18 → right.18, left.19 → right.19, left.20 → right.20

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.27 | 0.113 | not counted |
| left.5 → right.8 | 0.055 | not counted |
| left.8 → right.14 | 0.425 | not counted |
| left.9 → right.17 | 0.265 | not counted |
| left.12 → right.13 | 0.610 | FP |
| left.14 → right.15 | 0.222 | not counted |
| left.15 → right.23 | 0.139 | not counted |
| left.17 → right.2 | 0.180 | not counted |
| left.20 → right.20 | 0.032 | not counted |

- True positives (0): none
- False positives (1): left.12 → right.13
- False negatives (1): left.11 → right.13
- Returned but not counted (8): left.1 → right.27, left.5 → right.8, left.8 → right.14, left.9 → right.17, left.14 → right.15, left.15 → right.23, left.17 → right.2, left.20 → right.20

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.537 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.525 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.563 | not counted |
| left.16 → right.16 | 0.500 | not counted |
| left.17 → right.17 | 0.500 | not counted |
| left.18 → right.18 | 0.500 | not counted |
| left.19 → right.19 | 0.500 | not counted |
| left.20 → right.20 | 0.516 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.11 → right.13
- Returned but not counted (21): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.16 → right.16, left.17 → right.17, left.18 → right.18, left.19 → right.19, left.20 → right.20

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.3 | 0.766 | not counted |
| left.2 → right.8 | 0.766 | not counted |
| left.3 → right.1 | 0.766 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.13 → right.11 | 0.766 | not counted |
| left.15 → right.13 | 0.766 | not counted |
| left.16 → right.14 | 0.766 | not counted |
| left.18 → right.18 | 0.866 | not counted |
| left.19 → right.19 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.11 → right.13
- Returned but not counted (13): left.0 → right.0, left.1 → right.3, left.2 → right.8, left.3 → right.1, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.13 → right.11, left.15 → right.13, left.16 → right.14, left.18 → right.18, left.19 → right.19

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.11 → right.13
- Returned but not counted (0): none


## Case 73: LocalBusiness_seedtechnologies.com × Person_fite.tv

- Left file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/Person_fite.tv_September2020_CPA.json.gz` — 326 rows, 12 columns, 326 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 216.
- Labeled candidates: 13, of which 2 are positives and 11 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.6 | negative |
| left.1 → right.7 | negative |
| left.2 → right.6 | negative |
| left.3 → right.4 | negative |
| left.5 → right.4 | negative |
| left.6 → right.2 | negative |
| left.6 → right.6 | positive |
| left.6 → right.8 | negative |
| left.8 → right.5 | negative |
| left.9 → right.7 | negative |
| left.11 → right.0 | negative |
| left.11 → right.3 | negative |
| left.11 → right.7 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_seedtechnologies.com__Person_fite.tv
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Seed Technologies
  - left.1 (text)  samples: (918) 742-0028
  - left.2 (text)  samples: 395 - 8000
  - left.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - left.4 (text)  samples: sales@seedtechnologies.com
  - left.5 (text)  samples: Check, Credit Card
  - left.6 (text)  samples: US
  - left.7 (text)  samples: US Dollars
  - left.8 (text)  samples: OK
  - left.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - left.10 (number)  samples: 74105
  - left.11 (text)  samples: Tulsa
  - left.12 (number)  samples: 13
  - left.13 (number)  samples: -95.964217
  - left.14 (number)  samples: 36.089208
  - left.15 (number)  samples: 5
  - left.16 (text)  samples: customer support
  - left.17 (text)  samples: Seed Technologies Service Area

TARGET
Schema right
Table right
  - right.0 (text)  samples: Yoel Romero, Mark Hunt, Luke Rockhold, Eleider Alvarez, Justin Gaethje
  - right.1 (text)  samples: Athlete
  - right.2 (text)  samples: Romero, Hunt, Rockhold, Alvarez, Gaethje
  - right.3 (text)  samples: 1977-04-30, 1974-03-23, 1984-10-17, 1984-04-08, 1988-11-14
  - right.4 (text)  samples: Soldier of God, The Super Samoan, Storm, The Highlight, No Time
  - right.5 (text)  samples: Yoel, Mark, Luke, Eleider, Justin
  - right.6 (text)  samples: United States, New Zealand, Canada, Portugal, Switzerland
  - right.7 (text)  samples: Miami, Florida, South Auckland, Auckland, San Jose, California, Montreal, Quebec, Safford, Arizona
  - right.8 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - right.9 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - right.10 (text)  samples: 178.0, 190.0, 183.0, 180.0, 165.0
  - right.11 (text)  samples: Mark G. Etess Arena, Hard Rock Hotel & Casino, Atlantic City Top Rank: Alvarez v, RITC - Rage in the Cage 164 UFC on ESPN+ 16 WSOF 19 - Gaethje vs. Palomino UFC -, Lions FC 3 - Lions Fighting Championship 3 WFCA 17 - Grand Prix Akhmat SHC 10 - , PBC: Erislandy Lara vs Greg Vendetti Minneapolis Armory, Minneapolis, Miccosukee Indian Gaming Resort, Miami Foxwoods Resort, Mashantucket Thomas & Ma
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.6 → right.6 | TP |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.11 → right.7
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.6 → right.6 | TP |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.11 → right.7
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.6 → right.6 |  | TP |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.11 → right.7
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | TP |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.11 → right.7
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.11 → right.7 | 0.053 | TP |
| left.12 → right.3 | 0.061 | not counted |
| left.15 → right.11 | 0.049 | not counted |

- True positives (1): left.11 → right.7
- False positives (0): none
- False negatives (1): left.6 → right.6
- Returned but not counted (2): left.12 → right.3, left.15 → right.11

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | TP |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.11 → right.7
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | TP |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |

- True positives (1): left.6 → right.6
- False positives (0): none
- False negatives (1): left.11 → right.7
- Returned but not counted (9): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.11 → right.11

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.6 → right.6, left.11 → right.7
- Returned but not counted (0): none


## Case 74: LocalBusiness_seedtechnologies.com × Recipe_amycaseycooks.com

- Left file: `test/tables/LocalBusiness_seedtechnologies.com_September2020_CPA.json.gz` — 25 rows, 18 columns, 25 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 504.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.13 | negative |
| left.2 → right.25 | negative |
| left.3 → right.13 | negative |
| left.12 → right.2 | negative |
| left.12 → right.13 | positive |
| left.12 → right.19 | negative |
| left.16 → right.16 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: LocalBusiness_seedtechnologies.com__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Seed Technologies
  - left.1 (text)  samples: (918) 742-0028
  - left.2 (text)  samples: 395 - 8000
  - left.3 (text)  samples: Mon - Fri - 9:00AM-5:00PM Saturday - CLOSED Sunday - CLOSED
  - left.4 (text)  samples: sales@seedtechnologies.com
  - left.5 (text)  samples: Check, Credit Card
  - left.6 (text)  samples: US
  - left.7 (text)  samples: US Dollars
  - left.8 (text)  samples: OK
  - left.9 (text)  samples: 5109 S Wheeling Ave, Suite 200
  - left.10 (number)  samples: 74105
  - left.11 (text)  samples: Tulsa
  - left.12 (number)  samples: 13
  - left.13 (number)  samples: -95.964217
  - left.14 (number)  samples: 36.089208
  - left.15 (number)  samples: 5
  - left.16 (text)  samples: customer support
  - left.17 (text)  samples: Seed Technologies Service Area

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.12 → right.13
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.12 → right.13
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.16 → right.16 |  | FP |

- True positives (0): none
- False positives (1): left.16 → right.16
- False negatives (1): left.12 → right.13
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |
| left.16 → right.16 |  | FP |
| left.17 → right.17 |  | not counted |

- True positives (0): none
- False positives (1): left.16 → right.16
- False negatives (1): left.12 → right.13
- Returned but not counted (17): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.17 → right.17

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.8 | 0.084 | not counted |
| left.6 → right.26 | 0.034 | not counted |
| left.12 → right.27 | 0.378 | not counted |
| left.14 → right.21 | 0.201 | not counted |
| left.15 → right.12 | 0.755 | not counted |
| left.17 → right.0 | 0.045 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.12 → right.13
- Returned but not counted (6): left.0 → right.8, left.6 → right.26, left.12 → right.27, left.14 → right.21, left.15 → right.12, left.17 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.535 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.500 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.500 | not counted |
| left.16 → right.16 | 0.500 | FP |
| left.17 → right.17 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.16 → right.16
- False negatives (1): left.12 → right.13
- Returned but not counted (17): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.17 → right.17

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.16 → right.16 | 0.866 | FP |
| left.17 → right.17 | 0.866 | not counted |

- True positives (0): none
- False positives (1): left.16 → right.16
- False negatives (1): left.12 → right.13
- Returned but not counted (11): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.11 → right.11, left.17 → right.17

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.12 → right.13
- Returned but not counted (0): none


## Case 75: Movie_bollywoodmdb.com × MusicAlbum_epitaph.com

- Left file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 90.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.4 | negative |
| left.1 → right.2 | negative |
| left.2 → right.0 | negative |
| left.2 → right.2 | positive |
| left.2 → right.4 | negative |
| left.3 → right.2 | negative |
| left.5 → right.1 | negative |
| left.7 → right.0 | negative |
| left.7 → right.3 | negative |
| left.7 → right.4 | positive |
| left.8 → right.2 | negative |
| left.8 → right.4 | negative |
| left.10 → right.5 | negative |
| left.12 → right.5 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Movie_bollywoodmdb.com__MusicAlbum_epitaph.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - left.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - left.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - left.3 (text)  samples: Hindi
  - left.4 (text)  samples: India
  - left.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - left.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - left.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - left.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - left.9 (text)  samples: 1.0
  - left.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - left.11 (text)  samples: 5.0
  - left.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - left.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - left.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee

TARGET
Schema right
Table right
  - right.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - right.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - right.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - right.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - right.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - right.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.2 → right.2, left.7 → right.4
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.4 | TP |

- True positives (1): left.7 → right.4
- False positives (0): none
- False negatives (1): left.2 → right.2
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.2 |  | TP |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (1): left.7 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (1): left.7 → right.4
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.048 | not counted |
| left.2 → right.2 | 0.398 | TP |
| left.10 → right.0 | 0.916 | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (1): left.7 → right.4
- Returned but not counted (2): left.0 → right.1, left.10 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.525 | not counted |
| left.1 → right.1 | 0.506 | not counted |
| left.2 → right.2 | 0.699 | TP |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (1): left.7 → right.4
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | TP |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (1): left.7 → right.4
- Returned but not counted (4): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.003 | not counted |
| left.9 → right.5 | 0.011 | not counted |
| left.10 → right.0 | 1.000 | not counted |
| left.11 → right.4 | 0.004 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.2 → right.2, left.7 → right.4
- Returned but not counted (4): left.0 → right.1, left.9 → right.5, left.10 → right.0, left.11 → right.4


## Case 76: Movie_bollywoodmdb.com × MusicAlbum_linga.org

- Left file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_linga.org_September2020_CPA.json.gz` — 24 rows, 6 columns, 24 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 90.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.2 | negative |
| left.0 → right.5 | negative |
| left.4 → right.5 | negative |
| left.7 → right.1 | negative |
| left.7 → right.3 | negative |
| left.7 → right.5 | positive |
| left.8 → right.5 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Movie_bollywoodmdb.com__MusicAlbum_linga.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - left.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - left.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - left.3 (text)  samples: Hindi
  - left.4 (text)  samples: India
  - left.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - left.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - left.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - left.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - left.9 (text)  samples: 1.0
  - left.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - left.11 (text)  samples: 5.0
  - left.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - left.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - left.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee

TARGET
Schema right
Table right
  - right.0 (text)  samples: Selections, Glory, ancient gates, Christmas Hymns, Amazing Grace
  - right.1 (number)  samples: 9, 10, 13, 18, 19
  - right.2 (text)  samples: Walk the world All Creation Sing Remain You Rescue love like rain Great things H, Higer higher One thing The Risen Son Confidence God Is So Good Jehovah Follow me, King Give Us Peace temple meditation David's Tent Remove the Veil Ancient Gates , Good King Wenceslas Joy to the World Sleigh Ride What Child Is This Away in a Ma, His Name Will Shine How I Got Over I Wish By Your Side Jesus Into my soul When I
  - right.3 (text)  samples: https://tranem.linga.org/320/music-album, https://tranem.linga.org/344/music-album, https://tranem.linga.org/233/music-album, https://tranem.linga.org/298/music-album, https://tranem.linga.org/351/music-album
  - right.4 (text)  samples: Christmas Collection, Praise & Worship, Hillsongs, Barnabasfund, Bill Drake
  - right.5 (text)  samples: PT04M15S PT04M19S PT04M54S PT03M53S PT06M49S PT04M17S PT03M51S PT04M45S PT05M25S, PT184MS PT248MS PT182MS PT241MS PT185MS PT243MS PT129MS PT184MS PT123MS PT249MS, PT06M07S PT04M49S PT02M50S PT06M34S PT04M31S PT06M44S PT04M55S PT05M58S PT07M34S, PT02M57S PT02M10S PT02M34S PT02M56S PT02M58S PT03M41S PT02M11S PT03M14S PT03M31S, PT244MS PT246MS PT120MS PT188MS PT180MS PT183MS PT182MS PT121MS PT189MS PT122MS
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.5
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.7 → right.5 | TP |

- True positives (1): left.7 → right.5
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.5
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.5
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.020 | not counted |
| left.10 → right.1 | 0.370 | not counted |
| left.11 → right.2 | 0.032 | not counted |
| left.13 → right.4 | 0.002 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.5
- Returned but not counted (4): left.0 → right.0, left.10 → right.1, left.11 → right.2, left.13 → right.4

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.510 | not counted |
| left.1 → right.1 | 0.558 | not counted |
| left.2 → right.2 | 0.501 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.5
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.2 | 0.800 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.5
- Returned but not counted (5): left.0 → right.0, left.1 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.4 | 0.111 | not counted |
| left.4 → right.0 | 0.040 | not counted |
| left.9 → right.1 | 0.083 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.7 → right.5
- Returned but not counted (3): left.3 → right.4, left.4 → right.0, left.9 → right.1


## Case 77: Movie_bollywoodmdb.com × MusicRecording_fourfreshmen.com

- Left file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 75.
- Labeled candidates: 13, of which 2 are positives and 11 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.1 → right.4 | negative |
| left.2 → right.0 | negative |
| left.2 → right.3 | negative |
| left.2 → right.4 | positive |
| left.3 → right.3 | negative |
| left.5 → right.3 | negative |
| left.7 → right.0 | negative |
| left.7 → right.1 | positive |
| left.7 → right.4 | negative |
| left.8 → right.1 | negative |
| left.9 → right.4 | negative |
| left.13 → right.2 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Movie_bollywoodmdb.com__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - left.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - left.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - left.3 (text)  samples: Hindi
  - left.4 (text)  samples: India
  - left.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - left.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - left.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - left.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - left.9 (text)  samples: 1.0
  - left.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - left.11 (text)  samples: 5.0
  - left.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - left.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - left.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.6 → right.2 | not counted |
| left.7 → right.1 | TP |

- True positives (1): left.7 → right.1
- False positives (0): none
- False negatives (1): left.2 → right.4
- Returned but not counted (2): left.0 → right.0, left.6 → right.2

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.2 → right.4 | TP |
| left.7 → right.1 | TP |

- True positives (2): left.2 → right.4, left.7 → right.1
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | FP |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.2 → right.4, left.7 → right.1
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.2 → right.4, left.7 → right.1
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.010 | not counted |
| left.2 → right.4 | 0.062 | TP |

- True positives (1): left.2 → right.4
- False positives (0): none
- False negatives (1): left.7 → right.1
- Returned but not counted (1): left.0 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.505 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.2 → right.4, left.7 → right.1
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | FP |
| left.4 → right.2 | 0.800 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.2 → right.4, left.7 → right.1
- Returned but not counted (3): left.0 → right.0, left.1 → right.1, left.4 → right.2

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.2 → right.4, left.7 → right.1
- Returned but not counted (0): none


## Case 78: Movie_bollywoodmdb.com × Recipe_amycaseycooks.com

- Left file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 420.
- Labeled candidates: 21, of which 3 are positives and 18 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.3 | negative |
| left.0 → right.26 | negative |
| left.2 → right.2 | negative |
| left.2 → right.4 | positive |
| left.2 → right.25 | negative |
| left.3 → right.24 | negative |
| left.6 → right.12 | negative |
| left.7 → right.0 | negative |
| left.7 → right.4 | negative |
| left.7 → right.8 | negative |
| left.8 → right.2 | negative |
| left.8 → right.4 | negative |
| left.8 → right.12 | positive |
| left.8 → right.16 | negative |
| left.10 → right.4 | negative |
| left.11 → right.5 | negative |
| left.11 → right.11 | negative |
| left.11 → right.12 | negative |
| left.12 → right.0 | negative |
| left.14 → right.24 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Movie_bollywoodmdb.com__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - left.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - left.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - left.3 (text)  samples: Hindi
  - left.4 (text)  samples: India
  - left.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - left.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - left.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - left.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - left.9 (text)  samples: 1.0
  - left.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - left.11 (text)  samples: 5.0
  - left.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - left.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - left.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (3): left.0 → right.0, left.2 → right.4, left.8 → right.12
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.7 → right.3 | not counted |
| left.8 → right.12 | TP |

- True positives (1): left.8 → right.12
- False positives (0): none
- False negatives (2): left.0 → right.0, left.2 → right.4
- Returned but not counted (1): left.7 → right.3

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.2 → right.2 |  | FP |
| left.11 → right.11 |  | FP |

- True positives (1): left.0 → right.0
- False positives (2): left.2 → right.2, left.11 → right.11
- False negatives (2): left.2 → right.4, left.8 → right.12
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | FP |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | FP |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (2): left.2 → right.2, left.11 → right.11
- False negatives (2): left.2 → right.4, left.8 → right.12
- Returned but not counted (12): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.5 → right.4 | 0.364 | not counted |
| left.7 → right.23 | 0.418 | not counted |
| left.8 → right.19 | 0.700 | not counted |
| left.9 → right.13 | 0.948 | not counted |
| left.10 → right.16 | 0.610 | not counted |
| left.11 → right.12 | 1.000 | FP |
| left.12 → right.0 | 0.013 | FP |

- True positives (0): none
- False positives (2): left.11 → right.12, left.12 → right.0
- False negatives (3): left.0 → right.0, left.2 → right.4, left.8 → right.12
- Returned but not counted (5): left.5 → right.4, left.7 → right.23, left.8 → right.19, left.9 → right.13, left.10 → right.16

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.506 | TP |
| left.1 → right.1 | 0.508 | not counted |
| left.2 → right.2 | 0.547 | FP |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.537 | not counted |
| left.11 → right.11 | 0.500 | FP |
| left.12 → right.12 | 0.500 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (2): left.2 → right.2, left.11 → right.11
- False negatives (2): left.2 → right.4, left.8 → right.12
- Returned but not counted (12): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.4 | 0.766 | TP |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.2 | 0.766 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | FP |
| left.12 → right.12 | 0.866 | not counted |
| left.13 → right.13 | 0.866 | not counted |
| left.14 → right.14 | 0.866 | not counted |

- True positives (2): left.0 → right.0, left.2 → right.4
- False positives (1): left.11 → right.11
- False negatives (1): left.8 → right.12
- Returned but not counted (12): left.1 → right.1, left.3 → right.3, left.4 → right.2, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.18 | 0.006 | not counted |
| left.2 → right.23 | 0.005 | not counted |
| left.3 → right.20 | 0.200 | not counted |
| left.4 → right.22 | 0.200 | not counted |
| left.5 → right.9 | 0.007 | not counted |
| left.6 → right.7 | 0.010 | not counted |
| left.7 → right.26 | 0.018 | not counted |
| left.8 → right.3 | 0.034 | not counted |
| left.9 → right.13 | 1.000 | not counted |
| left.10 → right.15 | 0.542 | not counted |
| left.11 → right.12 | 1.000 | FP |
| left.12 → right.16 | 0.009 | not counted |
| left.14 → right.6 | 0.012 | not counted |

- True positives (0): none
- False positives (1): left.11 → right.12
- False negatives (3): left.0 → right.0, left.2 → right.4, left.8 → right.12
- Returned but not counted (12): left.1 → right.18, left.2 → right.23, left.3 → right.20, left.4 → right.22, left.5 → right.9, left.6 → right.7, left.7 → right.26, left.8 → right.3, left.9 → right.13, left.10 → right.15, left.12 → right.16, left.14 → right.6


## Case 79: Movie_bollywoodmdb.com × Recipe_contentednesscooking.com

- Left file: `test/tables/Movie_bollywoodmdb.com_September2020_CPA.json.gz` — 227 rows, 15 columns, 227 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 420.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.2 → right.2 | positive |
| left.2 → right.3 | negative |
| left.2 → right.22 | negative |
| left.2 → right.23 | negative |
| left.7 → right.2 | negative |
| left.8 → right.2 | negative |
| left.11 → right.7 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Movie_bollywoodmdb.com__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Kuldip Patwal: I Didn't Do It!, ABCD - Any Body Can Dance, ABCD - Any Body Can Dance 2, Tujhe Meri Kasam, Jab Tak Hai Jaan
  - left.1 (text)  samples: 2019-10-27T10:54:58+00:00, 1999-01-01T00:00:00+00:00, 2018-10-21T18:13:26+00:00, 2017-03-09T11:31:16+00:00, 2020-08-29T11:35:21+00:00
  - left.2 (text)  samples: 02 February, 2018, 08 February, 2013, 19 June, 2015, 03 January, 2003, 13 November, 2012
  - left.3 (text)  samples: Hindi
  - left.4 (text)  samples: India
  - left.5 (text)  samples: 2019-10-25T14:32:58+00:00, 2013-06-07T03:21:01+00:00, 2018-08-15T17:04:43+00:00, 2017-04-07T12:06:12+00:00, 2020-08-28T23:31:23+00:00
  - left.6 (text)  samples: Remy Kohli, Remo D'Souza, K. Vijaya Bhaskar, Yash Chopra, Ali Abbas Zafar
  - left.7 (text)  samples: 2 hrs 22 mins, 2 hrs 33 mins, 2 hrs 14 mins, 1 hrs 52 mins, 2 hrs 29 mins
  - left.8 (text)  samples: 3.6/5, 3.3/5, 3.5/5, 2.8/5, 4/5
  - left.9 (text)  samples: 1.0
  - left.10 (text)  samples: 27.0, 15.0, 2.0, 5.0, 1.0
  - left.11 (text)  samples: 5.0
  - left.12 (text)  samples: Fox Star Studios Nadiadwala Grandson Entertainment, Excel Entertainment, Zee Studios Dharma Productions, Purple Pebble Pictures RSVP Roy Kapur Films, Yoodlee Films
  - left.13 (text)  samples: Gulshan Devaiah Deepak Dobriyal Parvin Dabas, Prabhu Deva Kay Kay Menon Salman Yusuff Khan, Prabhu Deva Shraddha Kapoor Varun Dhawan, Genelia D'Souza Shriya Saran Riteish Deshmukh, Katrina Kaif Shah Rukh Khan Anushka Sharma
  - left.14 (text)  samples: Sajid Nadiadwala Sara Bodinar, Rajkumar Santoshi, Suman Ganguli, Sharan Sharma Nikhil Mehrotra, Abhishek Chatterjee

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.2
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.2
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.2 |  | TP |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.23 | 0.196 | not counted |
| left.5 → right.2 | 0.337 | not counted |
| left.7 → right.15 | 0.408 | not counted |
| left.8 → right.1 | 0.613 | not counted |
| left.9 → right.14 | 0.808 | not counted |
| left.10 → right.21 | 0.487 | not counted |
| left.11 → right.13 | 0.876 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.2
- Returned but not counted (7): left.1 → right.23, left.5 → right.2, left.7 → right.15, left.8 → right.1, left.9 → right.14, left.10 → right.21, left.11 → right.13

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.506 | not counted |
| left.1 → right.1 | 0.527 | not counted |
| left.2 → right.2 | 0.615 | TP |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.500 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.575 | not counted |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.509 | not counted |
| left.13 → right.13 | 0.500 | not counted |
| left.14 → right.14 | 0.500 | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (14): left.0 → right.0, left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | TP |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | not counted |
| left.8 → right.8 | 0.866 | not counted |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | not counted |
| left.11 → right.11 | 0.866 | not counted |
| left.12 → right.12 | 0.866 | not counted |
| left.13 → right.16 | 0.766 | not counted |
| left.14 → right.17 | 0.766 | not counted |

- True positives (1): left.2 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (13): left.0 → right.0, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11, left.12 → right.12, left.13 → right.16, left.14 → right.17

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.9 | 0.043 | not counted |
| left.4 → right.7 | 0.065 | not counted |
| left.7 → right.6 | 0.010 | not counted |
| left.8 → right.17 | 0.023 | not counted |
| left.9 → right.14 | 1.000 | not counted |
| left.10 → right.13 | 0.500 | not counted |
| left.11 → right.11 | 0.333 | not counted |
| left.14 → right.8 | 0.007 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.2 → right.2
- Returned but not counted (8): left.3 → right.9, left.4 → right.7, left.7 → right.6, left.8 → right.17, left.9 → right.14, left.10 → right.13, left.11 → right.11, left.14 → right.8


## Case 80: MusicAlbum_epitaph.com × MusicAlbum_linga.org

- Left file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Right file: `test/tables/MusicAlbum_linga.org_September2020_CPA.json.gz` — 24 rows, 6 columns, 24 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 36.
- Labeled candidates: 25, of which 4 are positives and 21 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | positive |
| left.0 → right.3 | negative |
| left.0 → right.4 | negative |
| left.0 → right.5 | negative |
| left.1 → right.2 | negative |
| left.1 → right.4 | negative |
| left.1 → right.5 | negative |
| left.2 → right.1 | negative |
| left.2 → right.2 | negative |
| left.2 → right.3 | negative |
| left.2 → right.4 | negative |
| left.2 → right.5 | negative |
| left.3 → right.2 | negative |
| left.3 → right.3 | positive |
| left.3 → right.4 | negative |
| left.3 → right.5 | negative |
| left.4 → right.0 | negative |
| left.4 → right.1 | negative |
| left.4 → right.2 | negative |
| left.4 → right.3 | negative |
| left.4 → right.5 | positive |
| left.5 → right.0 | negative |
| left.5 → right.2 | negative |
| left.5 → right.3 | negative |
| left.5 → right.4 | positive |

### User prompt sent to Gemini and to Groq

```text
Case: MusicAlbum_epitaph.com__MusicAlbum_linga.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - left.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - left.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - left.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - left.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - left.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch

TARGET
Schema right
Table right
  - right.0 (text)  samples: Selections, Glory, ancient gates, Christmas Hymns, Amazing Grace
  - right.1 (number)  samples: 9, 10, 13, 18, 19
  - right.2 (text)  samples: Walk the world All Creation Sing Remain You Rescue love like rain Great things H, Higer higher One thing The Risen Son Confidence God Is So Good Jehovah Follow me, King Give Us Peace temple meditation David's Tent Remove the Veil Ancient Gates , Good King Wenceslas Joy to the World Sleigh Ride What Child Is This Away in a Ma, His Name Will Shine How I Got Over I Wish By Your Side Jesus Into my soul When I
  - right.3 (text)  samples: https://tranem.linga.org/320/music-album, https://tranem.linga.org/344/music-album, https://tranem.linga.org/233/music-album, https://tranem.linga.org/298/music-album, https://tranem.linga.org/351/music-album
  - right.4 (text)  samples: Christmas Collection, Praise & Worship, Hillsongs, Barnabasfund, Bill Drake
  - right.5 (text)  samples: PT04M15S PT04M19S PT04M54S PT03M53S PT06M49S PT04M17S PT03M51S PT04M45S PT05M25S, PT184MS PT248MS PT182MS PT241MS PT185MS PT243MS PT129MS PT184MS PT123MS PT249MS, PT06M07S PT04M49S PT02M50S PT06M34S PT04M31S PT06M44S PT04M55S PT05M58S PT07M34S, PT02M57S PT02M10S PT02M34S PT02M56S PT02M58S PT03M41S PT02M11S PT03M14S PT03M31S, PT244MS PT246MS PT120MS PT188MS PT180MS PT183MS PT182MS PT121MS PT189MS PT122MS
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | TP |
| left.1 → right.0 | not counted |
| left.3 → right.3 | TP |
| left.4 → right.5 | TP |

- True positives (3): left.0 → right.1, left.3 → right.3, left.4 → right.5
- False positives (0): none
- False negatives (1): left.5 → right.4
- Returned but not counted (1): left.1 → right.0

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.1 | TP |
| left.1 → right.2 | FP |
| left.3 → right.3 | TP |
| left.4 → right.5 | TP |

- True positives (3): left.0 → right.1, left.3 → right.3, left.4 → right.5
- False positives (1): left.1 → right.2
- False negatives (1): left.5 → right.4
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.2 |  | FP |
| left.3 → right.3 |  | TP |

- True positives (1): left.3 → right.3
- False positives (1): left.2 → right.2
- False negatives (3): left.0 → right.1, left.4 → right.5, left.5 → right.4
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | FP |
| left.3 → right.3 |  | TP |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (1): left.3 → right.3
- False positives (1): left.2 → right.2
- False negatives (3): left.0 → right.1, left.4 → right.5, left.5 → right.4
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.622 | TP |
| left.1 → right.2 | 0.038 | FP |
| left.3 → right.0 | 0.017 | not counted |
| left.5 → right.3 | 0.018 | FP |

- True positives (1): left.0 → right.1
- False positives (2): left.1 → right.2, left.5 → right.3
- False negatives (3): left.3 → right.3, left.4 → right.5, left.5 → right.4
- Returned but not counted (1): left.3 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.507 | not counted |
| left.2 → right.2 | 0.500 | FP |
| left.3 → right.3 | 0.504 | TP |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (1): left.3 → right.3
- False positives (1): left.2 → right.2
- False negatives (3): left.0 → right.1, left.4 → right.5, left.5 → right.4
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.0 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | TP |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.5 | 0.866 | not counted |

- True positives (1): left.3 → right.3
- False positives (0): none
- False negatives (3): left.0 → right.1, left.4 → right.5, left.5 → right.4
- Returned but not counted (3): left.1 → right.0, left.4 → right.4, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.034 | FP |
| left.4 → right.5 | 0.564 | TP |
| left.5 → right.0 | 0.009 | FP |

- True positives (1): left.4 → right.5
- False positives (2): left.0 → right.4, left.5 → right.0
- False negatives (3): left.0 → right.1, left.3 → right.3, left.5 → right.4
- Returned but not counted (0): none


## Case 81: MusicAlbum_epitaph.com × MusicRecording_fourfreshmen.com

- Left file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 30.
- Labeled candidates: 19, of which 3 are positives and 16 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | negative |
| left.0 → right.1 | negative |
| left.0 → right.2 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | positive |
| left.1 → right.2 | negative |
| left.1 → right.3 | negative |
| left.1 → right.4 | negative |
| left.2 → right.0 | negative |
| left.2 → right.1 | negative |
| left.3 → right.0 | negative |
| left.3 → right.1 | negative |
| left.3 → right.2 | negative |
| left.4 → right.0 | negative |
| left.4 → right.1 | positive |
| left.4 → right.4 | negative |
| left.5 → right.0 | negative |
| left.5 → right.2 | positive |
| left.5 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: MusicAlbum_epitaph.com__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - left.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - left.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - left.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - left.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - left.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.0 | TP |
| left.2 → right.4 | not counted |
| left.4 → right.1 | TP |
| left.5 → right.2 | TP |

- True positives (3): left.1 → right.0, left.4 → right.1, left.5 → right.2
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.2 → right.4

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.0 | TP |
| left.2 → right.4 | not counted |
| left.4 → right.1 | TP |
| left.5 → right.3 | not counted |

- True positives (2): left.1 → right.0, left.4 → right.1
- False positives (0): none
- False negatives (1): left.5 → right.2
- Returned but not counted (2): left.2 → right.4, left.5 → right.3

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (2): left.0 → right.0, left.4 → right.4
- False negatives (3): left.1 → right.0, left.4 → right.1, left.5 → right.2
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | FP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (2): left.0 → right.0, left.4 → right.4
- False negatives (3): left.1 → right.0, left.4 → right.1, left.5 → right.2
- Returned but not counted (3): left.1 → right.1, left.2 → right.2, left.3 → right.3

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.2 | 0.014 | FP |
| left.2 → right.4 | 0.072 | not counted |
| left.3 → right.3 | 0.014 | not counted |
| left.4 → right.1 | 0.157 | TP |
| left.5 → right.0 | 0.011 | FP |

- True positives (1): left.4 → right.1
- False positives (2): left.1 → right.2, left.5 → right.0
- False negatives (2): left.1 → right.0, left.5 → right.2
- Returned but not counted (2): left.2 → right.4, left.3 → right.3

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | FP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.507 | not counted |
| left.4 → right.4 | 0.500 | FP |

- True positives (0): none
- False positives (2): left.0 → right.0, left.4 → right.4
- False negatives (3): left.1 → right.0, left.4 → right.1, left.5 → right.2
- Returned but not counted (3): left.1 → right.1, left.2 → right.2, left.3 → right.3

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.0 | 0.766 | FP |
| left.5 → right.2 | 0.766 | TP |

- True positives (1): left.5 → right.2
- False positives (1): left.4 → right.0
- False negatives (2): left.1 → right.0, left.4 → right.1
- Returned but not counted (2): left.1 → right.1, left.3 → right.3

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.3 | 0.002 | FP |
| left.4 → right.1 | 0.078 | TP |

- True positives (1): left.4 → right.1
- False positives (1): left.1 → right.3
- False negatives (2): left.1 → right.0, left.5 → right.2
- Returned but not counted (0): none


## Case 82: MusicAlbum_epitaph.com × Product_flowers-idaho.com

- Left file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Right file: `test/tables/Product_flowers-idaho.com_September2020_CPA.json.gz` — 333 rows, 5 columns, 333 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 30.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.0 | positive |
| left.1 → right.3 | negative |
| left.1 → right.4 | negative |
| left.2 → right.1 | negative |
| left.3 → right.0 | negative |
| left.4 → right.0 | negative |
| left.5 → right.3 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: MusicAlbum_epitaph.com__Product_flowers-idaho.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - left.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - left.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - left.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - left.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - left.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch

TARGET
Schema right
Table right
  - right.0 (text)  samples: Shake Things Up Cocktail Basket, Bistro Chic, Catch Your Heart, Winter Harmony, Exotic Rose Orchid Vase
  - right.1 (text)  samples: UFN1516, UFN1113, UFN1137, UFN1826, UFN1351
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock
  - right.4 (text)  samples: Gift Baskets Birthday Gift Baskets, Any Occasion Spring Birthday Admin's Week I'm Sorry Flowers, Roses Valentine's Day Birthday Love and Romance, Christmas Winter Hanukkah, Roses Anniversary Orchids Love and Romance Valentine's Day I'm Sorry Flowers
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.4 | 0.080 | FP |
| left.3 → right.0 | 0.080 | FP |

- True positives (0): none
- False positives (2): left.1 → right.4, left.3 → right.0
- False negatives (1): left.1 → right.0
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |
| left.5 → right.0 | 0.766 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (4): left.1 → right.1, left.3 → right.3, left.4 → right.4, left.5 → right.0

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.0 | 0.009 | TP |

- True positives (1): left.1 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none


## Case 83: MusicAlbum_epitaph.com × Recipe_amycaseycooks.com

- Left file: `test/tables/MusicAlbum_epitaph.com_September2020_CPA.json.gz` — 564 rows, 6 columns, 564 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 168.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.1 → right.0 | positive |
| left.1 → right.3 | negative |
| left.1 → right.10 | negative |
| left.2 → right.18 | negative |
| left.3 → right.0 | negative |
| left.4 → right.0 | negative |
| left.4 → right.9 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: MusicAlbum_epitaph.com__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: 15.0, 1.0, 11.0, 12.0, 14.0
  - left.1 (text)  samples: Slow Motion Riot, Say It Out Loud, Skeleton Coast, Stoned, Alone (Single), Haven't Been Myself
  - left.2 (text)  samples: 2008-07-22, 2016-06-24, 2020-07-17, 2017-11-14, 2016-09-23
  - left.3 (text)  samples: http://epitaph.com/artists/98-mute/release/slow-motion-riot, http://epitaph.com/artists/the-interrupters/release/say-it-out-loud, http://epitaph.com/artists/the-lawrence-arms/release/skeleton-coast, http://epitaph.com/artists/teenage-wrist/release/stoned-alone-single, http://epitaph.com/artists/too-close-to-touch/release/too-close-to-touch-announc
  - left.4 (text)  samples: PT3M08S PT3M14S PT2M43S PT2M54S PT2M43S PT3M22S PT3M27S PT3M26S PT3M22S PT3M23S , PT3M09S, PT4M02S PT4M30S PT3M36S PT3M44S PT3M55S PT3M50S PT3M36S PT3M50S PT4M05S PT3M32S , PT4M20S PT5M16S PT1M54S PT0M25S PT2M38S PT4M07S PT4M24S PT3M17S PT1M01S PT3M27S , PT3M19S PT3M59S PT1M46S PT3M21S PT2M10S PT3M54S PT1M14S PT2M49S PT2M54S PT1M53S 
  - left.5 (text)  samples: The Interrupters, Every Time I Die, Armstrong, Tim, Bad Religion, Too Close To Touch

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.2 → right.4 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (1): left.2 → right.4

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.2 → right.4 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (1): left.2 → right.4

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.23 | 0.568 | not counted |
| left.1 → right.8 | 0.021 | not counted |
| left.2 → right.4 | 0.493 | not counted |
| left.3 → right.26 | 0.018 | not counted |
| left.5 → right.7 | 0.061 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (5): left.0 → right.23, left.1 → right.8, left.2 → right.4, left.3 → right.26, left.5 → right.7

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.510 | not counted |
| left.2 → right.2 | 0.581 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (6): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.4 | 0.800 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.15 | 0.700 | not counted |
| left.3 → right.3 | 0.900 | not counted |
| left.4 → right.0 | 0.800 | FP |
| left.5 → right.5 | 0.900 | not counted |

- True positives (0): none
- False positives (1): left.4 → right.0
- False negatives (1): left.1 → right.0
- Returned but not counted (5): left.0 → right.4, left.1 → right.1, left.2 → right.15, left.3 → right.3, left.5 → right.5

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.13 | 1.000 | not counted |
| left.1 → right.18 | 0.002 | not counted |
| left.2 → right.4 | 0.811 | not counted |
| left.4 → right.20 | 0.004 | not counted |
| left.5 → right.12 | 0.011 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.0
- Returned but not counted (5): left.0 → right.13, left.1 → right.18, left.2 → right.4, left.4 → right.20, left.5 → right.12


## Case 84: MusicAlbum_linga.org × MusicRecording_fourfreshmen.com

- Left file: `test/tables/MusicAlbum_linga.org_September2020_CPA.json.gz` — 24 rows, 6 columns, 24 rows passed to the classical matchers.
- Right file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 30.
- Labeled candidates: 14, of which 2 are positives and 12 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.0 → right.2 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | negative |
| left.1 → right.3 | negative |
| left.3 → right.1 | negative |
| left.3 → right.2 | negative |
| left.3 → right.3 | negative |
| left.4 → right.0 | negative |
| left.4 → right.2 | positive |
| left.4 → right.4 | negative |
| left.5 → right.0 | negative |
| left.5 → right.1 | positive |
| left.5 → right.4 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: MusicAlbum_linga.org__MusicRecording_fourfreshmen.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Selections, Glory, ancient gates, Christmas Hymns, Amazing Grace
  - left.1 (number)  samples: 9, 10, 13, 18, 19
  - left.2 (text)  samples: Walk the world All Creation Sing Remain You Rescue love like rain Great things H, Higer higher One thing The Risen Son Confidence God Is So Good Jehovah Follow me, King Give Us Peace temple meditation David's Tent Remove the Veil Ancient Gates , Good King Wenceslas Joy to the World Sleigh Ride What Child Is This Away in a Ma, His Name Will Shine How I Got Over I Wish By Your Side Jesus Into my soul When I
  - left.3 (text)  samples: https://tranem.linga.org/320/music-album, https://tranem.linga.org/344/music-album, https://tranem.linga.org/233/music-album, https://tranem.linga.org/298/music-album, https://tranem.linga.org/351/music-album
  - left.4 (text)  samples: Christmas Collection, Praise & Worship, Hillsongs, Barnabasfund, Bill Drake
  - left.5 (text)  samples: PT04M15S PT04M19S PT04M54S PT03M53S PT06M49S PT04M17S PT03M51S PT04M45S PT05M25S, PT184MS PT248MS PT182MS PT241MS PT185MS PT243MS PT129MS PT184MS PT123MS PT249MS, PT06M07S PT04M49S PT02M50S PT06M34S PT04M31S PT06M44S PT04M55S PT05M58S PT07M34S, PT02M57S PT02M10S PT02M34S PT02M56S PT02M58S PT03M41S PT02M11S PT03M14S PT03M31S, PT244MS PT246MS PT120MS PT188MS PT180MS PT183MS PT182MS PT121MS PT189MS PT122MS

TARGET
Schema right
Table right
  - right.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - right.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - right.2 (text)  samples: The Four Freshmen
  - right.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - right.4 (number)  samples: 2015, 2014
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.5 → right.1 | TP |

- True positives (1): left.5 → right.1
- False positives (0): none
- False negatives (1): left.4 → right.2
- Returned but not counted (1): left.0 → right.0

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.4 → right.3 | not counted |
| left.5 → right.1 | TP |

- True positives (1): left.5 → right.1
- False positives (0): none
- False negatives (1): left.4 → right.2
- Returned but not counted (2): left.0 → right.0, left.4 → right.3

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (2): left.3 → right.3, left.4 → right.4
- False negatives (2): left.4 → right.2, left.5 → right.1
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | FP |
| left.4 → right.4 |  | FP |

- True positives (0): none
- False positives (2): left.3 → right.3, left.4 → right.4
- False negatives (2): left.4 → right.2, left.5 → right.1
- Returned but not counted (3): left.0 → right.0, left.1 → right.1, left.2 → right.2

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.0 | 0.057 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.2, left.5 → right.1
- Returned but not counted (1): left.2 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.514 | not counted |
| left.3 → right.3 | 0.500 | FP |
| left.4 → right.4 | 0.500 | FP |

- True positives (0): none
- False positives (2): left.3 → right.3, left.4 → right.4
- False negatives (2): left.4 → right.2, left.5 → right.1
- Returned but not counted (3): left.0 → right.0, left.1 → right.1, left.2 → right.2

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.4 | 0.766 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | FP |
| left.4 → right.1 | 0.766 | not counted |

- True positives (0): none
- False positives (1): left.3 → right.3
- False negatives (2): left.4 → right.2, left.5 → right.1
- Returned but not counted (4): left.0 → right.0, left.1 → right.4, left.2 → right.2, left.4 → right.1

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (2): left.4 → right.2, left.5 → right.1
- Returned but not counted (0): none


## Case 85: MusicRecording_fourfreshmen.com × Product_danvilleflorist.org

- Left file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Right file: `test/tables/Product_danvilleflorist.org_September2020_CPA.json.gz` — 85 rows, 5 columns, 85 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 25.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.1 | negative |
| left.0 → right.4 | negative |
| left.2 → right.0 | negative |
| left.2 → right.4 | negative |
| left.3 → right.0 | negative |
| left.4 → right.0 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: MusicRecording_fourfreshmen.com__Product_danvilleflorist.org
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - left.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - left.2 (text)  samples: The Four Freshmen
  - left.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - left.4 (number)  samples: 2015, 2014

TARGET
Schema right
Table right
  - right.0 (text)  samples: Enduring Love Wreath, Unstoppable Romance, Romance Medley, Peace Lily Plant, Cupid's Arrow
  - right.1 (text)  samples: Sympathy and Funeral, Roses Red Birthday for Her Premium Collection Anniversary Love and Romance Valen, Birthday for Her Anniversary Purple Love and Romance Valentine's Day, Green Plants Sympathy and Funeral Business Gifting Lilies Blooming Plants, Pink Valentine's Day Anniversary Love and Romance
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock, OutOfStock
  - right.4 (text)  samples: UFN1188, UFN0991, UFN1861S, UFN1606, UFN1138S
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.1 | 0.098 | FP |

- True positives (0): none
- False positives (1): left.0 → right.1
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.514 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | TP |
| left.1 → right.1 | 0.866 | not counted |
| left.2 → right.2 | 0.866 | not counted |
| left.3 → right.3 | 0.866 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (3): left.1 → right.1, left.2 → right.2, left.3 → right.3

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none


## Case 86: MusicRecording_fourfreshmen.com × Recipe_amycaseycooks.com

- Left file: `test/tables/MusicRecording_fourfreshmen.com_September2020_CPA.json.gz` — 19 rows, 5 columns, 19 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 140.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.4 | negative |
| left.0 → right.27 | negative |
| left.3 → right.4 | negative |
| left.3 → right.9 | negative |
| left.4 → right.2 | negative |
| left.4 → right.4 | positive |
| left.4 → right.22 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: MusicRecording_fourfreshmen.com__Recipe_amycaseycooks.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Stompin' At The Savoy, It's A Blue World, So Danco Samba, Cold, Cold Heart, Now You Know
  - left.1 (text)  samples: PT5M4S, PT3M16S, PT5M6S, PT2M44S, PT3M22S
  - left.2 (text)  samples: The Four Freshmen
  - left.3 (text)  samples: Four Freshmen and Friends, Live at the Franklin Theatre
  - left.4 (number)  samples: 2015, 2014

TARGET
Schema right
Table right
  - right.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - right.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - right.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - right.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - right.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - right.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - right.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - right.7 (text)  samples: American, French, Thai, Irish, Cuban
  - right.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - right.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - right.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - right.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - right.12 (text)  samples: 5.0
  - right.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - right.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - right.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - right.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - right.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - right.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - right.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - right.20 (text)  samples: 0 g, ~, ) g
  - right.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - right.22 (text)  samples: 0 g, ~, 0 G
  - right.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - right.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - right.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - right.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - right.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.1 → right.3 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (1): left.1 → right.3

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.3 | not counted |
| left.2 → right.11 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (3): left.0 → right.0, left.1 → right.3, left.2 → right.11

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.4 |  | TP |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | TP |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.26 | 0.048 | not counted |
| left.4 → right.4 | 0.083 | TP |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.26

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.509 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.542 | TP |

- True positives (1): left.4 → right.4
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | not counted |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.3 → right.3 | 0.900 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (4): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.3 | 0.080 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.4
- Returned but not counted (1): left.1 → right.3


## Case 87: Person_fite.tv × Product_flowers-idaho.com

- Left file: `test/tables/Person_fite.tv_September2020_CPA.json.gz` — 326 rows, 12 columns, 326 rows passed to the classical matchers.
- Right file: `test/tables/Product_flowers-idaho.com_September2020_CPA.json.gz` — 333 rows, 5 columns, 333 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 60.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.3 | negative |
| left.0 → right.4 | negative |
| left.3 → right.0 | negative |
| left.8 → right.1 | negative |
| left.9 → right.2 | negative |
| left.11 → right.0 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Person_fite.tv__Product_flowers-idaho.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Yoel Romero, Mark Hunt, Luke Rockhold, Eleider Alvarez, Justin Gaethje
  - left.1 (text)  samples: Athlete
  - left.2 (text)  samples: Romero, Hunt, Rockhold, Alvarez, Gaethje
  - left.3 (text)  samples: 1977-04-30, 1974-03-23, 1984-10-17, 1984-04-08, 1988-11-14
  - left.4 (text)  samples: Soldier of God, The Super Samoan, Storm, The Highlight, No Time
  - left.5 (text)  samples: Yoel, Mark, Luke, Eleider, Justin
  - left.6 (text)  samples: United States, New Zealand, Canada, Portugal, Switzerland
  - left.7 (text)  samples: Miami, Florida, South Auckland, Auckland, San Jose, California, Montreal, Quebec, Safford, Arizona
  - left.8 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - left.9 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - left.10 (text)  samples: 178.0, 190.0, 183.0, 180.0, 165.0
  - left.11 (text)  samples: Mark G. Etess Arena, Hard Rock Hotel & Casino, Atlantic City Top Rank: Alvarez v, RITC - Rage in the Cage 164 UFC on ESPN+ 16 WSOF 19 - Gaethje vs. Palomino UFC -, Lions FC 3 - Lions Fighting Championship 3 WFCA 17 - Grand Prix Akhmat SHC 10 - , PBC: Erislandy Lara vs Greg Vendetti Minneapolis Armory, Minneapolis, Miccosukee Indian Gaming Resort, Miami Foxwoods Resort, Mashantucket Thomas & Ma

TARGET
Schema right
Table right
  - right.0 (text)  samples: Shake Things Up Cocktail Basket, Bistro Chic, Catch Your Heart, Winter Harmony, Exotic Rose Orchid Vase
  - right.1 (text)  samples: UFN1516, UFN1113, UFN1137, UFN1826, UFN1351
  - right.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - right.3 (text)  samples: InStock
  - right.4 (text)  samples: Gift Baskets Birthday Gift Baskets, Any Occasion Spring Birthday Admin's Week I'm Sorry Flowers, Roses Valentine's Day Birthday Love and Romance, Christmas Winter Hanukkah, Roses Anniversary Orchids Love and Romance Valentine's Day I'm Sorry Flowers
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.4 | 0.063 | not counted |
| left.11 → right.0 | 0.040 | FP |

- True positives (0): none
- False positives (1): left.11 → right.0
- False negatives (1): left.0 → right.0
- Returned but not counted (1): left.4 → right.4

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.508 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.532 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | TP |
| left.1 → right.1 | 0.900 | not counted |
| left.2 → right.2 | 0.900 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.3 | 0.800 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (4): left.1 → right.1, left.2 → right.2, left.4 → right.4, left.5 → right.3

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.0 | 0.002 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (1): left.4 → right.0


## Case 88: Person_fite.tv × Recipe_contentednesscooking.com

- Left file: `test/tables/Person_fite.tv_September2020_CPA.json.gz` — 326 rows, 12 columns, 326 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 336.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.3 | negative |
| left.0 → right.12 | negative |
| left.3 → right.0 | negative |
| left.7 → right.8 | negative |
| left.8 → right.0 | negative |
| left.10 → right.1 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Person_fite.tv__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Yoel Romero, Mark Hunt, Luke Rockhold, Eleider Alvarez, Justin Gaethje
  - left.1 (text)  samples: Athlete
  - left.2 (text)  samples: Romero, Hunt, Rockhold, Alvarez, Gaethje
  - left.3 (text)  samples: 1977-04-30, 1974-03-23, 1984-10-17, 1984-04-08, 1988-11-14
  - left.4 (text)  samples: Soldier of God, The Super Samoan, Storm, The Highlight, No Time
  - left.5 (text)  samples: Yoel, Mark, Luke, Eleider, Justin
  - left.6 (text)  samples: United States, New Zealand, Canada, Portugal, Switzerland
  - left.7 (text)  samples: Miami, Florida, South Auckland, Auckland, San Jose, California, Montreal, Quebec, Safford, Arizona
  - left.8 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - left.9 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - left.10 (text)  samples: 178.0, 190.0, 183.0, 180.0, 165.0
  - left.11 (text)  samples: Mark G. Etess Arena, Hard Rock Hotel & Casino, Atlantic City Top Rank: Alvarez v, RITC - Rage in the Cage 164 UFC on ESPN+ 16 WSOF 19 - Gaethje vs. Palomino UFC -, Lions FC 3 - Lions Fighting Championship 3 WFCA 17 - Grand Prix Akhmat SHC 10 - , PBC: Erislandy Lara vs Greg Vendetti Minneapolis Armory, Minneapolis, Miccosukee Indian Gaming Resort, Miami Foxwoods Resort, Mashantucket Thomas & Ma

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | not counted |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | not counted |
| left.8 → right.8 |  | not counted |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | not counted |
| left.11 → right.11 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (11): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.12 | 0.014 | not counted |
| left.3 → right.2 | 0.313 | not counted |
| left.7 → right.0 | 0.016 | not counted |
| left.8 → right.7 | 0.143 | not counted |
| left.10 → right.14 | 0.220 | not counted |
| left.11 → right.1 | 0.077 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (6): left.2 → right.12, left.3 → right.2, left.7 → right.0, left.8 → right.7, left.10 → right.14, left.11 → right.1

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.503 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.500 | not counted |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.500 | not counted |
| left.8 → right.8 | 0.504 | not counted |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.507 | not counted |
| left.11 → right.11 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (11): left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.10, left.11 → right.11

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | TP |
| left.1 → right.3 | 0.800 | not counted |
| left.2 → right.10 | 0.700 | not counted |
| left.3 → right.2 | 0.800 | not counted |
| left.4 → right.4 | 0.900 | not counted |
| left.5 → right.5 | 0.900 | not counted |
| left.6 → right.6 | 0.900 | not counted |
| left.7 → right.7 | 0.900 | not counted |
| left.8 → right.8 | 0.900 | not counted |
| left.9 → right.9 | 0.900 | not counted |
| left.10 → right.13 | 0.800 | not counted |
| left.11 → right.11 | 0.900 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (11): left.1 → right.3, left.2 → right.10, left.3 → right.2, left.4 → right.4, left.5 → right.5, left.6 → right.6, left.7 → right.7, left.8 → right.8, left.9 → right.9, left.10 → right.13, left.11 → right.11

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.002 | TP |
| left.2 → right.6 | 0.006 | not counted |
| left.3 → right.2 | 0.004 | not counted |
| left.4 → right.17 | 0.007 | not counted |
| left.6 → right.7 | 0.034 | not counted |
| left.7 → right.8 | 0.003 | FP |
| left.8 → right.13 | 0.013 | not counted |
| left.9 → right.11 | 0.014 | not counted |
| left.10 → right.14 | 0.625 | not counted |
| left.11 → right.9 | 0.007 | not counted |

- True positives (1): left.0 → right.0
- False positives (1): left.7 → right.8
- False negatives (0): none
- Returned but not counted (8): left.2 → right.6, left.3 → right.2, left.4 → right.17, left.6 → right.7, left.8 → right.13, left.9 → right.11, left.10 → right.14, left.11 → right.9


## Case 89: Person_fite.tv × TVEpisode_tvnz.co.nz

- Left file: `test/tables/Person_fite.tv_September2020_CPA.json.gz` — 326 rows, 12 columns, 326 rows passed to the classical matchers.
- Right file: `test/tables/TVEpisode_tvnz.co.nz_September2020_CPA.json.gz` — 649 rows, 3 columns, 649 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 36.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.0 | positive |
| left.0 → right.1 | negative |
| left.0 → right.2 | negative |
| left.2 → right.0 | negative |
| left.3 → right.0 | negative |
| left.6 → right.1 | negative |
| left.11 → right.0 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Person_fite.tv__TVEpisode_tvnz.co.nz
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Yoel Romero, Mark Hunt, Luke Rockhold, Eleider Alvarez, Justin Gaethje
  - left.1 (text)  samples: Athlete
  - left.2 (text)  samples: Romero, Hunt, Rockhold, Alvarez, Gaethje
  - left.3 (text)  samples: 1977-04-30, 1974-03-23, 1984-10-17, 1984-04-08, 1988-11-14
  - left.4 (text)  samples: Soldier of God, The Super Samoan, Storm, The Highlight, No Time
  - left.5 (text)  samples: Yoel, Mark, Luke, Eleider, Justin
  - left.6 (text)  samples: United States, New Zealand, Canada, Portugal, Switzerland
  - left.7 (text)  samples: Miami, Florida, South Auckland, Auckland, San Jose, California, Montreal, Quebec, Safford, Arizona
  - left.8 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - left.9 (text)  samples: American Top Team, American Kickboxing Academy, Genesis Training Center, Team Tavares, Red Devil Sport Club
  - left.10 (text)  samples: 178.0, 190.0, 183.0, 180.0, 165.0
  - left.11 (text)  samples: Mark G. Etess Arena, Hard Rock Hotel & Casino, Atlantic City Top Rank: Alvarez v, RITC - Rage in the Cage 164 UFC on ESPN+ 16 WSOF 19 - Gaethje vs. Palomino UFC -, Lions FC 3 - Lions Fighting Championship 3 WFCA 17 - Grand Prix Akhmat SHC 10 - , PBC: Erislandy Lara vs Greg Vendetti Minneapolis Armory, Minneapolis, Miccosukee Indian Gaming Resort, Miami Foxwoods Resort, Mashantucket Thomas & Ma

TARGET
Schema right
Table right
  - right.0 (text)  samples: Veal with Chef Rene Rodriguez, A King Who Liked to Sing!, The Other Half, World Record Dancing, Ranger Tom and the Musha Rangers
  - right.1 (text)  samples: Cook Like a Chef, The Wiggles' World, The Luminaries, Tree Fu Tom, Code 37: Sex Crimes
  - right.2 (number)  samples: 3, 10, 4, 9, 2
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | TP |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.1 → right.1, left.2 → right.2

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.4 → right.1 | 0.027 | not counted |
| left.7 → right.0 | 0.048 | not counted |
| left.10 → right.2 | 0.189 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.0 → right.0
- Returned but not counted (3): left.4 → right.1, left.7 → right.0, left.10 → right.2

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.515 | TP |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (2): left.1 → right.1, left.2 → right.2

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.900 | TP |
| left.1 → right.1 | 0.900 | not counted |

- True positives (1): left.0 → right.0
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.1 → right.1

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.2 → right.0 | 0.008 | FP |
| left.4 → right.2 | 0.016 | not counted |
| left.5 → right.1 | 0.010 | not counted |

- True positives (0): none
- False positives (1): left.2 → right.0
- False negatives (1): left.0 → right.0
- Returned but not counted (2): left.4 → right.2, left.5 → right.1


## Case 90: Product_danvilleflorist.org × Product_flowers-idaho.com

- Left file: `test/tables/Product_danvilleflorist.org_September2020_CPA.json.gz` — 85 rows, 5 columns, 85 rows passed to the classical matchers.
- Right file: `test/tables/Product_flowers-idaho.com_September2020_CPA.json.gz` — 333 rows, 5 columns, 333 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 25.
- Labeled candidates: 24, of which 4 are positives and 20 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.1 | negative |
| left.0 → right.2 | negative |
| left.0 → right.3 | negative |
| left.0 → right.4 | negative |
| left.1 → right.0 | negative |
| left.1 → right.1 | negative |
| left.1 → right.2 | negative |
| left.1 → right.3 | negative |
| left.1 → right.4 | positive |
| left.2 → right.0 | negative |
| left.2 → right.1 | negative |
| left.2 → right.2 | positive |
| left.2 → right.3 | negative |
| left.2 → right.4 | negative |
| left.3 → right.0 | negative |
| left.3 → right.1 | negative |
| left.3 → right.2 | negative |
| left.3 → right.3 | positive |
| left.3 → right.4 | negative |
| left.4 → right.0 | negative |
| left.4 → right.1 | positive |
| left.4 → right.2 | negative |
| left.4 → right.3 | negative |
| left.4 → right.4 | negative |

### User prompt sent to Gemini and to Groq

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

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.4 | TP |
| left.2 → right.2 | TP |
| left.3 → right.3 | TP |
| left.4 → right.1 | TP |

- True positives (4): left.1 → right.4, left.2 → right.2, left.3 → right.3, left.4 → right.1
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.4 | TP |
| left.2 → right.2 | TP |
| left.3 → right.3 | TP |
| left.4 → right.1 | TP |

- True positives (4): left.1 → right.4, left.2 → right.2, left.3 → right.3, left.4 → right.1
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.1 |  | FP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | TP |
| left.4 → right.4 |  | FP |

- True positives (2): left.2 → right.2, left.3 → right.3
- False positives (2): left.1 → right.1, left.4 → right.4
- False negatives (2): left.1 → right.4, left.4 → right.1
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | FP |
| left.2 → right.2 |  | TP |
| left.3 → right.3 |  | TP |
| left.4 → right.4 |  | FP |

- True positives (2): left.2 → right.2, left.3 → right.3
- False positives (2): left.1 → right.1, left.4 → right.4
- False negatives (2): left.1 → right.4, left.4 → right.1
- Returned but not counted (1): left.0 → right.0

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.446 | not counted |
| left.1 → right.4 | 0.758 | TP |
| left.2 → right.2 | 1.000 | TP |
| left.3 → right.3 | 0.878 | TP |
| left.4 → right.1 | 0.249 | TP |

- True positives (4): left.1 → right.4, left.2 → right.2, left.3 → right.3, left.4 → right.1
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.723 | not counted |
| left.1 → right.1 | 0.500 | FP |
| left.2 → right.2 | 1.000 | TP |
| left.3 → right.3 | 0.939 | TP |
| left.4 → right.4 | 0.500 | FP |

- True positives (2): left.2 → right.2, left.3 → right.3
- False positives (2): left.1 → right.1, left.4 → right.4
- False negatives (2): left.1 → right.4, left.4 → right.1
- Returned but not counted (1): left.0 → right.0

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.1 | 0.866 | FP |
| left.2 → right.2 | 0.866 | TP |
| left.3 → right.3 | 0.866 | TP |
| left.4 → right.4 | 0.866 | FP |

- True positives (2): left.2 → right.2, left.3 → right.3
- False positives (2): left.1 → right.1, left.4 → right.4
- False negatives (2): left.1 → right.4, left.4 → right.1
- Returned but not counted (1): left.0 → right.0

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.199 | not counted |
| left.1 → right.4 | 0.442 | TP |
| left.2 → right.2 | 1.000 | TP |
| left.3 → right.3 | 0.500 | TP |
| left.4 → right.1 | 0.988 | TP |

- True positives (4): left.1 → right.4, left.2 → right.2, left.3 → right.3, left.4 → right.1
- False positives (0): none
- False negatives (0): none
- Returned but not counted (1): left.0 → right.0


## Case 91: Product_danvilleflorist.org × SportsEvent_footballzz.co.uk

- Left file: `test/tables/Product_danvilleflorist.org_September2020_CPA.json.gz` — 85 rows, 5 columns, 85 rows passed to the classical matchers.
- Right file: `test/tables/SportsEvent_footballzz.co.uk_September2020_CPA.json.gz` — 122 rows, 9 columns, 122 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 45.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.5 | negative |
| left.0 → right.6 | negative |
| left.1 → right.6 | positive |
| left.1 → right.7 | negative |
| left.1 → right.8 | negative |
| left.2 → right.3 | negative |
| left.4 → right.6 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Product_danvilleflorist.org__SportsEvent_footballzz.co.uk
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
  - right.0 (text)  samples: Blue Eagles Res. vs. Cumberland United Res. Blue Eagles Res. - Cumberland United, R / L ttir U19 - Thr ttur / SR U19 II R / L ttir U19 vs. Thr ttur / SR U19 II, Al Rabta Kosti vs. Hay Al Wadi Al Rabta Kosti - Hay Al Wadi, LA Galaxy II vs. Orange County SC LA Galaxy II - Orange County SC, B36 (w) vs. F / V kingur / B68 (w) B36 (w) - F / V kingur / B68 (w)
  - right.1 (text)  samples: 2020-10-01T08:30:00, 2020-10-01T20:00:00, 2020-10-01T17:00:00, 2020-10-01T02:00:00, 2020-09-29T21:00:00
  - right.2 (text)  samples: 2020-10-01T10:30:00, 2020-10-01T22:00:00, 2020-10-01T19:00:00, 2020-10-01T04:00:00, 2020-09-29T23:00:00
  - right.3 (text)  samples: Australia, Iceland, Sudan, USA, Faroe Islands
  - right.4 (text)  samples: http://footballzz.co.uk/css/img/fb_img.jpg
  - right.5 (text)  samples: Blue Eagles Res., R / L ttir U19, Al Rabta Kosti, LA Galaxy II, B36 (w)
  - right.6 (text)  samples: primary
  - right.7 (text)  samples: Blue Eagles Res. Cumberland United Res., R / L ttir U19 Thr ttur / SR U19 II, Hay Al Wadi Al Rabta Kosti, Orange County SC LA Galaxy II, B36 (w) F / V kingur / B68 (w)
  - right.8 (text)  samples: Cumberland United Res., Thr ttur / SR U19 II, Hay Al Wadi, Orange County SC, F / V kingur / B68 (w)
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.6
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.6
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.6
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.6
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.1 → right.7 | 0.004 | FP |
| left.2 → right.4 | 0.080 | not counted |

- True positives (0): none
- False positives (1): left.1 → right.7
- False negatives (1): left.1 → right.6
- Returned but not counted (1): left.2 → right.4

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.500 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.6
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.5 | 0.766 | not counted |
| left.2 → right.6 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.6
- Returned but not counted (5): left.0 → right.0, left.1 → right.5, left.2 → right.6, left.3 → right.3, left.4 → right.4

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.1 → right.6
- Returned but not counted (0): none


## Case 92: Product_flowers-idaho.com × SportsEvent_footballzz.co.uk

- Left file: `test/tables/Product_flowers-idaho.com_September2020_CPA.json.gz` — 333 rows, 5 columns, 333 rows passed to the classical matchers.
- Right file: `test/tables/SportsEvent_footballzz.co.uk_September2020_CPA.json.gz` — 122 rows, 9 columns, 122 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 45.
- Labeled candidates: 7, of which 1 are positives and 6 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.6 | negative |
| left.1 → right.0 | negative |
| left.2 → right.5 | negative |
| left.3 → right.6 | negative |
| left.4 → right.6 | positive |
| left.4 → right.7 | negative |
| left.4 → right.8 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Product_flowers-idaho.com__SportsEvent_footballzz.co.uk
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Shake Things Up Cocktail Basket, Bistro Chic, Catch Your Heart, Winter Harmony, Exotic Rose Orchid Vase
  - left.1 (text)  samples: UFN1516, UFN1113, UFN1137, UFN1826, UFN1351
  - left.2 (text)  samples: http://purl.org/goodrelations/v1#DeliveryModeOwnFleet
  - left.3 (text)  samples: InStock
  - left.4 (text)  samples: Gift Baskets Birthday Gift Baskets, Any Occasion Spring Birthday Admin's Week I'm Sorry Flowers, Roses Valentine's Day Birthday Love and Romance, Christmas Winter Hanukkah, Roses Anniversary Orchids Love and Romance Valentine's Day I'm Sorry Flowers

TARGET
Schema right
Table right
  - right.0 (text)  samples: Blue Eagles Res. vs. Cumberland United Res. Blue Eagles Res. - Cumberland United, R / L ttir U19 - Thr ttur / SR U19 II R / L ttir U19 vs. Thr ttur / SR U19 II, Al Rabta Kosti vs. Hay Al Wadi Al Rabta Kosti - Hay Al Wadi, LA Galaxy II vs. Orange County SC LA Galaxy II - Orange County SC, B36 (w) vs. F / V kingur / B68 (w) B36 (w) - F / V kingur / B68 (w)
  - right.1 (text)  samples: 2020-10-01T08:30:00, 2020-10-01T20:00:00, 2020-10-01T17:00:00, 2020-10-01T02:00:00, 2020-09-29T21:00:00
  - right.2 (text)  samples: 2020-10-01T10:30:00, 2020-10-01T22:00:00, 2020-10-01T19:00:00, 2020-10-01T04:00:00, 2020-09-29T23:00:00
  - right.3 (text)  samples: Australia, Iceland, Sudan, USA, Faroe Islands
  - right.4 (text)  samples: http://footballzz.co.uk/css/img/fb_img.jpg
  - right.5 (text)  samples: Blue Eagles Res., R / L ttir U19, Al Rabta Kosti, LA Galaxy II, B36 (w)
  - right.6 (text)  samples: primary
  - right.7 (text)  samples: Blue Eagles Res. Cumberland United Res., R / L ttir U19 Thr ttur / SR U19 II, Hay Al Wadi Al Rabta Kosti, Orange County SC LA Galaxy II, B36 (w) F / V kingur / B68 (w)
  - right.8 (text)  samples: Cumberland United Res., Thr ttur / SR U19 II, Hay Al Wadi, Orange County SC, F / V kingur / B68 (w)
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (0): none

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

The model returned no pairs.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (0): none

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | not counted |
| left.4 → right.4 |  | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.5 | 0.003 | not counted |
| left.2 → right.4 | 0.071 | not counted |
| left.4 → right.8 | 0.008 | FP |

- True positives (0): none
- False positives (1): left.4 → right.8
- False negatives (1): left.4 → right.6
- Returned but not counted (2): left.0 → right.5, left.2 → right.4

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.502 | not counted |
| left.1 → right.1 | 0.500 | not counted |
| left.2 → right.2 | 0.500 | not counted |
| left.3 → right.3 | 0.500 | not counted |
| left.4 → right.4 | 0.500 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (5): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.3 → right.3, left.4 → right.4

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.5 | 0.766 | not counted |
| left.2 → right.6 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | not counted |
| left.4 → right.4 | 0.866 | not counted |

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (5): left.0 → right.0, left.1 → right.5, left.2 → right.6, left.3 → right.3, left.4 → right.4

#### Jaccard-Levenshtein

No pairs kept.

- True positives (0): none
- False positives (0): none
- False negatives (1): left.4 → right.6
- Returned but not counted (0): none


## Case 93: Recipe_amycaseycooks.com × Recipe_contentednesscooking.com

- Left file: `test/tables/Recipe_amycaseycooks.com_September2020_CPA.json.gz` — 46 rows, 28 columns, 46 rows passed to the classical matchers.
- Right file: `test/tables/Recipe_contentednesscooking.com_September2020_CPA.json.gz` — 101 rows, 28 columns, 101 rows passed to the classical matchers.
- Possible column pairs (Cartesian product): 784.
- Labeled candidates: 146, of which 22 are positives and 124 are negatives.

### Labeled candidates

| Pair | Label |
| --- | --- |
| left.0 → right.8 | negative |
| left.0 → right.9 | negative |
| left.1 → right.2 | negative |
| left.1 → right.10 | positive |
| left.1 → right.12 | negative |
| left.1 → right.19 | negative |
| left.2 → right.1 | positive |
| left.2 → right.3 | negative |
| left.2 → right.4 | negative |
| left.2 → right.5 | negative |
| left.2 → right.6 | negative |
| left.2 → right.7 | negative |
| left.2 → right.15 | negative |
| left.2 → right.16 | negative |
| left.2 → right.17 | negative |
| left.2 → right.18 | negative |
| left.2 → right.19 | negative |
| left.2 → right.20 | negative |
| left.2 → right.21 | negative |
| left.2 → right.22 | negative |
| left.2 → right.23 | negative |
| left.2 → right.24 | negative |
| left.2 → right.25 | negative |
| left.2 → right.26 | negative |
| left.2 → right.27 | negative |
| left.3 → right.1 | negative |
| left.3 → right.2 | negative |
| left.3 → right.3 | positive |
| left.3 → right.8 | negative |
| left.3 → right.9 | negative |
| left.3 → right.10 | negative |
| left.3 → right.12 | negative |
| left.3 → right.23 | negative |
| left.4 → right.19 | negative |
| left.5 → right.2 | negative |
| left.5 → right.4 | negative |
| left.5 → right.5 | positive |
| left.5 → right.9 | negative |
| left.5 → right.24 | negative |
| left.6 → right.2 | negative |
| left.6 → right.3 | negative |
| left.6 → right.4 | positive |
| left.6 → right.5 | negative |
| left.6 → right.9 | negative |
| left.6 → right.10 | negative |
| left.6 → right.18 | negative |
| left.7 → right.0 | negative |
| left.7 → right.3 | negative |
| left.7 → right.7 | positive |
| left.7 → right.18 | negative |
| left.7 → right.27 | negative |
| left.8 → right.0 | negative |
| left.8 → right.1 | negative |
| left.8 → right.3 | negative |
| left.8 → right.7 | negative |
| left.8 → right.8 | positive |
| left.9 → right.3 | negative |
| left.9 → right.6 | negative |
| left.9 → right.8 | negative |
| left.9 → right.14 | negative |
| left.9 → right.16 | negative |
| left.9 → right.24 | negative |
| left.10 → right.2 | negative |
| left.10 → right.10 | negative |
| left.10 → right.12 | positive |
| left.10 → right.16 | negative |
| left.10 → right.18 | negative |
| left.11 → right.2 | negative |
| left.11 → right.6 | negative |
| left.11 → right.12 | negative |
| left.11 → right.16 | positive |
| left.11 → right.21 | negative |
| left.12 → right.7 | negative |
| left.12 → right.17 | negative |
| left.12 → right.22 | negative |
| left.12 → right.24 | negative |
| left.13 → right.4 | negative |
| left.13 → right.10 | negative |
| left.14 → right.2 | negative |
| left.14 → right.6 | positive |
| left.14 → right.11 | negative |
| left.15 → right.2 | negative |
| left.15 → right.18 | negative |
| left.15 → right.20 | positive |
| left.15 → right.27 | negative |
| left.16 → right.2 | negative |
| left.16 → right.3 | negative |
| left.16 → right.9 | negative |
| left.16 → right.13 | negative |
| left.16 → right.17 | negative |
| left.16 → right.21 | positive |
| left.16 → right.26 | negative |
| left.17 → right.2 | negative |
| left.17 → right.5 | negative |
| left.17 → right.15 | negative |
| left.17 → right.23 | positive |
| left.17 → right.24 | negative |
| left.17 → right.25 | negative |
| left.18 → right.1 | negative |
| left.18 → right.3 | negative |
| left.18 → right.14 | negative |
| left.18 → right.17 | positive |
| left.18 → right.20 | negative |
| left.19 → right.1 | negative |
| left.19 → right.2 | negative |
| left.19 → right.6 | negative |
| left.19 → right.21 | negative |
| left.19 → right.25 | negative |
| left.19 → right.26 | positive |
| left.20 → right.2 | negative |
| left.20 → right.3 | negative |
| left.20 → right.17 | negative |
| left.20 → right.18 | negative |
| left.20 → right.19 | positive |
| left.21 → right.2 | negative |
| left.21 → right.15 | negative |
| left.21 → right.22 | negative |
| left.21 → right.23 | negative |
| left.21 → right.24 | positive |
| left.22 → right.2 | negative |
| left.22 → right.13 | negative |
| left.22 → right.18 | positive |
| left.23 → right.2 | negative |
| left.23 → right.10 | negative |
| left.23 → right.12 | negative |
| left.23 → right.15 | negative |
| left.23 → right.19 | negative |
| left.23 → right.25 | positive |
| left.23 → right.27 | negative |
| left.24 → right.2 | negative |
| left.24 → right.22 | positive |
| left.24 → right.23 | negative |
| left.25 → right.2 | negative |
| left.25 → right.20 | negative |
| left.25 → right.21 | negative |
| left.25 → right.24 | negative |
| left.25 → right.27 | positive |
| left.26 → right.3 | negative |
| left.26 → right.10 | negative |
| left.26 → right.23 | negative |
| left.27 → right.2 | negative |
| left.27 → right.6 | negative |
| left.27 → right.10 | negative |
| left.27 → right.15 | positive |
| left.27 → right.24 | negative |
| left.27 → right.25 | negative |

### User prompt sent to Gemini and to Groq

```text
Case: Recipe_amycaseycooks.com__Recipe_contentednesscooking.com
Two web tables of schema.org data with the column headers removed; columns are identified by position. Match columns that hold the same kind of values.

SOURCE
Schema left
Table left
  - left.0 (text)  samples: Smash Burger Recipe, The Best Marinade Recipe, Crustless Spinach and Bacon Quiche Squares, Grilled Balsamic Chicken Sandwiches with Fresh Mozzarella, Roasted Red Peppers a, Pork Roll, Egg and Cheese Breakfast Sandwich
  - left.1 (text)  samples: 2 teaspoons kosher salt 1 teaspoon freshly ground pepper 1 medium onion, thinly , 1 teaspoon dried basil 2 garlic cloves (minced) 2 tablespoons reduced sodium soy, 4 slices bacon, cooked and chopped 2 tablespoons butter (melted) + more to butte, 1 large ball of fresh mozzarella, about 1 pound, sliced 12 large fresh basil lea, 8 thin slices pork roll or Taylor ham 8 slices American cheese salt, pepper, and
  - left.2 (text)  samples: 10 10 burgers or 5 servings, 1 1/2 cups 1, 8, 4 servings 4, 4 sandwiches 4
  - left.3 (text)  samples: PT10M, PT5M, PT20M, PT15M, PT25M
  - left.4 (text)  samples: 2020-03-22, 2020-08-12, 2020-01-20, 2020-05-05, 2019-12-30
  - left.5 (text)  samples: PT16M, PT5M, PT40M, PT18M, PT15M
  - left.6 (text)  samples: PT6M, PT30M, PT8M, PT15M, PT35M
  - left.7 (text)  samples: American, French, Thai, Irish, Cuban
  - left.8 (text)  samples: smash burgers, cheeseburgers, thin burgerrecipe, best marinade, steak marinade, chicken marinade, dinner ideas, balsamic vinaigre, quiche, crustless quiche, breakfast quiche, quiche without a crust, brunch, baco, chicken sandwich, caprese chicken sandwich, chicken, mozzarella, tomato sandwich, pork roll egg and cheese, breakfast sandwich, egg sandwich, taylor ham egg and c
  - left.9 (text)  samples: grill, no cooking required, bake in oven, stove top, bake
  - left.10 (text)  samples: Heat a grill to high heat. When the grill is ready, place a griddle on top of th, Slowly add the olive oil in a steady stream while whisking to thoroughly combine, In a large bowl whisk together the eggs, baking powder, salt, and pepper. Pour m, Remove from grill and place in a shallow dish. Drizzle with olive oil and balsam, Heat a large saute pan or griddle over medium heat. Add 1 tablespoon of butter t
  - left.11 (text)  samples: amycaseycooks, amycasseycooks, amycaeycooks, amycaseycook
  - left.12 (text)  samples: 5.0
  - left.13 (text)  samples: 1.0, 6.0, 10.0, 9.0, 2.0
  - left.14 (text)  samples: entree, appetizer, breakfast, dessert, Entree
  - left.15 (text)  samples: 392.0, 78.0, 202.0, 759.0, 586.0
  - left.16 (text)  samples: 1.1 g, 0.1 g, 0.6 g, 2 g, 1.3 g
  - left.17 (text)  samples: 26.6 g, 1.1 g, 4.2 g, 40.1 g, 35.9 g
  - left.18 (text)  samples: 2 burgers with cheese on a bun, 1 tablespoon, 2 squares of quiche, 1 sandwich, 1 brownie
  - left.19 (text)  samples: 8.6 g, 1.2 g, 5.3 g, 1.4 g, 17.7 g
  - left.20 (text)  samples: 0 g, ~, ) g
  - left.21 (text)  samples: 21.5 g, 0.1 g, 22.3 g, 87.8 g, 29.8 g
  - left.22 (text)  samples: 0 g, ~, 0 G
  - left.23 (text)  samples: 7.1 g, 0.8 g, 0.9 g, 5.3 g, 2.2 g
  - left.24 (text)  samples: 69 mg, 0 mg, 164 mg, 219 mg, 260 mg
  - left.25 (text)  samples: 1711 mg, 155 mg, 727 mg, 778 mg, 1382 mg
  - left.26 (text)  samples: Do you recommend freezing this with the egg added or without? I was thinking abo, I am always up for a good sandwich! This one looks really good Wow! These sandwi, OMG these made my heart sing! So delicious and easy, we made them this morning a, This is definitely a healthy vegetarian Pie. I love Zucchini and I love the chee, Wow that pork tenderloin looks so tender and juicy. And that chipotle honey oran
  - left.27 (text)  samples: 18.6 g, 8.4 g, 12.3 g, 25.7 g, 36 g

TARGET
Schema right
Table right
  - right.0 (text)  samples: Vegan Cheese Sauce, Broccoli Rice, Colcannon, Million Dollar Spaghetti, Thai Quinoa Salad
  - right.1 (number)  samples: 8, 4, 6, 2, 16
  - right.2 (text)  samples: 2020-08-17, 2020-08-18, 2020-08-19, 2020-09-15, 2020-08-26
  - right.3 (text)  samples: PT15M, PT5M, PT10M, PT2M, PT3M
  - right.4 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT0S
  - right.5 (text)  samples: PT17M, PT10M, PT30M, PT45M, PT20M
  - right.6 (text)  samples: Snack, Dip, low carb, side, Lunch, Dinner, Pasta Recipes, Lunch, Dinner, Salad
  - right.7 (text)  samples: American, Vegan, Vegetarian, Irish, Italian, American, Vegan, Gluten Free, Thai
  - right.8 (text)  samples: vegan condiment, homemade vegan cheese, low carb rice, broccoli rice, vegan, vegetarian, meal prep, colcannon, potato mash, vegan, vegetarian, lunch, dinner, meal prep, Million Dollar Spaghetti, vegan pasta recipe, vegetarian pasta recipe, lunch, di, Thai, salad, quinoa, simple Thai recipes, vegan, plant based, healthy, meal prep
  - right.9 (text)  samples: PT2M, PT5M, PT20M, PT35M, PT15M
  - right.10 (text)  samples: 1 1/4 (300 ml) cups organic vegetable broth 1 cup cashews (soaked in hot water f, 1/3 cup olive oil 3 cloves garlic, minced salt, pepper to taste 3 small heads br, 2 Tbs onion powder 1.5 cups cabbage, shredded 1/2 cup kale 1 bunch green onions , 1 batch Vegan Parmesan Cheese (3 ingredients, 1 min) 5 cups spaghetti, cooked (u, 1 batch Thai Peanut Sauce with Basil, prepared 2 carrots, shredded 6 scallions, 
  - right.11 (text)  samples: VeganDiet
  - right.12 (text)  samples: After soaking the cashews in hot water for 15 minutes, drain them and transfer t, Give the broccoli florets into a food processor. Pulse until you have a rice lik, In the meantime, heat a skillet with half of the vegan butter (1/4 cup) , add ca, Preheat oven to 390 F have a 8x11 inch casserole greased with olive oil ready. A, Finally put chopped peanuts on top, put the Thai peanut dressing on it, and mix 
  - right.13 (text)  samples: 4.7, 5.0, 4.8, 4.5, 4.6
  - right.14 (text)  samples: 6.0, 1.0, 9.0, 2.0, 17.0
  - right.15 (text)  samples: 8.4 grams fat, 16.6 grams fat, 16 grams fat, 36.4 grams fat, 24.2 grams fat
  - right.16 (text)  samples: Contentedness Cooking, Florian
  - right.17 (text)  samples: 2 Tbsp, 1 cup, 2 cups, 2.5 cups, 1.5 cups
  - right.18 (text)  samples: 0 grams trans fat
  - right.19 (text)  samples: 4 grams unsaturated fat, 13.5 grams unsaturated fat, 16 grams unsaturated fat, 14.3 grams unsaturated fat, 4.4 grams unsaturated fat
  - right.20 (text)  samples: 110 calories, 180 calories, 245 calories, 562 calories, 462 calories
  - right.21 (text)  samples: 0.3 grams fiber, 3.5 grams fiber, 3 grams fiber, 2.5 grams fiber, 9.8 grams fiber
  - right.22 (text)  samples: 0 milligrams cholesterol, 100 milligrams cholesterol, 0.5 milligrams cholesterol, 4.1 milligrams cholesterol
  - right.23 (text)  samples: 4.3 grams carbohydrates, 7.5 grams carbohydrates, 20 grams carbohydrates, 23 grams carbohydrates, 48.3 grams carbohydrates
  - right.24 (text)  samples: 4.2 grams protein, 2.5 grams protein, 3 grams protein, 32.9 grams protein, 19.2 grams protein
  - right.25 (text)  samples: 0.3 grams sugar, 1.4 grams sugar, 2 grams sugar, 3.9 grams sugar, 5.9 grams sugar
  - right.26 (text)  samples: 3.8 grams saturated fat, 2.3 grams saturated fat, 10 grams saturated fat, 16.6 grams saturated fat, 6.8 grams saturated fat
  - right.27 (text)  samples: 522 grams sodium, 43 grams sodium, 68 grams sodium, 326 grams sodium, 178 grams sodium
```

### Language-model outputs

#### Gemini 3.5 Flash-Lite

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.10 | TP |
| left.2 → right.1 | TP |
| left.3 → right.3 | TP |
| left.4 → right.2 | not counted |
| left.5 → right.5 | TP |
| left.6 → right.4 | TP |
| left.7 → right.7 | TP |
| left.8 → right.8 | TP |
| left.9 → right.9 | not counted |
| left.10 → right.12 | TP |
| left.11 → right.16 | TP |
| left.12 → right.13 | not counted |
| left.13 → right.14 | not counted |
| left.14 → right.6 | TP |
| left.15 → right.20 | TP |
| left.16 → right.18 | not counted |
| left.17 → right.23 | TP |
| left.18 → right.17 | TP |
| left.19 → right.24 | not counted |
| left.20 → right.26 | not counted |
| left.21 → right.15 | FP |
| left.22 → right.19 | not counted |
| left.23 → right.25 | TP |
| left.24 → right.22 | TP |
| left.25 → right.27 | TP |
| left.27 → right.21 | not counted |

- True positives (16): left.1 → right.10, left.2 → right.1, left.3 → right.3, left.5 → right.5, left.6 → right.4, left.7 → right.7, left.8 → right.8, left.10 → right.12, left.11 → right.16, left.14 → right.6, left.15 → right.20, left.17 → right.23, left.18 → right.17, left.23 → right.25, left.24 → right.22, left.25 → right.27
- False positives (1): left.21 → right.15
- False negatives (6): left.16 → right.21, left.19 → right.26, left.20 → right.19, left.21 → right.24, left.22 → right.18, left.27 → right.15
- Returned but not counted (10): left.0 → right.0, left.4 → right.2, left.9 → right.9, left.12 → right.13, left.13 → right.14, left.16 → right.18, left.19 → right.24, left.20 → right.26, left.22 → right.19, left.27 → right.21

#### Groq gpt-oss-120b

Scored pairs, in the order stored after one-to-one resolution:

| Pair | Status |
| --- | --- |
| left.0 → right.0 | not counted |
| left.1 → right.10 | TP |
| left.2 → right.1 | TP |
| left.3 → right.3 | TP |
| left.5 → right.5 | TP |
| left.6 → right.4 | TP |
| left.7 → right.7 | TP |
| left.8 → right.8 | TP |
| left.9 → right.9 | not counted |
| left.10 → right.12 | TP |
| left.11 → right.16 | TP |
| left.12 → right.13 | not counted |
| left.13 → right.14 | not counted |
| left.14 → right.6 | TP |
| left.15 → right.20 | TP |
| left.16 → right.15 | not counted |
| left.17 → right.24 | FP |
| left.18 → right.18 | not counted |
| left.19 → right.19 | not counted |
| left.21 → right.21 | not counted |
| left.22 → right.22 | not counted |
| left.23 → right.23 | not counted |
| left.25 → right.25 | not counted |
| left.26 → right.26 | not counted |
| left.27 → right.27 | not counted |

- True positives (11): left.1 → right.10, left.2 → right.1, left.3 → right.3, left.5 → right.5, left.6 → right.4, left.7 → right.7, left.8 → right.8, left.10 → right.12, left.11 → right.16, left.14 → right.6, left.15 → right.20
- False positives (1): left.17 → right.24
- False negatives (11): left.16 → right.21, left.17 → right.23, left.18 → right.17, left.19 → right.26, left.20 → right.19, left.21 → right.24, left.22 → right.18, left.23 → right.25, left.24 → right.22, left.25 → right.27, left.27 → right.15
- Returned but not counted (13): left.0 → right.0, left.9 → right.9, left.12 → right.13, left.13 → right.14, left.16 → right.15, left.18 → right.18, left.19 → right.19, left.21 → right.21, left.22 → right.22, left.23 → right.23, left.25 → right.25, left.26 → right.26, left.27 → right.27

### Classical outputs

Same label file. A row is one pair the method kept.

#### Same column index

| Pair | Score | Status |
| --- | ---: | --- |
| left.3 → right.3 |  | TP |
| left.5 → right.5 |  | TP |
| left.7 → right.7 |  | TP |
| left.8 → right.8 |  | TP |
| left.10 → right.10 |  | FP |

- True positives (4): left.3 → right.3, left.5 → right.5, left.7 → right.7, left.8 → right.8
- False positives (1): left.10 → right.10
- False negatives (18): left.1 → right.10, left.2 → right.1, left.6 → right.4, left.10 → right.12, left.11 → right.16, left.14 → right.6, left.15 → right.20, left.16 → right.21, left.17 → right.23, left.18 → right.17, left.19 → right.26, left.20 → right.19, left.21 → right.24, left.22 → right.18, left.23 → right.25, left.24 → right.22, left.25 → right.27, left.27 → right.15
- Returned but not counted (0): none

#### Lexical baseline

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 |  | not counted |
| left.1 → right.1 |  | not counted |
| left.2 → right.2 |  | not counted |
| left.3 → right.3 |  | TP |
| left.4 → right.4 |  | not counted |
| left.5 → right.5 |  | TP |
| left.6 → right.6 |  | not counted |
| left.7 → right.7 |  | TP |
| left.8 → right.8 |  | TP |
| left.9 → right.9 |  | not counted |
| left.10 → right.10 |  | FP |
| left.11 → right.11 |  | not counted |
| left.12 → right.12 |  | not counted |
| left.13 → right.13 |  | not counted |
| left.14 → right.14 |  | not counted |
| left.15 → right.15 |  | not counted |
| left.16 → right.16 |  | not counted |
| left.17 → right.17 |  | not counted |
| left.18 → right.18 |  | not counted |
| left.19 → right.19 |  | not counted |
| left.20 → right.20 |  | not counted |
| left.21 → right.21 |  | not counted |
| left.22 → right.22 |  | not counted |
| left.23 → right.23 |  | not counted |
| left.24 → right.24 |  | not counted |
| left.25 → right.25 |  | not counted |
| left.26 → right.26 |  | not counted |
| left.27 → right.27 |  | not counted |

- True positives (4): left.3 → right.3, left.5 → right.5, left.7 → right.7, left.8 → right.8
- False positives (1): left.10 → right.10
- False negatives (18): left.1 → right.10, left.2 → right.1, left.6 → right.4, left.10 → right.12, left.11 → right.16, left.14 → right.6, left.15 → right.20, left.16 → right.21, left.17 → right.23, left.18 → right.17, left.19 → right.26, left.20 → right.19, left.21 → right.24, left.22 → right.18, left.23 → right.25, left.24 → right.22, left.25 → right.27, left.27 → right.15
- Returned but not counted (23): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.6 → right.6, left.9 → right.9, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.16 → right.16, left.17 → right.17, left.18 → right.18, left.19 → right.19, left.20 → right.20, left.21 → right.21, left.22 → right.22, left.23 → right.23, left.24 → right.24, left.25 → right.25, left.26 → right.26, left.27 → right.27

#### COMA, values only

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.205 | not counted |
| left.1 → right.10 | 0.255 | TP |
| left.2 → right.1 | 0.885 | TP |
| left.3 → right.3 | 0.814 | TP |
| left.4 → right.2 | 0.545 | not counted |
| left.5 → right.5 | 0.728 | TP |
| left.6 → right.9 | 0.828 | FP |
| left.7 → right.7 | 0.587 | TP |
| left.8 → right.8 | 0.175 | TP |
| left.9 → right.16 | 0.203 | FP |
| left.10 → right.12 | 0.226 | TP |
| left.12 → right.13 | 0.774 | not counted |
| left.13 → right.14 | 0.897 | not counted |
| left.14 → right.6 | 0.141 | TP |
| left.16 → right.21 | 0.426 | TP |
| left.17 → right.23 | 0.375 | TP |
| left.18 → right.17 | 0.650 | TP |
| left.19 → right.25 | 0.512 | FP |
| left.20 → right.22 | 0.222 | not counted |
| left.21 → right.24 | 0.379 | TP |
| left.22 → right.18 | 0.255 | TP |
| left.23 → right.19 | 0.425 | FP |
| left.25 → right.20 | 0.078 | FP |
| left.27 → right.15 | 0.576 | TP |

- True positives (14): left.1 → right.10, left.2 → right.1, left.3 → right.3, left.5 → right.5, left.7 → right.7, left.8 → right.8, left.10 → right.12, left.14 → right.6, left.16 → right.21, left.17 → right.23, left.18 → right.17, left.21 → right.24, left.22 → right.18, left.27 → right.15
- False positives (5): left.6 → right.9, left.9 → right.16, left.19 → right.25, left.23 → right.19, left.25 → right.20
- False negatives (8): left.6 → right.4, left.11 → right.16, left.15 → right.20, left.19 → right.26, left.20 → right.19, left.23 → right.25, left.24 → right.22, left.25 → right.27
- Returned but not counted (5): left.0 → right.0, left.4 → right.2, left.12 → right.13, left.13 → right.14, left.20 → right.22

#### COMA, names and values

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.602 | not counted |
| left.1 → right.1 | 0.584 | not counted |
| left.2 → right.2 | 0.564 | not counted |
| left.3 → right.3 | 0.907 | TP |
| left.4 → right.4 | 0.500 | not counted |
| left.5 → right.5 | 0.864 | TP |
| left.6 → right.6 | 0.500 | not counted |
| left.7 → right.7 | 0.793 | TP |
| left.8 → right.8 | 0.587 | TP |
| left.9 → right.9 | 0.500 | not counted |
| left.10 → right.10 | 0.571 | FP |
| left.11 → right.11 | 0.500 | not counted |
| left.12 → right.12 | 0.516 | not counted |
| left.13 → right.13 | 0.840 | not counted |
| left.14 → right.14 | 0.500 | not counted |
| left.15 → right.15 | 0.522 | not counted |
| left.16 → right.16 | 0.500 | not counted |
| left.17 → right.17 | 0.649 | not counted |
| left.18 → right.18 | 0.500 | not counted |
| left.19 → right.19 | 0.708 | not counted |
| left.20 → right.20 | 0.500 | not counted |
| left.21 → right.21 | 0.701 | not counted |
| left.22 → right.22 | 0.612 | not counted |
| left.23 → right.23 | 0.654 | not counted |
| left.24 → right.24 | 0.550 | not counted |
| left.25 → right.25 | 0.514 | not counted |
| left.26 → right.26 | 0.501 | not counted |
| left.27 → right.27 | 0.541 | not counted |

- True positives (4): left.3 → right.3, left.5 → right.5, left.7 → right.7, left.8 → right.8
- False positives (1): left.10 → right.10
- False negatives (18): left.1 → right.10, left.2 → right.1, left.6 → right.4, left.10 → right.12, left.11 → right.16, left.14 → right.6, left.15 → right.20, left.16 → right.21, left.17 → right.23, left.18 → right.17, left.19 → right.26, left.20 → right.19, left.21 → right.24, left.22 → right.18, left.23 → right.25, left.24 → right.22, left.25 → right.27, left.27 → right.15
- Returned but not counted (23): left.0 → right.0, left.1 → right.1, left.2 → right.2, left.4 → right.4, left.6 → right.6, left.9 → right.9, left.11 → right.11, left.12 → right.12, left.13 → right.13, left.14 → right.14, left.15 → right.15, left.16 → right.16, left.17 → right.17, left.18 → right.18, left.19 → right.19, left.20 → right.20, left.21 → right.21, left.22 → right.22, left.23 → right.23, left.24 → right.24, left.25 → right.25, left.26 → right.26, left.27 → right.27

#### Cupid

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.866 | not counted |
| left.1 → right.4 | 0.766 | not counted |
| left.3 → right.3 | 0.866 | TP |
| left.4 → right.2 | 0.766 | not counted |
| left.5 → right.5 | 0.866 | TP |
| left.6 → right.6 | 0.866 | not counted |
| left.7 → right.7 | 0.866 | TP |
| left.8 → right.8 | 0.866 | TP |
| left.9 → right.9 | 0.866 | not counted |
| left.10 → right.10 | 0.866 | FP |
| left.11 → right.11 | 0.866 | not counted |
| left.12 → right.12 | 0.866 | not counted |
| left.13 → right.15 | 0.766 | not counted |
| left.15 → right.13 | 0.766 | not counted |
| left.16 → right.16 | 0.866 | not counted |
| left.17 → right.17 | 0.866 | not counted |
| left.18 → right.18 | 0.866 | not counted |
| left.19 → right.19 | 0.866 | not counted |
| left.20 → right.20 | 0.866 | not counted |
| left.21 → right.21 | 0.866 | not counted |
| left.22 → right.22 | 0.866 | not counted |
| left.23 → right.23 | 0.866 | not counted |
| left.24 → right.24 | 0.866 | not counted |
| left.25 → right.25 | 0.866 | not counted |
| left.26 → right.26 | 0.866 | not counted |
| left.27 → right.27 | 0.866 | not counted |

- True positives (4): left.3 → right.3, left.5 → right.5, left.7 → right.7, left.8 → right.8
- False positives (1): left.10 → right.10
- False negatives (18): left.1 → right.10, left.2 → right.1, left.6 → right.4, left.10 → right.12, left.11 → right.16, left.14 → right.6, left.15 → right.20, left.16 → right.21, left.17 → right.23, left.18 → right.17, left.19 → right.26, left.20 → right.19, left.21 → right.24, left.22 → right.18, left.23 → right.25, left.24 → right.22, left.25 → right.27, left.27 → right.15
- Returned but not counted (21): left.0 → right.0, left.1 → right.4, left.4 → right.2, left.6 → right.6, left.9 → right.9, left.11 → right.11, left.12 → right.12, left.13 → right.15, left.15 → right.13, left.16 → right.16, left.17 → right.17, left.18 → right.18, left.19 → right.19, left.20 → right.20, left.21 → right.21, left.22 → right.22, left.23 → right.23, left.24 → right.24, left.25 → right.25, left.26 → right.26, left.27 → right.27

#### Jaccard-Levenshtein

| Pair | Score | Status |
| --- | ---: | --- |
| left.0 → right.0 | 0.007 | not counted |
| left.2 → right.1 | 0.182 | TP |
| left.3 → right.9 | 0.917 | FP |
| left.4 → right.2 | 0.977 | not counted |
| left.5 → right.3 | 0.880 | not counted |
| left.6 → right.5 | 0.889 | FP |
| left.7 → right.7 | 0.105 | TP |
| left.12 → right.13 | 0.429 | not counted |
| left.13 → right.14 | 1.000 | not counted |
| left.14 → right.6 | 0.056 | TP |
| left.18 → right.17 | 0.174 | TP |
| left.20 → right.11 | 0.200 | not counted |
| left.22 → right.8 | 0.012 | not counted |

- True positives (4): left.2 → right.1, left.7 → right.7, left.14 → right.6, left.18 → right.17
- False positives (2): left.3 → right.9, left.6 → right.5
- False negatives (18): left.1 → right.10, left.3 → right.3, left.5 → right.5, left.6 → right.4, left.8 → right.8, left.10 → right.12, left.11 → right.16, left.15 → right.20, left.16 → right.21, left.17 → right.23, left.19 → right.26, left.20 → right.19, left.21 → right.24, left.22 → right.18, left.23 → right.25, left.24 → right.22, left.25 → right.27, left.27 → right.15
- Returned but not counted (7): left.0 → right.0, left.4 → right.2, left.5 → right.3, left.12 → right.13, left.13 → right.14, left.20 → right.11, left.22 → right.8

