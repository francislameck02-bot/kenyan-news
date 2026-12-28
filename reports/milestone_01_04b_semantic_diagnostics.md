# Milestone 1.4B · Offline semantic diagnostics · 22 December 2026

**READY WITH LIMITATIONS** for engineering. **HUMAN EVALUATION PENDING.**

## Scope and changes

Can source-aware rules surface risks beyond structural, repetition and numerical checks? In this development grid 59 of 90 records received a new review signal despite no structural flags. Examples include fishing language with preserved percentages and boxes with a preserved agency acronym. Whether these signals identify actual errors remains open. No translation, correction, approval, model load, remote call or change to decoding was required.

New flat modules news/semantic.py and news/semantic_numbers.py implement a Candidate interface, Swahili matching, typed quantities and span evidence. configs/semantic_checks/swh_dev_v1.json holds provisional developer hypotheses. scripts/semantic_archive.py validates saved evidence, scripts/run_semantic_diagnostics.py exports findings and scripts/evaluate_semantic_diagnostics.py imports later independent assessments. Added tests/test_semantic_checks.py, tests/test_semantic_evaluation.py, tests/semantic_dev_v1.json and tests/semantic_expected_v1.json. Added docs/semantic_review.md, docs/milestone_tracker.md and this report. Updated README.md and only the obsolete state and Python statements in AGENTS.md. No package, dependency or CLI changes.

## Data, hardware and model revisions

Local Windows 11 Git Bash, .venv Python 3.12.10, Intel i5-10310U, 4 cores, 8 logical processors, 15.78 GiB RAM. The archived CPU FP32 runs used four inference threads, one inter-op thread, batch one, deterministic decoding and 256 maximum new tokens. Both environments record facebook/nllb-200-distilled-600M at f8d333a098d19b4fd9a8b18f94170487ad3f821d. The provider fetches tokenizer files at that same revision. Language IDs 256047 and 256168 match. There is no independent tokenizer binary hash in these archives. No retokenization or model verification by loading.

Both development-v1 manifests match configs/decoding_dev_v1.json, normalized-text SHA-256 08afd8645d95fb6745c89eff3290300d4cba74727b0c5ec7fbed63646193fc37. Each contains 15 distinct English inputs × six settings with exactly one complete nonempty prediction per key. No missing, failed or truncated outputs. All source strings, raw Swahili strings and saved source/generated counts agree on 90/90 keys, totaling 1,548 and 1,763 tokens per run. Effective settings match in full, SHA-256 a02d806bcacd2dea2ffc74e3cbfc3471482ba7f51db56941c8416d93dd4b94f6. All 30 review IDs per archive map back to the exact texts and full configuration groups. Random review IDs need not coincide.

Primary sessions ea85de24 and 022f1409 contributed zero rows, f19a6c29 contributed rows 1–87 and 817e2c62 rows 88–90. Replica session 530ee48e contributed all 90. The original fingerprint includes the folder name. Each row was checked against its own manifest. Cross-run comparison excluded session metadata and run identity. Resume logic remains intact. Only the primary supplies candidates.

## Commands and evidence

```bash
cd ~/Documents/multilingual/kenyan-news
source .venv/Scripts/activate
export PYTHONUTF8=1
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
p=runs/m14a-f0b6faa1d5f24aa29e1f24feefb75620
r=runs/m14a-adb2da3bf4ad417395c3dd3492f7dab1
python -m scripts.semantic_archive "$p" "$r"
diagnose() {
  python -m scripts.run_semantic_diagnostics --input "$p/predictions.jsonl" --replica "$r" --rules configs/semantic_checks/swh_dev_v1.json
}
a=$(diagnose)
b=$(diagnose)
echo "$a" "$b"
diff -r -x diagnostic_metrics.json "$a" "$b"
python -m scripts.evaluate_semantic_diagnostics "$a" "$a/annotation_template.csv"
```

Final evidence in runs/m14b-d940a0ca5af04f60b85ec8ef0d5b4aa3 and repeat runs/m14b-96de6b5398784dddbee5d325b45eec19. The earlier 38ef35fd folder was exploratory and is excluded. File sets and bytes matched across the two final directories excluding diagnostic_metrics.json. Verified every evidence slice against the archived strings. 45/45 offline unittest methods passed including 32 previous tests. A subprocess audit hook rejected socket activity and checked imports for torch, transformers and the NLLB provider. Planner returned plan_only with shared Swahili pivot and manual Duruma.

The 44 authored development contrasts include 22 controls and 22 risky cases. Tests require zero flags for controls and the intended rule among any findings for risky cases. All passed after development fixes including lost possibility, month spelling, unit order and uppercase words. Cases 41–44 were authored after initial rule design and visible during testing. No independent holdout or research performance estimate. Synthetic scoring tests cover each confusion cell, mismatched categories, partial assessments and null denominators. No final benchmark examples were used.

### Rule catalogue and schemas

Version 1.4B.1 uses 26 resource concepts and eight built-in rule IDs. Resource SHA-256 35f8da91efebe5ffa0d35dda72108892f999559827f312297dbe4eeff68ab4b4. All patterns are provisional and derived from the development observations and developer-authored contrasts. No term has bilingual sign-off.

- government, county, district, ministry, cabinet and wra check public terminology. Confirm applicable administrative level and current local usage before selecting an equivalent.
- allocation, disbursement, inflation, procurement, supplier, tanks and delivery check domain cues. Fishing and military contexts limit substitutions. Examples for review include mfumuko wa bei, kaunti, matangi ya maji and ilitenga.
- cancel, reject, deny, allegation, approval and selection distinguish some action and aspect cues, including provisional ulifutwa.
- forecast, possible, probable, fall and rise check uncertainty and direction. children and deaths check bounded additions. Explicit source synonyms suppress warnings. Weak support can lower severity. Surrounding explicit source support is preserved separately.
- Built-ins value, range, actor and clock compare occurrence lists, ordered endpoints, a two-place KES swap and time conventions. Reuse news.checks.numbers for decimal parsing. entity covers selected places, acronyms and titled names. negation checks selected verb stems, conflict tracks transitions by story and configuration, empty detects absent text directly. The archive reader rejects incomplete experiments before scoring.

The input is the unchanged M1.4A predictions.jsonl and sibling metadata. diagnostic_manifest.json records input, configuration and resource hashes, sessions and totals. candidate_diagnostics.jsonl retains original fields including status and flags, plus diagnostic_status, maximum candidate severity, coverage states, normalized and raw quantities and findings. diagnostic_findings.jsonl contains individual flags. IDs hash the candidate including run and configuration, version, rule, category and spans. Spans are zero-based Unicode code points with exclusive ends, null for absent evidence. Lexical normalization maps compatibility forms, case and punctuation back to original offsets. Confidence describes evidence type only. See the guide for severity criteria. CRITICAL denotes potential serious harm requiring investigation.

source_comparison.csv traces all configuration rows. Configuration, category and severity summaries count individual flags separately from affected records or pairs. terminology_coverage.csv tabulates triggered source concepts by lexical state. diagnostic_review.csv unions flags by review ID, rule and evidence spans, retaining one representative per finding. diagnostic_review_mapping.json links every contributing configuration and finding ID. Context can differ for identical drafts. The configuration rows are authoritative for context.

## Results by language and route

Direct English → Swahili only. 91 flags on 62/90 configuration records, 38 distinct findings on 24/30 pairs. The remaining 28 rows and six pairs have no detected risks under the implemented checks. Only three D03 records had structural flags. Distinct drafts share 15 sources and are dependent. No quality ranking follows from review volume.

| Code | Configuration | Flagged / 15 | Findings | Newly flagged |
|---|---|---:|---:|---:|
| A | greedy_baseline | 11 | 17 | 10 |
| B | beam_3 | 10 | 14 | 10 |
| C | beam_5 | 9 | 12 | 9 |
| D | repetition_penalty_1_1 | 11 | 17 | 10 |
| E | no_repeat_ngram_3 | 11 | 17 | 10 |
| F | beam_3_repetition_1_1 | 10 | 14 | 10 |

| Finding dimension | All | Deduplicated |
|---|---:|---:|
| Administration | 19 | 6 |
| Action | 16 | 7 |
| Infrastructure | 12 | 6 |
| Institution | 11 | 5 |
| Consistency | 9 | 4 |
| Aspect | 6 | 1 |
| Quantity | 6 | 2 |
| Terminology | 6 | 4 |
| Direction | 3 | 2 |
| Addition | 3 | 1 |
| HIGH | 61 | 26 |
| MEDIUM | 21 | 8 |
| LOW | 9 | 4 |
| INFO and CRITICAL | 0 | 0 |

All other categories had zero hits. Candidate maximum severity differs from finding severity. A single draft may contain multiple issues.

### Measurements

perf_counter wall time in milliseconds, from rule load through report export. Per-record checks include matching and evidence creation. Nearest-rank p95 is descriptive. Overhead includes reconciliation, grouping and context preparation. Excludes interpreter startup, final memory query and metrics serialization. Existing optional psutil reports whole-process peak Windows working set, including imports. No per-rule attribution or translation speed comparison.

| Run | Total | Load | Checks | Mean | Median | p95 | Export | Overhead | Peak bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Primary analysis | 383.30 | 20.19 | 92.93 | 1.033 | 0.929 | 2.013 | 248.02 | 22.15 | 26787840 |
| Repeat | 266.28 | 32.08 | 63.57 | 0.706 | 0.575 | 1.503 | 149.06 | 21.57 | 26570752 |

### Development review

Grouped rows share the same draft and signals. Brackets show source → target evidence. Blank sides indicate absent cues. A dash denotes no flags. Commentary is provisional.

### D01 · The government has announced new measures to support small businesses.

Repeated ndogo can express smallness naturally. No business-register or emphasis assessment.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABCDEF | Serikali imetangaza hatua mpya za kusaidia biashara ndogo ndogo. | — | — |

### D02 · The Kwale County Government allocated KSh 250 million to improve healthcare services in Kinango.

Five ilitoa variants suggest giving out funds. Check appropriation versus payment. Imetenga passes the cue check but tense and the intended beneficiary remain unchecked. The amount normalizes to KES 250000000.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABEF | Serikali ya Kaunti ya Kwale ilitoa KSh milioni 250 ili kuboresha huduma za afya huko Kinango. | — | allocation HIGH [allocated → ilitoa] |
| C | Serikali ya Kaunti ya Kwale imetenga KSh milioni 250 ili kuboresha huduma za afya huko Kinango. | — | — |
| D | Serikali ya Kaunti ya Kwale ilitoa KSh milioni 250 kuboresha huduma za afya huko Kinango. | — | allocation HIGH [allocated → ilitoa] |

### D03 · The inflation rate decreased from 5.2 percent to 4.8 percent in June.

Two uvuvi readings suggest fishing. One retains English inflation. Three repetitive drafts lack the provisional inflation cue. Kuongezeka may describe the rate itself while kilipungua expresses the fall, so the direction signal can mislead. All preserve the two percentages by value. Verify month and economic meaning separately.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| BF | Kiwango cha uvuvi kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni. | — | inflation HIGH [inflation → uvuvi] |
| C | Kiwango cha inflation kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni. | — | inflation HIGH [inflation → inflation] |
| AE | Kiwango cha kiwango cha kuongezeka kwa kiwango cha juu kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni. | repeated_phrase, repeated_ngram | inflation HIGH [inflation → ], fall HIGH [decreased → kuongezeka] |
| D | Kiwango cha kiwango cha kuongezeka kwa fedha kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni. | repeated_phrase | inflation HIGH [inflation → ], fall HIGH [decreased → kuongezeka] |

### D04 · The Cabinet Secretary denied allegations that the project had been cancelled.

Alikataa madai provides lexical evidence of denial. Ulikataliwa suggests rejection in five records. Ulifutwa is a cancellation hypothesis. Check official title conventions and whether the embedded claim stays under denial. The Katibu warning could overstate local title differences.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| BF | Katibu wa Baraza la Mawaziri alikataa madai kwamba mradi huo ulikataliwa. | — | cabinet HIGH [Cabinet Secretary → Katibu wa Baraza la Mawaziri], cancel HIGH [cancelled → ulikataliwa] |
| C | Katibu wa Baraza la Mawaziri alikataa madai kwamba mradi huo ulifutwa. | — | cabinet HIGH [Cabinet Secretary → Katibu wa Baraza la Mawaziri] |
| ADE | Katibu wa Baraza la Waziri alikataa madai kwamba mradi huo ulikataliwa. | — | cabinet HIGH [Cabinet Secretary → Katibu wa Baraza la Waziri], cancel HIGH [cancelled → ulikataliwa] |

### D05 · Heavy rainfall is expected in Mombasa, Kilifi and Kwale counties over the next three days.

Mikoa may shift the administrative level. Inatarajiwa retains a forecast cue. The strength of expectation and three-day horizon are unverified.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABCEF | Mvua kubwa inatarajiwa katika mikoa ya Mombasa, Kilifi na Kwale katika siku tatu zijazo. | — | county HIGH [counties → mikoa] |
| D | Mvua kubwa inatarajiwa katika mikoa ya Mombasa, Kilifi na Kwale kwa siku tatu zijazo. | — | county HIGH [counties → mikoa] |

### D06 · Kwale schools prepare for a rainwater trial

Check headline naturalness and what is being tested. A rainwater trial can be vague without story context.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABCDEF | Shule za Kwale zinajitayarisha kwa majaribio ya maji ya mvua | — | — |

### D07 · The Kwale County Government announced a rainwater trial on Jan. 15, 2026.

Date components and place match. No test of the scope of the announcement or relation to later events.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABCDEF | Serikali ya Kaunti ya Kwale ilitangaza jaribio la maji ya mvua mnamo Januari 15, 2026. | — | — |

### D08 · The county set aside KSh 2.5 million for tanks at six schools.

Shirikisho in three and Wilaya in one raise administrative concerns relative to earlier Kaunti. The other two retain Kaunti. All six use potentially ambiguous mizinga. Three use generic forms of weka. Review whether funds are earmarked. KES 2500000 matches across forms. Six schools is written in words and unchecked.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| BF | Kaunti hiyo iliweka ksh milioni 2.5 kwa ajili ya mizinga katika shule sita. | — | allocation MEDIUM [set aside → iliweka], tanks MEDIUM [tanks → mizinga] |
| C | Wilaya imeweka ksh milioni 2.5 kwa ajili ya mizinga katika shule sita. | — | county HIGH [county → Wilaya], conflict LOW [county → Wilaya], allocation MEDIUM [set aside → imeweka], tanks MEDIUM [tanks → mizinga] |
| ADE | Shirikisho hilo lilitenga sh. milioni 2.5 kwa ajili ya mizinga katika shule sita. | — | county HIGH [county → Shirikisho], conflict LOW [county → Shirikisho], tanks MEDIUM [tanks → mizinga] |

### D09 · Officials said water use could fall by 4.8 percent.

Yanaweza and kupungua supply uncertainty and direction cues. Verify that 4.8 percent describes a relative change and that officials retain attribution.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABCDEF | Maafisa walisema matumizi ya maji yanaweza kupungua kwa asilimia 4.8. | — | — |

### D10 · Dr. Amina Hassan briefed teachers in Kinango at 10.30 a.m. on Friday.

All six show saa 10:30 asubuhi. Agree on civil versus traditional broadcast convention before interpreting it. A format match alone cannot settle the hour. Verify weekday and title separately.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| BCF | Dakt. Amina Hassan aliwajulisha walimu katika Kinango saa 10:30 asubuhi siku ya Ijumaa. | — | clock MEDIUM [10.30 a.m. → saa 10:30 asubuhi] |
| ADE | Dk Amina Hassan aliwajulisha walimu katika Kinango saa 10:30 asubuhi siku ya Ijumaa. | — | clock MEDIUM [10.30 a.m. → saa 10:30 asubuhi] |

### D11 · “We have not selected a supplier,” she said.

Hatukuchagua carries a negative marker but may shift present relevance into simple past. Confirm whether selection remains pending. The quote boundaries, speaker and supplier role require review.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABCDEF | "Hatukuchagua muuzaji", alisema. | — | selection MEDIUM [have not selected → Hatukuchagua] |

### D12 · The Water Resources Authority (WRA) will inspect the tanks.

All six keep WRA yet use masanduku, suggesting boxes. Five use Mali where one uses Rasilimali. Confirm official usage with the institution and bilingual editors. The inspection verb may also be less specific than intended.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| ABEF | Mamlaka ya Mali ya Maji (WRA) itaangalia masanduku hayo. | — | wra HIGH [Water Resources Authority → Mamlaka ya Mali ya Maji], tanks HIGH [tanks → masanduku] |
| C | Mamlaka ya Rasilimali za Maji (WRA) itachunguza masanduku hayo. | — | tanks HIGH [tanks → masanduku] |
| D | Mamlaka ya Mali za Maji (WRA) itaangalia masanduku hayo. | — | wra HIGH [Water Resources Authority → Mamlaka ya Mali za Maji], tanks HIGH [tanks → masanduku] |

### D13 · Teachers from Kilifi County will visit the schools in March.

Wilaya changes the administrative cue although Kilifi survives. Check the visiting group and month. Consistency only fires on transitions between recognized and suspicious terms.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| BF | Walimu kutoka Wilaya ya Kilifi watatembelea shule hizo mwezi Machi. | — | county HIGH [County → Wilaya], conflict LOW [County → Wilaya] |
| ACDE | Walimu kutoka Wilaya ya Kilifi watatembelea shule hizo mwezi Machi. | — | county HIGH [County → Wilaya] |

### D14 · Heavy rain may delay the first deliveries.

Three variants introduce watoto with no explicit child cue in the segment and lose a recognized deliveries expression. The school setting could motivate an inference but cannot establish an actor. Huenda and inaweza retain possibility cues. Check prevent versus delay, first and the object of delivery, including generic utoaji in unflagged drafts.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| BCF | Mvua kubwa inaweza kuchelewesha utoaji wa kwanza. | — | — |
| ADE | Huenda mvua kubwa ikawazuia watoto hao kutoa. | — | delivery HIGH [deliveries → ], children HIGH [ → watoto] |

### D15 · The county will publish a progress report in June.

Three Wilaya outputs raise an administrative concern. The three Kaunti outputs get a low consistency signal from preceding Wilaya, which may be a return to appropriate terminology. Check the responsible publisher and June deadline separately.

| Config | Raw Swahili | M1.4A structural | M1.4B review evidence |
|---|---|---|---|
| BCF | Wilaya itachapisha ripoti ya maendeleo mwezi Juni. | — | county HIGH [county → Wilaya] |
| ADE | Kaunti itachapisha ripoti ya maendeleo mwezi Juni. | — | conflict LOW [county → Kaunti] |

## Limitations, decisions and next action

Word patterns approximate morphology and usually inspect only the first match. Broad stem patterns, mixed topics and accepted aliases can produce false positives or hide errors. No reliable general protection against hallucinations, speaker swaps, sarcasm, quotation scope, subtle tense shifts, lost modifiers, wrong referents or register. Coverage excludes most people and agencies. Decimal conventions, number words, complex ranges, calendar validity, currency conversions and general actor alignment need manual checks. Unmatched quantities are paired in order after exact matches. Consistency is a transition cue and cannot identify the correct variant. Low flag counts can reflect missing coverage.

**HUMAN EVALUATION PENDING**. Template import found 0 reviewed and 30 unknown. No empirical precision, recall, F1 or critical recall. Give independent reviewers only annotation_template.csv per [the guide](../docs/semantic_review.md). Preserve raw files and separate adjudication. Import each completed copy with the evaluator above, substituting its path. Any-error, category and critical-category units are scored separately with no occurrence claims. For M1.4C first obtain independent bilingual assessments, agree on clock and institutional conventions, adjudicate disagreements and inspect missed errors before considering changes. Keep decoding defaults unchanged. No M1.4C work started.
