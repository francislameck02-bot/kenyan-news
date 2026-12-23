# Milestone 1.3 · Document translation · 21 December 2026

**READY WITH LIMITATIONS**. A cached CPU model translated one complete fictional English document twice. Both runs returned the same ten raw drafts. Structural checks passed. Serious meaning errors require bilingual review before any editorial use.

## Scope and changes

Added news/segment.py for source spans, news/checks.py for review signals, news/translate.py for a callable sequential service, news/document_run.py for CPU configuration and memory sampling, tests/test_documents.py, examples/news_story.txt and this report. Updated news/cli.py, news/providers/nllb.py and README.md. Existing routing and environment dependencies are unchanged. No training, evaluation data, new model downloads or approvals.

The service accepts decoded text and an existing provider. It returns structured rows, reconstructed text, metrics and review data. CLI handles UTF-8 BOM removal, exclusive output creation, progress and exit codes. Offsets address Unicode characters in decoded text including original line endings. The default document ID is the SHA-256 source revision unless the caller supplies an ID. Segment IDs are relative to that revision. Each run gets a UUID.

## Segmentation and integrity

A small local rule set keeps offline operation deterministic without another tokenizer package or language model. Blank lines define paragraphs. An unpunctuated opening line can be a separate headline. Rules inspect terminal punctuation, quotes, titles, months, dotted abbreviations and context. This deliberately favors auditable offsets over broad language coverage. Ambiguous initials, wrapped prose, abbreviations and unusual quote attribution can still missegment.

The real NLLB tokenizer counts specials with truncation disabled. Above 512 source tokens try clause boundaries at semicolons, colons and selected comma-conjunction pairs with following whitespace. Retain parent ID, original count, child counts and subdivision flags. Reject an unfit clause as a failed whole sentence. This conservative method can miss valid split points. No subdivision was needed in this story.

Use separator_before, raw text and separator_after for reconstruction. No post-editing. Missing outputs, errors and exhausted generation produce incomplete status and explicit placeholders. Advisory checks never rewrite drafts. See README for thresholds. Verified exact source and draft reconstruction, offsets and unique IDs across a headline and three paragraphs of three sentences each.

## Data, hardware and model revisions

- Fictional development input only. Exclude from frozen gold, training and acceptance. Revision ebd6b7e1cb6a9474e027ed06d13d208b70b75c1fc24fafe5e1002662f531d17c.
- facebook/nllb-200-distilled-600M at f8d333a098d19b4fd9a8b18f94170487ad3f821d. Cached only. Transformers 5.27.1 and torch 2.16.0+cpu, Python 3.12.10, Intel Core i5-10310U, 4 physical and 8 logical cores. One FP32 model, four CPU threads, one inter-op thread, batch one, eval and inference mode. eng_Latn → swh_Latn, greedy one beam, sampling off, 256 new tokens.
- Final run 893c122503494b5580c08c22083a43b6. Local artifacts under runs/m13/verified.jsonl, verified.swh.txt, verified.metrics.json and verified.review.json. The name identifies the structural recheck only. No language approval.

## English source

Kwale schools prepare for a rainwater trial

The Kwale County Government announced a rainwater trial on Jan. 15, 2026. The county set aside KSh 2.5 million for tanks at six schools. Officials said water use could fall by 4.8 percent.

Dr. Amina Hassan briefed teachers in Kinango at 10.30 a.m. on Friday. “We have not selected a supplier,” she said. The Water Resources Authority (WRA) will inspect the tanks.

Teachers from Kilifi County will visit the schools in March. Heavy rain may delay the first deliveries. The county will publish a progress report in June.

## Swahili draft with original separators

Shule za Kwale zinajitayarisha kwa majaribio ya maji ya mvua

Serikali ya Kaunti ya Kwale ilitangaza jaribio la maji ya mvua mnamo Januari 15, 2026. Shirikisho hilo lilitenga sh. milioni 2.5 kwa ajili ya mizinga katika shule sita. Maafisa walisema matumizi ya maji yanaweza kupungua kwa asilimia 4.8.

Dk Amina Hassan aliwajulisha walimu katika Kinango saa 10:30 asubuhi siku ya Ijumaa. "Hatukuchagua muuzaji", alisema. Mamlaka ya Mali ya Maji (WRA) itaangalia masanduku hayo.

Walimu kutoka Wilaya ya Kilifi watatembelea shule hizo mwezi Machi. Huenda mvua kubwa ikawazuia watoto hao kutoa. Kaunti itachapisha ripoti ya maendeleo mwezi Juni.

## Review findings

Initial runs/m13/story.jsonl raised number_missing and number_added on p0003.s0001 because 10.30 a.m. became 10:30 asubuhi. Added a comparison-only normalization for dotted English clock notation with a meridiem and a regression test. Final automated result was zero flagged rows and no structural issues. Neither source nor model output was rewritten.

Manual observations for further review, without gold references or quality scores:

- p0002.s0002 uses Shirikisho for the county and mizinga for tanks. Verify the institution, equipment and amount.
- p0003.s0002 may shift the temporal meaning of the negation. In p0003.s0003 the authority name needs checking and tanks become masanduku.
- p0004.s0001 uses Wilaya for County. In p0004.s0002 the forecast introduces children and loses the intended delay to first deliveries. This is a substantial factual error.
- Number matching cannot establish semantic accuracy, currency scale, regional usage or preservation of uncertainty. No approval is implied by complete status.

## Performance and results by route

English to Swahili only. 10 successful, 0 failed, 0 truncated, 0 subdivided. 160 input tokens and 180 generated tokens. Input includes specials and output excludes decoder start. Individual latency includes tokenization, generation and decoding.

| Segment | Input | Generated | Seconds |
|---|---:|---:|---:|
| p0001.s0001 | 11 | 19 | 3.917 |
| p0002.s0001 | 18 | 22 | 4.293 |
| p0002.s0002 | 18 | 22 | 4.321 |
| p0002.s0003 | 15 | 16 | 3.344 |
| p0003.s0001 | 23 | 24 | 6.048 |
| p0003.s0002 | 16 | 13 | 2.736 |
| p0003.s0003 | 18 | 19 | 4.029 |
| p0004.s0001 | 15 | 19 | 3.716 |
| p0004.s0002 | 13 | 12 | 2.544 |
| p0004.s0003 | 13 | 14 | 2.890 |

perf_counter measured tokenizer initialization 1.581 s, model initialization 5.374 s, segmentation including token checks 0.003 s, inference 37.838 s, mean 3.784 s, median 3.817 s and aggregate 4.757 new tokens per inference second. CLI elapsed 52.396 s through preparation of metrics, excluding final metrics write and process teardown. Remaining time includes imports and setup. Cache lookups were 0.0068 s for metadata/tokenizer and 0.0006 s for weights.

psutil sampled at approximately 100 ms intervals during the runtime. Total RAM 15.78 GiB, initially available 4.72 GiB, minimum observed available 1.95 GiB, peak observed process RSS 2.82 GiB. Brief peaks may be missed. M1.2 first run also peaked at 2.82 GiB and averaged about 5.45 s per sentence. Different text, lengths and cache conditions preclude a speedup claim.

## Warning investigation and commands

The pinned generation_config.json contains max_length 200. Transformers 5.27.1 generation/utils.py checks self.generation_config.max_length in has_default_max_length and warns in _prepare_generated_length when max_new_tokens is also set. Cleared the loaded model's total length with model.generation_config.max_length = None. No global filters. The explicit 256 new-token limit still controls generation. Compared runs/m12-20261221T174644191933Z/results.jsonl with runs/m12-20261221T172541717862Z/results.jsonl. Five identical drafts and zero captured warnings on the new run.

~~~bash
source .venv/Scripts/activate
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
python -c 'import sys,news.cli; assert not {"torch","transformers","psutil"} & sys.modules.keys()'
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_PROGRESS_BARS=1 python -m scripts.smoke_test_nllb --offline
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_PROGRESS_BARS=1 python -m news.cli translate --input examples/news_story.txt --targets swh --output runs/m13/story.jsonl --offline
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_PROGRESS_BARS=1 python -m news.cli translate --input examples/news_story.txt --targets swh --output runs/m13/verified.jsonl --offline
~~~

Use a fresh output stem when repeating. 23/23 offline tests passed including all 13 earlier tests. Planner retained direct Somali and Dholuo, one shared Swahili pivot, Kamba via Swahili and manual Duruma. CLI import did not load torch, Transformers or psutil. Offline doubles were separate from both real document runs.

## Limitations and next action

For M1.4 prioritize bilingual review of actors, equipment, negation, units and forecast meaning. Add focused review cases for these failures and ambiguous boundaries without using this development story as gold. Retain the sequential FP32 baseline and aim for 6 GiB available before loading. No M1.4 implementation started.
