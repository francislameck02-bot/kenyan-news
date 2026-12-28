# Milestone 1.4A · Controlled decoding study · 22 December 2026

**READY WITH LIMITATIONS**. Keep greedy decoding as the application default pending independent bilingual review. The study compares raw drafts and engineering costs. No reference translations, human scores or quality winner are claimed.

## Scope and changes

Can decoding alone reduce repetition or improve factual preservation at an acceptable CPU cost? Added configs/decoding_experiments.json, configs/decoding_dev_v1.json, scripts/run_decoding_experiments.py, scripts/decoding_results.py, scripts/profile_document.py, tests/test_decoding_experiments.py and this report. Kept the provider, application, routes, default parameters, training data and dependencies unchanged. The experiment helpers live in scripts because none is needed by the production candidate.

## Data, hardware and model revisions

- Run runs/m14a-f0b6faa1d5f24aa29e1f24feefb75620. Only development examples D01–D05 (M1.2 standalone inputs) and D06–D15 (M1.3 headline and nine body sentences). Never frozen gold. Manifest records origin, IDs, challenges and SHA-256 over UTF-8 text. Verified against scripts/smoke_test_nllb.py, examples/news_story.txt via the existing segmenter and previous raw outputs. No extra comparison inputs.
- Archived reference runs for reproduction only are runs/m12-20261221T172541717862Z and runs/m13/verified.*. Their local files are required by the reproduction gate. No previous output was overwritten.
- Windows x64, Intel Core i5-10310U, 4 physical and 8 logical CPUs, 15.78 GiB RAM, Python 3.12.10, torch 2.16.0+cpu, Transformers 5.27.1. Cached facebook/nllb-200-distilled-600M at f8d333a098d19b4fd9a8b18f94170487ad3f821d. NllbTokenizer, eng_Latn 256047 → forced swh_Latn 256168, no truncation of input. FP32 CPU, four intra-op threads and one inter-op, batch one, eval and inference mode. Greedy or beam search, sampling off, maximum 256 new tokens. Other options inherited unchanged. Per-configuration generation arguments were validated using a deep copy of the installed Transformers generation config. Each provider view references the same model and tokenizer but owns its call arguments. The run stores full settings before library fallback defaults in decoding_configs.json.
- A separate D01 warm-up precedes timing. Reproduce the baseline first and stop on any difference in raw text or input/output token counts. All 15 matched. Same loader, checkpoint, input spans, token counts, direction and decoding controls as the earlier runs. Historical token ID arrays were not stored, so exact per-token comparisons beyond counts are unavailable.
- A is always first for verification, an order confound. B–F rotate by one position per source, each appearing three times per position. This balances positions but cannot eliminate thermal drift, cache effects, interactions between neighbors or load from other applications. No parallel inference.

| ID | Configuration | Beams | Repetition penalty | Block repeated n-grams |
|---|---|---:|---:|---:|
| A | greedy_baseline | 1 | 1.0 | off |
| B | beam_3 | 3 | 1.0 | off |
| C | beam_5 | 5 | 1.0 | off |
| D | repetition_penalty_1_1 | 1 | 1.1 | off |
| E | no_repeat_ngram_3 | 1 | 1.0 | 3 |
| F | beam_3_repetition_1_1 | 3 | 1.1 | off |

## Measurement definitions

perf_counter surrounds provider.translate including source tokenization, generation and decoding. Total inference sums measured calls only. Generated token counts include target and EOS when present and exclude decoder start. Throughput divides total generated tokens by total inference seconds. Nearest-rank p95 selects sorted rank ceil(0.95 × 15) = 15, identical to maximum here. These are descriptive observations on short inputs, not throughput guarantees.

psutil samples RSS and available system RAM approximately every 100 ms and at each call's boundaries. Per-configuration extrema include retained allocations in a shared process. They cannot isolate incremental beam memory. Sampling may miss brief peaks.

For each draft, casefold and extract Unicode word runs with Python regex \w+. For n = 1, 2, 3 count all overlapping word n-grams, with T windows and U distinct windows. Repetition frequency = (T − U)/T, or zero for no windows. Report an unweighted mean across successful drafts. Adjacent repetition counts drafts with an immediately repeated block of 2–5 words. The model's blocking constraint works on token IDs, not these word windows. Legitimate forms such as ndogo ndogo and recurring function words may contribute. Ratio is generated tokens divided by source tokens, averaged by draft. Shorter is not necessarily better.

Existing checks compare numeric value multisets and percentage context, accounting for common separator changes, dotted clock times and asilimia. They miss changed units, number words, misplaced values and semantic substitutions. Copying means a normalized full word-sequence match of at least four words. Repetition, ratio, numerical and copying signals are review prompts only. See predictions.jsonl for row-level flags, differences and diagnostics.

## Results by configuration, English → Swahili

Manifest checksum 08afd8645d95fb6745c89eff3290300d4cba74727b0c5ec7fbed63646193fc37. All six configurations completed 15 inputs and 258 source tokens each, with zero failures, empty results, copying flags or truncations. There are 90 unique prediction keys and 577.71 seconds of measured inference.

| ID | Total s | Mean s | Median s | Min s | P95/max s | New tokens | Tokens/s | Peak RSS GiB | Min available GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 72.43 | 4.83 | 4.77 | 2.95 | 6.84 | 295 | 4.07 | 2.82 | 0.88 |
| B | 121.73 | 8.12 | 8.57 | 5.07 | 10.84 | 293 | 2.41 | 2.85 | 0.26 |
| C | 131.87 | 8.79 | 8.76 | 5.60 | 12.97 | 295 | 2.24 | 2.89 | 0.61 |
| D | 66.01 | 4.40 | 4.54 | 2.81 | 6.11 | 292 | 4.42 | 2.86 | 0.82 |
| E | 69.15 | 4.61 | 4.74 | 2.65 | 6.51 | 295 | 4.27 | 2.85 | 0.80 |
| F | 116.52 | 7.77 | 8.18 | 5.26 | 9.73 | 293 | 2.51 | 2.85 | 0.76 |

| ID | Changed from A | Unigram % | Bigram % | Trigram % | Adjacent rows | Flagged rows | Numeric warnings | Mean ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0 | 5.60 | 0.70 | 0.00 | 1 | 1 | 0 | 1.152 |
| B | 6 | 4.41 | 0.00 | 0.00 | 0 | 0 | 0 | 1.150 |
| C | 8 | 3.67 | 0.00 | 0.00 | 0 | 0 | 0 | 1.158 |
| D | 4 | 3.85 | 0.39 | 0.00 | 1 | 1 | 0 | 1.142 |
| E | 0 | 5.60 | 0.70 | 0.00 | 1 | 1 | 0 | 1.152 |
| F | 6 | 4.41 | 0.00 | 0.00 | 0 | 0 | 0 | 1.150 |

A and E matched text for text, as did B and F. A and E flagged D03 for repeated_phrase and repeated_ngram. D flagged D03 for repeated_phrase. No missing or added numeric values or percentage warnings appeared. The flags missed the fishing substitution, administrative unit changes and unsupported reference to children. Identical outputs with different latencies also show why small timing differences should not determine the production default.

### Memory interruption and session accounting

All configurations shared one model for rows 1–87. After row 87 (B on D15), system memory dipped to 281,333,760 bytes available. The runner stopped and preserved those rows. One restart failed the 3 GiB preflight. The next loaded the same pinned checkpoint in a new process for rows 88–90 (D15 C, D and E). This deviates from a single uninterrupted process. No two model instances ran concurrently. Compare D15 timing cautiously. Earlier two attempts completed only warm-up and stopped at the initial 1 GiB guard. A recovery wait was then introduced for transient dips. The final runner waits up to 90 seconds below 768 MiB before a call and stops after a sampled dip below 512 MiB during a call. These local safeguards cannot guarantee enough RAM.

| Session | Rows | Start available GiB | Tokenizer s | Model s | Excluded warm-up s | Session s |
|---|---|---:|---:|---:|---:|---:|
| 1 | none | 3.31 | 3.64 | 13.57 | 6.76 | 74.74 |
| 2 | none | 3.69 | 3.56 | 9.06 | 3.73 | 27.39 |
| 3 | 1–87 | 3.50 | 3.35 | 8.72 | 3.73 | 649.06 |
| 4 | 88–90 | 3.29 | 2.62 | 8.86 | 7.15 | 45.11 |

## Targeted analysis

These are observations for bilingual adjudication. They do not certify semantic improvements.

- D02 financial allocation. C uses imetenga where A uses ilitoa. D removes ili. All keep the numeric amount. Check the distinction between allocating and disbursing funds and the tense.
- D03 inflation. A/E repeat kiwango cha three times, D still repeats it twice. B/F use uvuvi (fishing), introducing a different subject. C keeps inflation in English. All retain 5.2, 4.8 and June. A repetition decrease alone conceals a major semantic risk.
- D04 denial. C uses ulifutwa versus ulikataliwa elsewhere, a possible cancellation versus rejection distinction. B/C/F use Mawaziri instead of Waziri. Check the official title, allegation and denial separately.
- D05, D08, D13 and D15 administration. All weather drafts use mikoa. D08 alternates Shirikisho (A/D/E), Kaunti (B/F) and Wilaya (C). D13 keeps Wilaya throughout. On D15 all three beam settings replace Kaunti with Wilaya, a possible regression.
- D08 and D12 equipment. All use mizinga in D08 and masanduku (boxes) in D12. C changes the institution to Mamlaka ya Rasilimali za Maji and the verb to itachunguza. All retain WRA. The equipment mismatch survives.
- D10 spoken time. All show 10:30 asubuhi. Dakt. versus Dk varies. Matching digits cannot establish correct spoken clock localization.
- D11 supplier. All produce the same muuzaji wording. Ask whether vendor versus supplier and simple past versus present perfect preserve the intended status. Negation alone is insufficient.
- D14 deliveries. A/D/E introduce watoto and do not clearly convey a delay to first deliveries. B/C/F omit that unsupported reference and include kuchelewesha and utoaji wa kwanza. Review whether delivery meaning and uncertainty survive in context.

## Raw comparison

The side-by-side UTF-8 CSV covers all 15 inputs. Below, identical raw strings are printed once per source with every contributing ID. No post-editing.

### D01 · The government has announced new measures to support small businesses.

- **A, B, C, D, E, F** Serikali imetangaza hatua mpya za kusaidia biashara ndogo ndogo.

### D02 · The Kwale County Government allocated KSh 250 million to improve healthcare services in Kinango.

- **A, B, E, F** Serikali ya Kaunti ya Kwale ilitoa KSh milioni 250 ili kuboresha huduma za afya huko Kinango.
- **C** Serikali ya Kaunti ya Kwale imetenga KSh milioni 250 ili kuboresha huduma za afya huko Kinango.
- **D** Serikali ya Kaunti ya Kwale ilitoa KSh milioni 250 kuboresha huduma za afya huko Kinango.

### D03 · The inflation rate decreased from 5.2 percent to 4.8 percent in June.

- **A, E** Kiwango cha kiwango cha kuongezeka kwa kiwango cha juu kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni.
- **B, F** Kiwango cha uvuvi kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni.
- **C** Kiwango cha inflation kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni.
- **D** Kiwango cha kiwango cha kuongezeka kwa fedha kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni.

### D04 · The Cabinet Secretary denied allegations that the project had been cancelled.

- **A, D, E** Katibu wa Baraza la Waziri alikataa madai kwamba mradi huo ulikataliwa.
- **B, F** Katibu wa Baraza la Mawaziri alikataa madai kwamba mradi huo ulikataliwa.
- **C** Katibu wa Baraza la Mawaziri alikataa madai kwamba mradi huo ulifutwa.

### D05 · Heavy rainfall is expected in Mombasa, Kilifi and Kwale counties over the next three days.

- **A, B, C, E, F** Mvua kubwa inatarajiwa katika mikoa ya Mombasa, Kilifi na Kwale katika siku tatu zijazo.
- **D** Mvua kubwa inatarajiwa katika mikoa ya Mombasa, Kilifi na Kwale kwa siku tatu zijazo.

### D06 · Kwale schools prepare for a rainwater trial

- **A, B, C, D, E, F** Shule za Kwale zinajitayarisha kwa majaribio ya maji ya mvua

### D07 · The Kwale County Government announced a rainwater trial on Jan. 15, 2026.

- **A, B, C, D, E, F** Serikali ya Kaunti ya Kwale ilitangaza jaribio la maji ya mvua mnamo Januari 15, 2026.

### D08 · The county set aside KSh 2.5 million for tanks at six schools.

- **A, D, E** Shirikisho hilo lilitenga sh. milioni 2.5 kwa ajili ya mizinga katika shule sita.
- **B, F** Kaunti hiyo iliweka ksh milioni 2.5 kwa ajili ya mizinga katika shule sita.
- **C** Wilaya imeweka ksh milioni 2.5 kwa ajili ya mizinga katika shule sita.

### D09 · Officials said water use could fall by 4.8 percent.

- **A, B, C, D, E, F** Maafisa walisema matumizi ya maji yanaweza kupungua kwa asilimia 4.8.

### D10 · Dr. Amina Hassan briefed teachers in Kinango at 10.30 a.m. on Friday.

- **A, D, E** Dk Amina Hassan aliwajulisha walimu katika Kinango saa 10:30 asubuhi siku ya Ijumaa.
- **B, C, F** Dakt. Amina Hassan aliwajulisha walimu katika Kinango saa 10:30 asubuhi siku ya Ijumaa.

### D11 · “We have not selected a supplier,” she said.

- **A, B, C, D, E, F** "Hatukuchagua muuzaji", alisema.

### D12 · The Water Resources Authority (WRA) will inspect the tanks.

- **A, B, E, F** Mamlaka ya Mali ya Maji (WRA) itaangalia masanduku hayo.
- **C** Mamlaka ya Rasilimali za Maji (WRA) itachunguza masanduku hayo.
- **D** Mamlaka ya Mali za Maji (WRA) itaangalia masanduku hayo.

### D13 · Teachers from Kilifi County will visit the schools in March.

- **A, B, C, D, E, F** Walimu kutoka Wilaya ya Kilifi watatembelea shule hizo mwezi Machi.

### D14 · Heavy rain may delay the first deliveries.

- **A, D, E** Huenda mvua kubwa ikawazuia watoto hao kutoa.
- **B, C, F** Mvua kubwa inaweza kuchelewesha utoaji wa kwanza.

### D15 · The county will publish a progress report in June.

- **A, D, E** Kaunti itachapisha ripoti ya maendeleo mwezi Juni.
- **B, C, F** Wilaya itachapisha ripoti ya maendeleo mwezi Juni.

## Blinded review

Give reviewers only blind_human_review.csv. Keep this report, the mapping, summary and comparisons separate until scoring is locked. The sheet is UTF-8 with BOM for Excel. Thirty unique source–draft pairs appear in random order under random IDs. All eight human fields are blank. Save separate reviewer copies and preserve IDs and raw text. Rate adequacy, fluency, terminology and factual accuracy from 1 (unusable) to 5 (fully satisfactory). Mark critical error yes/no, record category and evidence, and put any suggested correction in its own column. Flag insufficient context. Prioritize actors, attribution, amounts, uncertainty, administrative units and unsupported additions. Reconcile disagreements before joining review_mapping.json by review_id to recover every contributing configuration. Do not count identical outputs as independent votes.

## M1.3 timing investigation

The original 52.396 s minus 1.581, 5.374, 0.003 and 37.838 leaves 7.600 s. The archived metrics separate about 4.465 s between runtime and service, 2.874 s inside service outside those four fields, and 0.197 s between CLI and runtime. The original timer excluded Python startup and teardown. The archived fields cannot retrospectively identify every individual import.

A separate offline instrumented CLI invocation reproduced all ten archived document drafts. It intentionally timed imports up front in a fresh process. The new wall clock inside the profiler was 55.961 s. Git Bash time measured 57.162 s including an additional 1.201 s outside the timed region (startup, profiler setup, reporting and shutdown). Timing categories below are mutually exclusive.

| Stage | Seconds |
|---|---:|
| Application imports | 0.096 |
| psutil import | 0.044 |
| torch import | 4.898 |
| Transformers Auto imports | 3.588 |
| Tokenizer including cache lookup | 2.229 |
| Model setup including cache lookup | 5.090 |
| Segmentation and token preflight | 0.003 |
| Translation including tokenization and decode | 39.378 |
| Integrity review and ID audit | 0.005 |
| JSON encoding | 0.001 |
| CLI setup and I/O outside measurement | 0.605 |
| Unassigned residual | 0.025 |

Imports account for about 8.63 s in this replay and are the leading explanation for the historical gap. The replay is not a precise decomposition of the old run. Reconstruction, sampling setup and teardown, progress, orchestration and measurement overhead are not individually isolated. The background sampler overlaps other stages and its time is not added again.

## Commands and evidence

From the root in Git Bash using the local cached checkpoint and archived files above. A fresh invocation creates a new run. Random reviewer IDs, order, run ID and timing will vary.

~~~bash
source .venv/Scripts/activate
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_PROGRESS_BARS=1 python -u -m scripts.run_decoding_experiments
~~~

To resume an interrupted run supply its printed directory. This execution used the following command. Never run concurrent writers in one directory. The schedule, baseline records, manifest, environment and effective settings are checked before accepting a saved prefix. Completed rows are preserved via atomic file replacement.

~~~bash
source .venv/Scripts/activate
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_PROGRESS_BARS=1 python -u -m scripts.run_decoding_experiments --resume runs/m14a-f0b6faa1d5f24aa29e1f24feefb75620
~~~

Offline verification and profiling commands follow. For a new profile substitute the newly created folder with no existing profile files.

~~~bash
source .venv/Scripts/activate
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
python -c 'import sys,news.cli; assert not {"torch","transformers","psutil"} & sys.modules.keys()'
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_PROGRESS_BARS=1
time python -m scripts.profile_document runs/m14a-f0b6faa1d5f24aa29e1f24feefb75620
~~~

32/32 offline tests passed including all 23 earlier tests. The route planner retained direct Somali and Dholuo, one shared Swahili pivot for Kamba and manual Duruma. CLI imports stayed lightweight. Verified 90 unique prediction keys, all 30 distinct reviewer pairs, all blank scoring fields and exact mapping back to every source, draft and configuration. Output directory is ignored by Git.

## Limitations and next action

Keep the default unchanged. For M1.4B, first conduct blinded bilingual review and adjudicate critical errors. If further timing evidence is needed, repeat on a quieter machine with more available RAM and multiple balanced rounds after verifying the baseline. Include a separate development challenge set for financial meaning, administrative levels, ambiguity and unsupported additions. Do not reuse these inputs as frozen acceptance data. No M1.4B work was performed.
