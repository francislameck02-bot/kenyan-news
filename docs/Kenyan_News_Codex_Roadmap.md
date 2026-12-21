# Kenyan multilingual news | Codex implementation handover

21 December 2026 · Research and implementation plan · Python · Non-commercial research and engineering project

## 1. Product contract

An editor supplies an English news script and selects one or more of Swahili, Somali, Dholuo, Kamba and Duruma. Return a complete editable draft per requested language, its review status and highlighted risks. A Kamba-only request must work without asking the user to supply Swahili. Keep any intermediate Swahili available to reviewers. Translation is the first phase. The full project includes approved written scripts and reviewed narration for all five languages. English audio input is optional.

This is a planning document. No local checkpoint, evaluation result, model licence clearance, volunteer capacity or GPU availability is assumed. All timings, targets and filenames below are proposals. The source documents are Edna's Multilingual News Pipeline research compilation and East African TTS & Translation Integration Guide, supplemented by the source links in section 7. Gikuyu and Maa in the guide are outside this pilot.

## 2. First instructions for Codex

Use this file as the project brief. Read repository instructions and inspect existing files first. Work one milestone at a time. Start with M1. Keep working code and existing environment conventions. Write the run command, tests, measured results, open issues and next action into a short milestone report. Never invent reference translations, scores, recordings, checkpoint identifiers or reviewer approval. Distinguish examples, mock runs, real model runs and human-verified results in every report.

- Build a Python package with a CLI first. Keep normalization, routing, inference, validation and scoring independent of FastAPI. Use typed records, UTF-8, a locked environment and reproducible run settings. Keep data, credentials, weights and private recordings out of Git.
- Suggested modules under src/news/ include schemas.py, segment.py, routes.py, providers/, translate.py, checks.py, evaluation/, cli.py, api.py and worker.py. Keep tests/, configs/, data/manifests/ and reports/ separate. Adapt names to the existing repository.
- Start with Python, PyTorch, Transformers, SentencePiece and Pydantic. Add SacreBLEU and a table library for evaluation. Add PEFT only for tuning. Add FastAPI, Uvicorn and a job store when the translation flow works. Use SQLite for a small local job queue or another existing durable store. DuckDB is optional for analysis. Record actual compatible versions after a smoke test.
- Run offline tests with small fixtures on every change. Mark actual inference tests separately. A mock cannot establish language quality. No paid infrastructure is assumed.
- Keep each reference version immutable. Log revisions and invalidate downstream drafts and approvals if English or a relevant pivot changes. Track who can use or redistribute every source, recording and edit.

### First Codex prompt

> Read this handover and the repository instructions. Implement M1 only. Inspect the environment, propose a minimal file layout, then build the English-script CLI, a configurable NLLB provider and a route registry. Run offline tests and a real English-to-Swahili smoke test if the checkpoint is accessible. Preserve paragraph order, detect truncation, and return an explicit unsupported status for unavailable routes. Report exactly what ran and show the next reproducible command. Do not start training, API or audio work.

## 3. Proposed routing

| Requested output | First route to test | Comparison or fallback |
|---|---|---|
| Swahili | English → Swahili, NLLB-600M | Compare a second accessible system on the same stories |
| Somali | English → Somali, NLLB-600M | Compare via Swahili |
| Dholuo | English → Dholuo, NLLB-600M | Compare via Swahili |
| Kamba | English → Swahili → Kamba, NLLB-600M for both legs | Direct NLLB and Safari if accessible |
| Duruma | English → Swahili → Duruma, Safari candidate pending access | Human translation from approved Swahili with English fact check |

Treat these as hypotheses. For NLLB use eng_Latn, swh_Latn, som_Latn, luo_Latn and kam_Latn. Duruma has no native NLLB target. Do not pass dug_Latn to NLLB or silently substitute another language. Provider tags differ. Verify supported tokens at startup. For NLLB set the correct source language on each leg and force the target token. Avoid sharing mutable tokenizer language settings across concurrent requests.

Translate Swahili once per source revision when needed. Reuse it for requested pivot routes. Run independent routes concurrently only if capacity permits. For the reviewed workflow, pause dependent routes until Swahili is approved. For the automated experiment, use raw Swahili in an isolated run. Never reuse a human-approved pivot in that experiment. Cache by source revision, language pair, model revision, adapter, glossary, decoding settings and pivot revision. Never expose another user's cached results.

## 4. Milestones and acceptance criteria

Planning estimate for a part-time solo developer with volunteer review. Weeks indicate sequence and may move with review capacity. Recruit reviewers early, especially for written Duruma. Do not block available languages on inaccessible resources.

| Milestone | Window | Work and deliverables | Exit evidence |
|---|---|---|---|
| M1 · First translation | Week 1 | English text → Swahili CLI, route configuration, real NLLB provider, JSONL drafts, setup notes | One real story translated end to end. Tests cover empty input, paragraph order, unsupported language and long input. Mark real run pending if blocked |
| M2 · Multilingual drafts | Week 2 | Direct Somali and Dholuo, direct and pivot Kamba, explicit Duruma status, intermediate outputs, timing logs | Five requested targets each return a traceable draft or explicit reason. Shared pivot runs once. A failed language does not erase successes |
| M3 · Pilot references | Weeks 2–3 | 10 original or permitted stories, about 50 sentences, fact sheets, glossary v1, translation forms and review rubric | Each evaluated language has independent reviewed references. List missing language coverage and reviewer disagreements. Treat this pilot as development data |
| M4 · Baseline evaluation | Week 4 | Blinded comparisons, per-language scorecard, error examples, latency and editing-time report | Compare routes on identical stories. Record provisional routing decisions and uncertainties. No tuning before baseline |
| M5 · News benchmark | Weeks 5–7 | Expand to 40 stories total, about 200 sentences, freeze evaluation partitions, source register and dataset card | No overlap by event or near duplicate across splits. References adjudicated, versioned and hidden from tuning. Report counts per language |
| M6 · Targeted adaptation | Weeks 8–9, optional | Separate training corpus, adapter experiments where justified, validation comparison, rollback instructions | Retain an adapter only if validation shows a useful gain without increased critical harm. A documented decision to keep the baseline is valid |
| M7 · Text service | Weeks 10–11 | FastAPI, durable jobs, worker, review actions, versioned exports and integration tests | Submit English once, fetch requested drafts, correct one, approve and export. Retry safely after restart. No stale approvals |
| M8 · Translation acceptance | Week 12 | Locked test run, error audit, route matrix, hardware and cost notes, reviewer feedback and demo | Decide separately per language whether to proceed with review, collect more data or remain manual. Document any missing evidence |
| M9 · Narration and listening tests | After text evaluation | Optional English ASR, spoken scripts, synthetic and human narration, native listening study | Independent ASR, voice and comprehension reports. Only approved audio can be exported as final |
| M10 · Integrated project acceptance | After M9 | Reproducible end-to-end runs, setup and operations guide, final evaluation and documented limitations | Demonstrate English input through reviewed text and narration for all five languages. Report manual steps separately. Verify that corrections invalidate outdated audio and that approved text and audio refer to the same revision. |

The 12-week estimate covers the translation phase only. Schedule narration and final integration after measuring recording and review capacity. Early pilot samples calibrate the benchmark. They do not define completion.

### Proposed CLI and interfaces

The following commands are implementation targets. They have not been executed.

~~~bash
python -m news.cli translate --input story.txt --targets swh --output drafts.jsonl
python -m news.cli translate --input story.txt --targets som luo kam dug --output batch.jsonl
python -m news.cli evaluate --predictions batch.jsonl --references dev.jsonl --output reports/baseline
~~~

Store story_id, event_id, source_revision, segment_id, paragraph index, source text, target, route, parent segment IDs, pivot revision, provider and revision, run_id, draft, flags, timings and status. Keep model predictions separate from references and edited text. Allow one source segment to map to multiple translated sentences. Test for omissions, duplicated segments and missing output. Record a length-limit failure or split at a reviewed boundary. Never silently truncate.

FastAPI contract for M7

- POST /v1/translations accepts the example below and returns HTTP 202 with a job ID. Validate target choices and deduplicate repeat submissions with an idempotency key.
- GET /v1/translations/{job_id} returns per-language status, output revision, flags and errors. Distinguish queued, running, awaiting_pivot_review, awaiting_review, needs_human_translation, approved and failed.
- POST /v1/translations/{job_id}/reviews stores reviewer identity, language, expected revision, decision and correction. Reject stale approvals. Limit approval to authorized reviewers.
- GET /v1/translations/{job_id}/export returns approved revisions only. Provide a clearly marked draft view separately.

~~~json
{"source_language":"eng","text":"The assembly has not approved the proposal.","targets":["kam","som"]}
~~~

Keep weights loaded in a separate worker with bounded concurrency. Start with one worker per available device and measure memory before scaling. Async HTTP improves responsiveness. It does not reduce model compute time. Use timeouts, retry limits and recoverable job leases. Test duplicate requests, queue recovery, a changed pivot, partial failure and Kamba-only output. See [FastAPI background task guidance](https://fastapi.tiangolo.com/tutorial/background-tasks/).

## 5. Build the Kenyan news benchmark

Use 10 pilot stories across politics, business, county news, weather, health, courts, agriculture, education, sports and emergency announcements. Expand with original scripts based on verified facts and rights-cleared broadcasts. Store source URL or original-author ID, date, permission, geography, domain and event. Include Kenyan names, ambiguous pronouns, conflicting numbers, quotes, tense, allegations, percentages, acronyms and long sentences. Sample different counties. Keep authentic news and authored stress cases identifiable.

For the 40-story benchmark, keep the 10 pilot stories for development, add 10 new validation stories and 20 new frozen test stories. Assign by event before collecting variations. Keep minimal pairs and rewrites together. Example pair for a challenge appendix, “The assembly approved the bill” and “The assembly did not approve the bill.” Separate challenge scores from ordinary news. Use the same partitions across languages. Longer-term target is 200 stories or about 1,000 sentences, with an approximate 60/25/15 mix of authentic, controlled and difficult material. Expand with new events when repeatedly consulting a test set.

1. A bilingual reviewer verifies the English story and annotates actor, action, object, location, date, currency, magnitude, units, attribution, negation, uncertainty and legal status. Give each fact a stable ID and acceptable equivalent forms.
2. Agree on local variety, spelling, loanwords, names and broadcast style. Build the glossary from development material only. Preserve Unicode and meaningful marks. Do not assume masking works. Test raw and protected inputs, checking for lost placeholders.
3. Create human references independently of system drafts. Prefer direct English references to judge end-to-end fidelity. For a Swahili-based reference, record that provenance and have another reviewer verify against English. Store accepted alternatives. Where possible use two translators and an adjudicator. Record single-review limitations explicitly.
4. Blind and randomize drafts. Review the whole story against English and score adequacy, fluency and news style from 1 to 5. A score of 1 means unusable, 3 requires noticeable edits and 5 is ready to read. Mark severity, affected fact ID, correction, and time. Double-score a subset and report agreement before adjudication. For a volunteer pilot, start with 10 common items.
5. Freeze references, split manifest and checksums. Keep test examples out of training, prompts, retrieval, glossary tuning and synthetic generation. Do not approve generated references automatically.

Example development record, fictional and deliberately incomplete

~~~json
{"story_id":"dev01","event_id":"fiction01","segment_id":"s1","split":"dev","domain":"county","source_kind":"authored","text_en":"The assembly has not approved the KSh 15 million proposal.","facts":[{"id":"f1","action":"approve","negated":true,"actor":"assembly"},{"id":"f2","currency":"KES","amount":15000000}],"references":{"swh":null,"som":null,"luo":null,"kam":null,"dug":null},"review_status":"pending"}
~~~

## 6. Evaluate before tuning

For each feasible target run A direct English, B human-approved Swahili → target, and C English → raw machine Swahili → target. Score all against English facts. Score the first leg separately. Hold second-leg settings fixed between B and C. B minus C in percentage points estimates the effect of pivot quality on these stories. Compare A with C for fully automated routing. Compare reviewed workflows using total human time, including the shared pivot. Do not attribute route differences solely to language choice when models differ.

| Metric | Computation and use |
|---|---|
| Fact preservation | Correctly conveyed source facts / all annotated source facts. Missing facts count as failures. Count unsupported added claims separately |
| Critical error rate | Stories containing at least one critical error / evaluated stories. Also list counts of errors per 100 source sentences and separate raw from reviewed output |
| Entity and number accuracy | Correct source mentions / expected mentions by type. Normalize equivalent amounts, dates, units and aliases. Verify who did what to whom |
| Minimal-pair accuracy | Pairs with both meanings preserved / all pairs. Report pair count |
| Translation similarity | Corpus chrF++ with word order 2 and BLEU using SacreBLEU. Record metric signatures, reference count and tokenization. TER is optional. Compare within language and split |
| Human quality | Show distributions for adequacy, fluency and register. Record disagreement, median editing minutes per story, and share requiring a rewrite |
| Speed and reliability | Cold start, warm p50 and p95 wall time, queue wait, per-leg runtime, throughput, peak memory, completion and failure counts. Report hardware, script lengths, batch size and cache state. Separate review wait |
| Later audio | WER = (substitutions + deletions + insertions) / reference words. CER uses characters. Also score pronunciation, naturalness 1–5, missed facts and correct answers / questions |

Report a row per language, route, model revision, split and domain. Include requested, completed, missing and scored items. Do not hide failures by scoring only successful outputs. Show paired story differences and where feasible confidence intervals resampling stories, not sentences. Small pilot results are descriptive. A single wrong story out of 20 is already 5%.

**Decision rule.** Prioritize fewer critical errors, then fact preservation, then editing effort and latency. Agree thresholds with reviewers before opening the test set. Earlier suggested aspirations of 99% numerical accuracy, 98% entity accuracy, 95% minimal-pair accuracy and 4.5/5 adequacy are provisional. Always show denominators. Require zero unresolved critical errors and human sign-off for each released story. Neither a high average nor a successful back-translation authorizes publication.

### M6 training plan

Audit the training split of each permitted source for aligned IDs, duplicates, domain, spelling, permissions and contamination. Keep authentic human pairs separate from synthetic data. Never rewrite an English sentence while retaining its old translation or recording. Build new aligned news pairs in the exact direction being trained. For Kamba via Swahili, English–Kamba alone does not supply Swahili–Kamba pairs.

Start with glossary and segmentation fixes. If errors persist, compare the unchanged baseline with a small LoRA adapter per supported direction using PEFT. Try an initial 500 verified pairs if available and expand toward 2,000–5,000 only if learning curves justify it. These are experiments, not minimums. Log data version, seed, optimizer, learning rate, adapter targets, rank, epochs, device and checkpoint. Keep a rollback model. Try reviewed back-translation only after a credible reverse baseline. NLLB has no native Duruma token. A standard adapter alone does not establish a new target language.

## 7. Research register and resources

- [NLLB-200 distilled 600M](https://huggingface.co/facebook/nllb-200-distilled-600M) and [language tokens](https://huggingface.co/facebook/nllb-200-distilled-600M/blob/main/special_tokens_map.json) provide a research baseline. The card specifies CC BY-NC 4.0, sentence-level use and training inputs up to 512 tokens. Confirm suitability before public deployment. Use direct model loading and record the Transformers version.
- [Thiomi paper, table 8](https://arxiv.org/html/2603.29244v2) reports fine-tuned English-source BLEU of 53.2 Somali, 48.3 Swahili, 34.95 Luo and 28.9 Kamba. These are in-domain research scores, not Kenyan news performance. [Thiomi 5K](https://huggingface.co/datasets/thiomi/thiomi-5k) lists 5,453 training and 1,365 test rows per available language, including English, Somali, Kamba and Luo. It excludes Swahili and Duruma. English audio is synthetic. Verify sentenceId alignment and original subset terms before reuse. The [derived text dataset](https://huggingface.co/datasets/NjeriKahoro/thiomi-multilingual-text) has its own declared terms.
- [AfriMMT-EA, results on PDF page 26](https://aclanthology.org/2026.findings-eacl.179.pdf#page=26) reports Safari-1B Swahili-source chrF++ of 42.04 Luo, 41.20 Duruma, 39.79 Kamba and 38.21 Somali. The Duruma and Somali rows in the corpus inventory include Bible material. These results cannot establish superiority of an English → machine Swahili → target route. [Authors' repository](https://github.com/NEtori21/Multilingual-Machine-Translation-for-East-Africa) is a lead. Exact downloadable weights, data and terms remain unconfirmed.
- [MAFAND-MT repository](https://github.com/masakhane-io/lafand-mt) provides a Swahili news comparison. Its README flags Luo as unavailable for copyright reasons. Keep benchmark dev/test partitions separate from training. The [dataset card](https://huggingface.co/datasets/masakhane/mafand) lists CC BY-NC 4.0. [Kencorpus](https://arxiv.org/abs/2208.12081) is a Swahili and Dholuo resource to investigate. [FLORES/NLLB](https://arxiv.org/abs/2207.04672) can provide general-domain comparison.
- News discovery and factual checks include [Kenya News Agency](https://www.kenyanews.go.ke/category/county/kwale/), [county forecasts](https://meteo.go.ke/our-products/county-forecasts/), [KNBS](https://www.knbs.or.ke/), [CBK](https://centralbank.go.ke/statistics/inflation-rates/) and [Parliament Hansard](https://hansardna.parliament.go.ke/). Check rights separately for training, evaluation and redistribution.
- Tools include [SacreBLEU](https://github.com/mjpost/sacrebleu), [PEFT](https://huggingface.co/docs/peft/), [Label Studio](https://github.com/HumanSignal/label-studio), [JiWER](https://github.com/jitsi/jiwer) and [FastAPI](https://fastapi.tiangolo.com/). A spreadsheet is sufficient for pilot review.
- Keep a register of asset ID, revision, link, permitted use, licence, attribution, access status and date checked. Obtain separate permission for recording, publication, training and voice replication. Volunteer participation alone does not imply all four.

## 8. Voice generation and evaluation

For broadcast input compare [Groq Whisper](https://console.groq.com/docs/speech-to-text) large-v3, English and temperature 0, against [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) on 50–100 real 15–30 second clips across politics, business, weather and county news. Use two-pass human transcripts. Track names, counties, ministries, acronyms, shillings, dates and percentages. Scripts bypass ASR entirely.

Create a separate approved spoken version of each text. Expand currencies, dates and acronyms with local reviewers. Preserve meaningful characters and agree on spelling and pronunciation. Compare native narration with [Azure](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=text-to-speech) for Swahili and Somali, [Gemini TTS](https://cloud.google.com/text-to-speech/docs/gemini-tts) for Kenyan Swahili, MMS for [Swahili](https://huggingface.co/facebook/mms-tts-swh), [Somali](https://huggingface.co/facebook/mms-tts-som) and [Chiduruma](https://huggingface.co/facebook/mms-tts-dug), and [CLEAR Global](https://huggingface.co/collections/CLEAR-Global/luo-dholuo-tts-models) or [OpenBibleTTS](https://arxiv.org/abs/2606.09553) for Dholuo. No confirmed Meta Kamba or Luo TTS checkpoint in this review. Keep human narration available for all languages.

[Google WAXAL](https://huggingface.co/datasets/google/WaxalNLP) includes single-speaker Luo and Swahili TTS data. Check subset terms. Thiomi speech needs speaker and quality audits. Try 2–5 hours of consistent consented speech only as an adaptation experiment. Calibrate [Omnilingual language IDs](https://github.com/facebookresearch/omnilingual-asr/blob/main/src/omnilingual_asr/models/wav2vec2_llama/lang_ids.py) and recognition accuracy on native recordings before interpreting synthetic audio errors.

Randomize audio without revealing providers. Compare human translation with human voice, approved translation with synthetic voice, and machine translation with the same synthetic voice. Ask factual questions before showing the text. Track listener variety, names, amounts, omissions and comprehension. Native listeners approve each final recording. A change to a script invalidates its old audio.
