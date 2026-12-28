# M1.4C.2 · Developer-verified translation evaluation · 22 December 2026

**READY WITH LIMITATIONS.** One AI-assisted, personally verified developer assessment, with prior exposure. Segment evaluation is complete for the available evidence. Independent validation and document assessment remain pending. No publication or acceptance decision.

## Scope and changes

The study asks which raw English-to-Swahili drafts receive errors, how often local checks find the actual issue, how far drafts differ from submitted edits and how quality varies alongside archived CPU timings. It makes no decoding selection.

Extended scripts/review_scores.py with a strict segment-editorial-v1 adapter and diagnostic denominators. Existing 23-column segments and original document schemas remain supported. The 24-column segment schema adds correct_swahili_translation immediately after swahili. Keep initial proposed_correction separate. The independent scoring command redirects extended files to the developer workflow. Added news/post_edit.py, scripts/editorial_analysis.py, scripts/review_comparison.py, scripts/run_review_evaluation.py and tests/test_review_evaluation.py. Updated docs/milestone_tracker.md. No dependency, diagnostic rule, model or translation behavior changes.

## Data, hardware and model revisions

Windows Git Bash selected the project .venv, Python 3.12.10 64-bit with distinct base prefix. pip check found no broken requirements. Archived Windows 11, Core i5-10310U, four cores, eight logical processors and about 15.78 GiB RAM. facebook/nllb-200-distilled-600M at f8d333a098d19b4fd9a8b18f94170487ad3f821d. CPU FP32, four threads, one inter-op thread, batch one, no sampling and 256 new tokens maximum. No new inference.

M1.4A primary f0b6faa1 and replica adb2da3b match on 90/90 text and token-count pairs. M1.4B dc46630d and a7a93037 nonperformance digests match the M14C1-v1 package. Checked swh_dev_v1 lineage, 34 rule IDs and prior 44 fixture cases (22 clean, 22 risky). Verified both package manifests and each declared file for 68aadcb1 and 381fe92e before using only the primary IDs. Full run names, model and configuration digests and session provenance are in evaluation_manifest.json. Five smoke segments and ten segments from one shared story are correlated development inputs.

### Review provenance and validation

Authoritative data/reviews/m14c2/segment_review_completed_v1.csv matched SHA-256 593BB19B7E685436248997072F0EA55516F678265076725AA9B8B1DE63724264. No replacement or spreadsheet access. The input and private outputs fall under existing data/** and runs/** ignore rules. A verified byte copy is in inputs/. The reviewer is sw_reviewer_01, project developer, annotation v1. AI assistance and personal verification were disclosed. Prior model exposure prevents independent classification. No second rater, agreement estimate, gold reference, certification or approval.

| Check | Verified result |
|---|---|
| Header and rows | 24 exact fields, 52 records |
| Unique IDs and inputs | 30/30 IDs, 15 English sources, six settings, 90 mapped predictions |
| Text and revisions | Exact source and raw draft matches, valid source digests and settings |
| Scores | 30 complete seven-dimension ratings, consistent across repeated rows |
| Decisions | 23 yes, five no, two uncertain, 28 resolved |
| Confirmed issues | 45, no duplicate error or conflicting decision |
| Highest confirmed harm | 19 HIGH, three MEDIUM, one LOW, five clean, zero CRITICAL |
| Rewrite | Seven yes, 23 no across distinct pairs |
| Time | 0 supplied, no measured editing-time estimate |
| Corrections | 52 populated, 18 distinct exact forms, zero within-ID conflicts |
| Suggestions | 36 populated proposals differ from the verified field |

Repeated issue rows count once for candidate scoring. Distinct translations of one source remain distinct. Full rows including punctuation and quoted text are preserved in assessments/reviewed_candidates.jsonl. See input_validation.json and review_provenance.json.

### Correction dataset and unresolved decisions

corrections/development_corrections.jsonl preserves 15 source records and the exact one-to-many relationships to reviewer IDs, configuration names, raw candidates through the ID mapping, submitted forms, notes and revisions. Twelve sources have one submission form. Three have two forms each. No preferred form was explicitly designated. No majority selection. The owner-verified post-edits remain development evidence only.

- D05 differs in the forecast window with or without kipindi cha. Verify duration and idiom.
- D08 has matangi and matanki. Coordinate water-storage terminology across the story.
- D10 differs in briefing wording as well as verbal versus numeric clock representation. Clarify the civil hour before adopting a spoken version.
- D12 has one verified form across all eight rows. Spreadsheet row 53 still has the other spelling in its proposal. Its verified field agrees with the other rows for that ID and source. This explains why the supplied file supports 18 rather than the anticipated 19. No older export was substituted.

The first three are queued in corrections/editorial_variations.csv. The provisional terminology_candidates.csv groups issue and source, with exact evidence, affected candidates, configuration membership and distinct source support per issue. These are editorial hypotheses for future review.

## Results by language and route

### Segment-local diagnostic evaluation

Coverage 28/30 (93.33%). D10 remains uncertain in both forms. Local findings only, without any document-history union. Use the fixed 16-code crosswalk. Truth means at least one confirmed error for the ID or ID/code. Predictions require a local flag at the same unit. Collapse duplicates at maximum severity. No occurrence-level recall.

| Unit | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy | Miss rate | Specificity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Candidate | 21 | 0 | 2 | 5 | 100% | 91.30% | 95.45% | 92.86% | 8.70% | 100% |
| Candidate × code | 28 | 4 | 17 | 399 | 87.50% | 62.22% | 72.73% | 95.31% | 37.78% | 99.01% |

Candidate results reproduce the preliminary counts. Absent categories inflate accuracy across 448 cells. Category TP/FP/FN counts follow.

| Code | TP | FP | FN |
|---|---:|---:|---:|
| jurisdiction | 6 | 0 | 0 |
| public_body | 5 | 0 | 0 |
| equipment | 6 | 0 | 0 |
| word_choice | 4 | 0 | 12 |
| event | 5 | 2 | 0 |
| timing | 1 | 0 | 2 |
| trend | 0 | 2 | 0 |
| extra | 1 | 0 | 0 |
| missing | 0 | 0 | 1 |
| other | 0 | 0 | 2 |

Other codes have no positive cells. D03 yielded two trend warnings without a corresponding human trend label. D08 yielded two event warnings where the reviewer used other categories. Of 17 category misses, 12 concern lexical choice. D02 and D14 account for the two entirely missed drafts. See diagnostics/false_positives.csv and false_negatives.csv for the separate candidate_result and category_result fields.

All 19 HIGH-bearing drafts received some warning and at least one warning matching a serious code. 18/19 (94.74%) received a matching HIGH or CRITICAL warning. All three D08 equipment cues were MEDIUM while the reviewer called them HIGH. Two of those drafts also received a matching HIGH jurisdiction warning, leaving one below threshold. There were no critical examples. Critical recall is null under all three matching thresholds (any, HIGH or higher, CRITICAL only). On jointly positive ID/code cells urgency and harm matched in 22/28 (78.57%), with three HIGH/MEDIUM and three MEDIUM/HIGH mismatches. These labels serve different purposes. The rules were developed with exposure to these examples.

### Configuration scorecards

A greedy_baseline, B beam_3, C beam_5, D repetition_penalty_1_1, E no_repeat_ngram_3, F beam_3_repetition_1_1. Each has 15 requested, available and scored, 14 resolved. The first table includes D10 in linguistic ratings. Both tables restrict error and rewrite counts to resolved cases. Means and medians (parentheses) are descriptive. Free means freedom from unsupported additions. Higher is better. Issues counts individual annotations.

| Code | Adeq | Flu | Term | Fact | Reg | Comp | Free | Errors | HIGH | Issues | Rewrite |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 3.47 (3) | 4.27 (5) | 3.27 (3) | 3.27 (3) | 3.67 (4) | 4.60 (5) | 4.73 (5) | 9 | 8 | 18 | 4 |
| B | 3.53 (3) | 4.60 (5) | 3.27 (3) | 3.27 (3) | 3.93 (4) | 4.87 (5) | 5.00 (5) | 10 | 8 | 17 | 1 |
| C | 3.80 (4) | 4.47 (5) | 3.60 (3) | 3.67 (3) | 3.93 (4) | 4.93 (5) | 5.00 (5) | 10 | 6 | 17 | 1 |
| D | 3.47 (3) | 4.20 (4) | 3.27 (3) | 3.27 (3) | 3.67 (4) | 4.60 (5) | 4.73 (5) | 9 | 8 | 19 | 4 |
| E | 3.47 (3) | 4.27 (5) | 3.27 (3) | 3.27 (3) | 3.67 (4) | 4.60 (5) | 4.73 (5) | 9 | 8 | 18 | 4 |
| F | 3.53 (3) | 4.60 (5) | 3.27 (3) | 3.27 (3) | 3.93 (4) | 4.87 (5) | 5.00 (5) | 10 | 8 | 17 | 1 |

Ordinal frequencies for ratings 1 through 5 in order, all 15 per configuration.

| Code | Adeq | Flu | Term | Fact | Reg | Comp | Free |
|---|---|---|---|---|---|---|---|
| A | 1·3·4·2·5 | 0·1·2·4·8 | 3·2·3·2·5 | 1·4·5·0·5 | 1·1·4·5·4 | 1·0·1·0·13 | 1·0·0·0·14 |
| B | 0·3·5·3·4 | 0·0·0·6·9 | 2·2·5·2·4 | 1·3·6·1·4 | 0·0·4·8·3 | 0·0·1·0·14 | 0·0·0·0·15 |
| C | 0·1·5·5·4 | 0·0·1·6·8 | 1·1·6·2·5 | 0·1·7·3·4 | 0·1·2·9·3 | 0·0·0·1·14 | 0·0·0·0·15 |
| D | 1·3·4·2·5 | 0·1·2·5·7 | 3·2·3·2·5 | 1·4·5·0·5 | 1·1·4·5·4 | 1·0·1·0·13 | 1·0·0·0·14 |
| E | 1·3·4·2·5 | 0·1·2·4·8 | 3·2·3·2·5 | 1·4·5·0·5 | 1·1·4·5·4 | 1·0·1·0·13 | 1·0·0·0·14 |
| F | 0·3·5·3·4 | 0·0·0·6·9 | 2·2·5·2·4 | 1·3·6·1·4 | 0·0·4·8·3 | 0·0·1·0·14 | 0·0·0·0·15 |

Matched 14-source scorecard excluding D10 across every setting.

| Code | Adeq | Flu | Term | Fact | Reg | Comp | Free | Errors | HIGH | Issues | Rewrite |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 3.43 (3.0) | 4.29 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 3.71 (4.0) | 4.57 (5.0) | 4.71 (5.0) | 9 | 8 | 18 | 4 |
| B | 3.50 (3.0) | 4.64 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 4.00 (4.0) | 4.86 (5.0) | 5.00 (5.0) | 10 | 8 | 17 | 1 |
| C | 3.79 (4.0) | 4.50 (5.0) | 3.57 (3.0) | 3.71 (3.5) | 4.00 (4.0) | 4.93 (5.0) | 5.00 (5.0) | 10 | 6 | 17 | 1 |
| D | 3.43 (3.0) | 4.21 (4.5) | 3.21 (3.0) | 3.29 (3.0) | 3.71 (4.0) | 4.57 (5.0) | 4.71 (5.0) | 9 | 8 | 19 | 4 |
| E | 3.43 (3.0) | 4.29 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 3.71 (4.0) | 4.57 (5.0) | 4.71 (5.0) | 9 | 8 | 18 | 4 |
| F | 3.50 (3.0) | 4.64 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 4.00 (4.0) | 4.86 (5.0) | 5.00 (5.0) | 10 | 8 | 17 | 1 |

A/D/E had 9/14 drafts with errors (64.29%) and 4/14 rewrites (28.57%). B/C/F had 10/14 with errors (71.43%) and 1/14 rewrite (7.14%). No critical draft. A and E share all 15 IDs, as do B and F. B and F differ from A on six sources, C on eight and D on four. No conflicting ratings for identical pairs. Distributions, category counts and rates are in quality/.

### Paired changes from A

Each cell reports improved · equal · regressed and mean score difference. All median differences are zero. quality/severity_transitions.csv preserves row-level changes, including serious categories gained or lost and rewrite decisions, keyed to both candidate IDs.

| Code | Adeq | Flu | Term | Fact | Reg | Comp | Free |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 1·12·1 (0.07) | 3·11·0 (0.36) | 1·12·1 (0.00) | 1·11·2 (0.00) | 2·11·1 (0.29) | 1·13·0 (0.29) | 1·13·0 (0.29) |
| C | 4·9·1 (0.36) | 3·11·0 (0.21) | 5·8·1 (0.36) | 5·8·1 (0.43) | 3·10·1 (0.29) | 2·12·0 (0.36) | 1·13·0 (0.29) |
| D | 0·14·0 (0.00) | 0·13·1 (-0.07) | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) |
| E | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) | 0·14·0 (0.00) |
| F | 1·12·1 (0.07) | 3·11·0 (0.36) | 1·12·1 (0.00) | 1·11·2 (0.00) | 2·11·1 (0.29) | 1·13·0 (0.29) | 1·13·0 (0.29) |

- D02. The reviewer distinguishes earmarking from payment. C removes the HIGH action issue but retains a LOW present-perfect versus simple-past shift. This imetenga draft was unflagged. A lexical allocation cue alone cannot establish tense.
- D03. A/D/E distort the inflation concept through repetition. B/F introduce fishing vocabulary and lose one factual point while avoiding a rewrite. C retains English terminology and drops to MEDIUM. Numerical endpoints remain intact.
- D04. C restores cancellation versus rejection, yet the government title remains HIGH across all settings. Review the attribution and wording of denial separately. C removes the rewrite requirement here.
- D05. Regional versus county terminology persists across all settings. Alternative forecast phrasing is separate from the administrative error.
- D08. Equipment concerns remain HIGH throughout. B/F preserve the county cue and avoid a rewrite. C still requires rewriting. Check financial wording and use one water-storage convention after editorial resolution.
- D10. Both submitted labels are uncertain despite recorded measurement concerns. Scores and target-specific edits remain available. Spoken clock conventions require an explicit decision.
- D11. Negative polarity survives, but the reviewer notes pending selection versus a past negative and the supplier term. A timing warning misses the lexical issue.
- D12. C improves the institution wording and factual score. The box versus tank problem remains HIGH under every setting. Inspect versus look at adds a lexical concern.
- D13. The district substitution persists under all six. History-dependent consistency warnings remain excluded.
- D14. A/D/E add children, change the action and omit detail. B/C/F avoid that high-harm reading, preserving possibility, but the vague delivery noun remains a MEDIUM word-choice miss. The factual score rises by three.
- D15. B/C/F introduce a HIGH administrative regression where A/D/E were clean. That adds one erroneous draft. C reduces HIGH to lower severity on D02, D03 and D14 but gains D15, explaining six HIGH drafts despite ten drafts with some error. B/F improve D14 and regress D15, leaving eight HIGH drafts.

### Post-editing analysis

Minimum unit-cost Levenshtein operations transform each original draft into its own developer-verified correction. Unicode code points for characters. Word tokens retain Unicode word runs, numerical groups with internal decimals, grouping marks or clock colons, and standalone punctuation. Spaces affect character comparisons. Ties prefer a diagonal match or substitution, then deletion, then insertion during traceback. Raw comparisons are case sensitive. Secondary normalized comparisons apply NFC, collapse whitespace and standardize curly quotes. Folded additionally uses casefold. No amount, date, polarity, unit or entity deletion. Ratios divide by target length and may exceed one. Empty-target ratios are null. Macro averages defined segment ratios. Corpus divides summed edits by summed target lengths. Ins, Del, Sub and Kept count word operations.

All 15 candidate-specific corrections per setting, none excluded. Exact matches are 4/15 (26.67%) or 3/15 (20%). D10 is included for surface comparison only.

| Code | N | Exact | Word mean | Median | Macro % | Corpus % | Ins | Del | Sub | Kept | Char mean | Median | Macro % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 15 | 4 | 3.33 | 4 | 29.53 | 27.62 | 5 | 11 | 34 | 142 | 14.60 | 15 | 21.54 |
| B | 15 | 3 | 3.13 | 3 | 28.99 | 25.82 | 7 | 6 | 34 | 141 | 13.20 | 12 | 20.15 |
| C | 15 | 3 | 3.00 | 3 | 27.87 | 24.73 | 7 | 5 | 33 | 142 | 13.20 | 12 | 19.99 |
| D | 15 | 4 | 3.00 | 3 | 27.44 | 25.14 | 3 | 8 | 34 | 142 | 13.00 | 11 | 19.87 |
| E | 15 | 4 | 3.33 | 4 | 29.53 | 27.62 | 5 | 11 | 34 | 142 | 14.60 | 15 | 21.54 |
| F | 15 | 3 | 3.13 | 3 | 28.99 | 25.82 | 7 | 6 | 34 | 141 | 13.20 | 12 | 20.15 |

Matched resolved sources.

| Code | N | Exact | Word mean | Median | Macro % | Corpus % | Ins | Del | Sub | Kept | Char mean | Median | Macro % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 14 | 4 | 3.14 | 3.5 | 28.96 | 26.67 | 3 | 11 | 30 | 132 | 14.21 | 13.5 | 21.42 |
| B | 14 | 3 | 2.93 | 3.0 | 28.53 | 24.85 | 5 | 6 | 30 | 130 | 12.57 | 11.5 | 19.88 |
| C | 14 | 3 | 2.79 | 3.0 | 27.34 | 23.64 | 5 | 5 | 29 | 131 | 12.57 | 11.0 | 19.71 |
| D | 14 | 4 | 2.79 | 3.0 | 26.72 | 23.93 | 1 | 8 | 30 | 132 | 12.50 | 11.0 | 19.63 |
| E | 14 | 4 | 3.14 | 3.5 | 28.96 | 26.67 | 3 | 11 | 30 | 132 | 14.21 | 13.5 | 21.42 |
| F | 14 | 3 | 2.93 | 3.0 | 28.53 | 24.85 | 5 | 6 | 30 | 130 | 12.57 | 11.5 | 19.88 |

Shared-target sensitivity excludes D05, D08 and D10. No easiest-reference selection.

| Code | N | Exact | Word mean | Median | Macro % | Corpus % | Ins | Del | Sub | Kept | Char mean | Median | Macro % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 12 | 4 | 2.83 | 3.0 | 28.09 | 25.37 | 1 | 9 | 24 | 109 | 12.92 | 11.0 | 20.68 |
| B | 12 | 3 | 2.75 | 3.0 | 28.87 | 24.63 | 3 | 5 | 25 | 106 | 11.50 | 10.5 | 19.54 |
| C | 12 | 3 | 2.58 | 2.5 | 27.49 | 23.13 | 3 | 5 | 23 | 108 | 11.17 | 9.5 | 18.90 |
| D | 12 | 4 | 2.50 | 2.5 | 25.76 | 22.39 | 1 | 6 | 23 | 110 | 11.58 | 10.5 | 19.13 |
| E | 12 | 4 | 2.83 | 3.0 | 28.09 | 25.37 | 1 | 9 | 24 | 109 | 12.92 | 11.0 | 20.68 |
| F | 12 | 3 | 2.75 | 3.0 | 28.87 | 24.63 | 3 | 5 | 25 | 106 | 11.50 | 10.5 | 19.54 |

This is surface edit distance, not formal HTER, effort, semantic accuracy or elapsed time. D14's HIGH draft requires 50% word edits versus 62.5% for the MEDIUM draft. D15 changes responsibility with just 12.5% edits. D can have a lower average distance than C while requiring more full rewrites. Text distance and harm can move in opposite directions.

### Quality and resources

Per-call timing reconstructed separately for each archive, with complete totals checked against saved summaries. Seconds, nearest-rank p95, extra total seconds versus same-run greedy, total-time ratio, generated tokens, throughput, sampled peak shared-process RSS and minimum available system memory. Session counts are in performance/archived_performance.csv. The joined scorecard is performance/quality_resource_comparison.csv.

All 15 sources per row.

| Code | Run | Mean | Median | P95 | Total | Extra | Ratio | Tokens | Tok per s | RSS MiB | Free MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | primary | 4.83 | 4.77 | 6.84 | 72.43 | 0.00 | 1.00 | 295 | 4.07 | 2888.50 | 898.04 |
| A | replication | 5.97 | 5.36 | 11.31 | 89.56 | 0.00 | 1.00 | 295 | 3.29 | 2887.22 | 1019.38 |
| B | primary | 8.12 | 8.57 | 10.84 | 121.73 | 49.30 | 1.68 | 293 | 2.41 | 2921.76 | 268.30 |
| B | replication | 7.32 | 6.93 | 16.87 | 109.78 | 20.22 | 1.23 | 293 | 2.67 | 2916.68 | 921.23 |
| C | primary | 8.79 | 8.76 | 12.97 | 131.87 | 59.44 | 1.82 | 295 | 2.24 | 2958.47 | 626.83 |
| C | replication | 9.29 | 7.11 | 22.37 | 139.29 | 49.73 | 1.56 | 295 | 2.12 | 2947.97 | 834.95 |
| D | primary | 4.40 | 4.54 | 6.11 | 66.01 | -6.43 | 0.91 | 292 | 4.42 | 2933.32 | 843.51 |
| D | replication | 4.79 | 4.60 | 8.39 | 71.88 | -17.67 | 0.80 | 292 | 4.06 | 2915.85 | 803.31 |
| E | primary | 4.61 | 4.74 | 6.51 | 69.15 | -3.28 | 0.95 | 295 | 4.27 | 2914.77 | 818.86 |
| E | replication | 5.38 | 4.59 | 17.38 | 80.74 | -8.82 | 0.90 | 295 | 3.65 | 2914.06 | 682.83 |
| F | primary | 7.77 | 8.18 | 9.73 | 116.52 | 44.09 | 1.61 | 293 | 2.51 | 2920.54 | 782.82 |
| F | replication | 7.42 | 6.93 | 15.04 | 111.30 | 21.74 | 1.24 | 293 | 2.63 | 2920.18 | 780.68 |

Matched 14 sources per row, recomputed after excluding D10.

| Code | Run | Mean | Median | P95 | Total | Extra | Ratio | Tokens | Tok per s | RSS MiB | Free MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | primary | 4.74 | 4.70 | 6.84 | 66.35 | 0.00 | 1.00 | 271 | 4.08 | 2888.50 | 898.04 |
| A | replication | 5.59 | 5.21 | 10.94 | 78.25 | 0.00 | 1.00 | 271 | 3.46 | 2887.22 | 1019.38 |
| B | primary | 8.08 | 8.57 | 10.84 | 113.16 | 46.81 | 1.71 | 268 | 2.37 | 2921.76 | 268.30 |
| B | replication | 7.34 | 6.38 | 16.87 | 102.73 | 24.48 | 1.31 | 268 | 2.61 | 2916.68 | 921.23 |
| C | primary | 8.78 | 8.42 | 12.97 | 122.92 | 56.57 | 1.85 | 270 | 2.20 | 2958.47 | 626.83 |
| C | replication | 9.44 | 8.03 | 22.37 | 132.23 | 53.98 | 1.69 | 270 | 2.04 | 2947.97 | 834.95 |
| D | primary | 4.36 | 4.37 | 6.11 | 61.07 | -5.28 | 0.92 | 268 | 4.39 | 2933.32 | 843.51 |
| D | replication | 4.82 | 4.62 | 8.39 | 67.49 | -10.76 | 0.86 | 268 | 3.97 | 2915.85 | 803.31 |
| E | primary | 4.59 | 4.59 | 6.51 | 64.32 | -2.04 | 0.97 | 271 | 4.21 | 2914.77 | 818.86 |
| E | replication | 5.46 | 4.64 | 17.38 | 76.39 | -1.86 | 0.98 | 271 | 3.55 | 2914.06 | 682.83 |
| F | primary | 7.70 | 8.02 | 9.73 | 107.77 | 41.41 | 1.62 | 268 | 2.49 | 2920.54 | 782.82 |
| F | replication | 7.36 | 6.39 | 15.04 | 103.06 | 24.81 | 1.32 | 268 | 2.60 | 2920.18 | 780.68 |

On matched inputs C adds 56.57 s primary and 53.98 s replication compared with A. It has two fewer HIGH drafts and three fewer rewrites. B and C have equal rewrite counts. D is faster in both runs than A with the same rewrite count. Even identical outputs A/E and B/F have different measured costs. C's net five adequacy points include three from D14, two from D03 and a loss of two on D15. B's one-point net gain combines D14 and D15. No general speed-to-editing relationship follows.

Greedy ran first. Primary sessions contributed 0, 0, 87 and 3 predictions, replica 90 in one session. Memory conditions and generated lengths varied. Frequency, thermal state and background load were not controlled. RSS cannot isolate configuration memory. With 14 or 15 observations p95 is the maximum. No causal, monetary, significance or winner claim.

## Commands and evidence

```bash
cd ~/Documents/multilingual/kenyan-news
source .venv/Scripts/activate
export PYTHONUTF8=1
pwd
git status --short
which python
python --version
python -m pip check
sha256sum data/reviews/m14c2/segment_review_completed_v1.csv
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
a=$(python -m scripts.run_review_evaluation)
b=$(python -m scripts.run_review_evaluation)
echo "$a" "$b"
diff -r -x evaluation_manifest.json "$a" "$b"
python - "$a" "$b" <<'PY'
import json, sys
from pathlib import Path
def canonical(folder):
    data = json.loads((Path(folder)/'evaluation_manifest.json').read_text(encoding='utf8'))
    assert data.pop('run_id') == Path(folder).name
    return data
assert canonical(sys.argv[1]) == canonical(sys.argv[2])
PY
```

Primary runs/m14c2-ed2675f7dff5426b92f2a3f2b1a4fdc0. Repeat runs/m14c2-2588fe9055264cb0a4aeaf56d4ff63a7. All 28 payloads matched by SHA-256 and manifests matched after removing run_id. Independently joined 90 raw rows to 30 pairs and recalculated both sets of means, error and HIGH counts. Earlier exploratory fb6b07c9 excluded. Baseline 58/58, final 69/69 including 11 new tests. The integration test guards against sockets and heavyweight model imports. Planner preserved all five routes including manual Duruma.

## Limitations, decisions and next action

**DOCUMENT-LEVEL HUMAN EVALUATION PENDING.** Verified the primary 24-column document template, four blank variants of one complete story, unchanged IDs and sentence order. No completed document assessment found in the project. Use a copy of [document_review.csv](../runs/m14c2-ed2675f7dff5426b92f2a3f2b1a4fdc0/reviewer/document_review.csv) with its instructions and rubric. Do not infer document consistency from segments. Document-only error rows should concern issues requiring wider context.

M1.4C.2 is ready with limitations for development discussion. Before M1.4C.3, collect document evidence, resolve the clock and terminology choices and seek a separate unexposed bilingual assessment. No composite, independent reference score or baseline selection. M1.4C.3 and M2 have not started.
