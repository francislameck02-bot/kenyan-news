# M1.4C.3 · English to Swahili baseline selection · 22 December 2026

**READY WITH LIMITATIONS.** Keep greedy as historical control, application default and constrained CPU option. Use beam 5 as the **provisional quality research candidate** when extra latency and mandatory human review are acceptable. Document assessment, independent validation, owner approval for any default change and production acceptance remain pending.

## Scope and changes

The question is whether improved fact preservation and fewer serious errors and rewrites justify the extra CPU cost. Priorities in descending order are critical harm, factual preservation and serious harm, adequacy and completeness, rewriting, natural language and register, then latency and memory. No composite index or automatic selection. This is an analyst decision on pinned segment evidence. Reruns with new document evidence require separately reassessing the decision.

Added news/baseline_selection.py, news/decoding_profiles.py, configs/decoding_profiles.json, scripts/baseline_evidence.py, scripts/run_baseline_selection.py, scripts/compare_regressions.py and tests/test_baseline_selection.py. Updated news/cli.py and news/translate.py for optional profile selection and traceability. Documentation includes the [M1 summary](milestone_01_translation_baseline_summary.md), [register](../docs/swahili_editorial_decisions.md), [decision](../docs/baseline_decision.md), [audit](../docs/m1_acceptance.csv), [M2 preparation](../docs/m2_readiness.md), README and tracker.

## Data, hardware and model revisions

Verified Git Bash at C:/Users/edna.maina/Documents/multilingual/kenyan-news with isolated .venv Python 3.12.10 64-bit. pip check clean. Archived Windows 11, Intel Core i5-10310U, 4 physical and 8 logical cores, approximately 15.78 GiB RAM. CPU FP32, four inference threads, one inter-op thread, batch one, one instance, deterministic generation, 256 new tokens. facebook/nllb-200-distilled-600M at f8d333a098d19b4fd9a8b18f94170487ad3f821d. English eng_Latn 256047 to swh_Latn 256168. No new model execution.

Verified both M1.4A archives and all 90/90 text and token-count matches. Rechecked M1.4B diagnostic hashes and both M14C1-v1 package mappings. User A m14c2-11793b5549654853830dc7eac0a4bbbd is the sole assessment source. User B 7de3df06 and documented ed2675f7 agreed across all 28 payloads and canonical manifests. Repeated runs contribute no additional quality samples. Full IDs, settings and revisions are in selection_manifest.json.

The segment file SHA-256 remains 593BB19B7E685436248997072F0EA55516F678265076725AA9B8B1DE63724264. One project developer, sw_reviewer_01 v1, used AI assistance and personally verified the assessments after exposure to outputs. No independent gold, agreement, publication or acceptance claim.

Reconciled 52 rows, 30 distinct scored pairs from 15 sources and six configurations, 45 confirmed annotations, 23 erroneous, five clean and two uncertain pairs. Of 28 resolved pairs, 19 contain HIGH errors and none contain CRITICAL errors. Seven rewrite labels and no measured durations. Thirty pairs are dependent observations. Five smoke examples are separate from the ten segments of one story.

Segment-local diagnostics reproduce TP/FP/FN/TN 21/0/2/5, precision 100%, recall 91.30%, F1 95.45% and accuracy 92.86%. At ID × category level the counts are 28/4/17/399, precision 87.50%, recall 62.22% and F1 72.73%. Word choice accounts for 12/17 misses and has 25% recall. Relevant HIGH-or-higher coverage is 18/19 serious drafts. Critical recall is undefined. No warning count is a quality objective.

### Document review and terminology

**DOCUMENT-LEVEL HUMAN EVALUATION PENDING.** No completed document assessment was found. Created data/reviews/m14c2/document_review_completed_v1.csv exclusively from user A's template. Its initial SHA-256 is A68590856D530A0AAA21663098FAD396397815724393EE07730726E2BCA5A374. No reviewer identity, assistance or independence was inferred. All eight dimensions are null for 0/4 reviewed variants of one story. Each configuration maps to one variant. Headline, paragraph order, revisions, texts, IDs and warning evidence were validated.

A/E and D each have warnings on D08 and D15. B/F share a D13 warning. C has one on D08. Six warnings across four variants correspond to nine configuration occurrences. D13 has identical text in all six. Only B/F follow an earlier recognized county cue with a district cue. The other histories already used suspicious administrative terms. D15 can warn on returning to appropriate county wording. These are transitions, not confirmed mistakes. Contextual confusion cells remain unavailable. When completed, score the entire document separately from additional context-only errors. Record any isolated ambiguities resolved by context in reviewer comments. Never import those comments as new segment labels.

The private correction register preserves 18 verified formulations. D05 forecast window wording, D08 matangi versus matanki and D10 civil versus spoken time remain open. D12 has matanki in all eight verified fields, including row 53 where the separate proposal differs. Keep English 10.30 a.m., canonical civil 10:30 and proposed spoken saa nne na nusu asubuhi distinct. Neither D10 assessment was adjudicated. The versioned editorial register offers hypotheses only.

## Results by language and route

A greedy, B beam 3, C beam 5, D repetition penalty 1.1, E no-repeat trigram, F beam 3 with repetition penalty 1.1. A/E and B/F each match on all 15 translations and complete document text. Retain E and F for reproduction. B remains a fluency comparator, D a resource investigation. Recheck equivalence on new sources.

### Linguistic and serious-error evidence

Means with medians in parentheses. Reg denotes news register, Comp completeness and Free freedom from unsupported additions. The first table uses all 15 scored sources for linguistic dimensions. Error and rewrite columns in both tables use 14 resolved sources. D10 is excluded symmetrically from those counts. No CRITICAL draft in any setting.

| Code | Adeq | Flu | Term | Fact | Reg | Comp | Free | Errors | HIGH | Issues | Rewrite |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 3.47 (3) | 4.27 (5) | 3.27 (3) | 3.27 (3) | 3.67 (4) | 4.60 (5) | 4.73 (5) | 9 | 8 | 18 | 4 |
| B | 3.53 (3) | 4.60 (5) | 3.27 (3) | 3.27 (3) | 3.93 (4) | 4.87 (5) | 5.00 (5) | 10 | 8 | 17 | 1 |
| C | 3.80 (4) | 4.47 (5) | 3.60 (3) | 3.67 (3) | 3.93 (4) | 4.93 (5) | 5.00 (5) | 10 | 6 | 17 | 1 |
| D | 3.47 (3) | 4.20 (4) | 3.27 (3) | 3.27 (3) | 3.67 (4) | 4.60 (5) | 4.73 (5) | 9 | 8 | 19 | 4 |
| E | 3.47 (3) | 4.27 (5) | 3.27 (3) | 3.27 (3) | 3.67 (4) | 4.60 (5) | 4.73 (5) | 9 | 8 | 18 | 4 |
| F | 3.53 (3) | 4.60 (5) | 3.27 (3) | 3.27 (3) | 3.93 (4) | 4.87 (5) | 5.00 (5) | 10 | 8 | 17 | 1 |

Matched 14, the primary decision sample.

| Code | Adeq | Flu | Term | Fact | Reg | Comp | Free | Errors | HIGH | Issues | Rewrite |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 3.43 (3.0) | 4.29 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 3.71 (4.0) | 4.57 (5.0) | 4.71 (5.0) | 9 | 8 | 18 | 4 |
| B | 3.50 (3.0) | 4.64 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 4.00 (4.0) | 4.86 (5.0) | 5.00 (5.0) | 10 | 8 | 17 | 1 |
| C | 3.79 (4.0) | 4.50 (5.0) | 3.57 (3.0) | 3.71 (3.5) | 4.00 (4.0) | 4.93 (5.0) | 5.00 (5.0) | 10 | 6 | 17 | 1 |
| D | 3.43 (3.0) | 4.21 (4.5) | 3.21 (3.0) | 3.29 (3.0) | 3.71 (4.0) | 4.57 (5.0) | 4.71 (5.0) | 9 | 8 | 19 | 4 |
| E | 3.43 (3.0) | 4.29 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 3.71 (4.0) | 4.57 (5.0) | 4.71 (5.0) | 9 | 8 | 18 | 4 |
| F | 3.50 (3.0) | 4.64 (5.0) | 3.21 (3.0) | 3.29 (3.0) | 4.00 (4.0) | 4.86 (5.0) | 5.00 (5.0) | 10 | 8 | 17 | 1 |

For the 12 shared targets, A/D/E have adequacy 3.58, factual 3.42, six HIGH and three rewrites. B/F have 3.67, 3.42, six and one. C has 4.00, 3.92, four and zero. D05, D08 and D10 are absent here. This is a different source mix. The complete three-scope by two-run scorecard contains medians, lengths, edits and document links. Never sum its repeated ratings.

### Severity and influence

C versus A on D02 moves HIGH to LOW for allocation with a residual tense shift. D03 moves HIGH to MEDIUM with a remaining English economic term. D04 retains a HIGH title problem while cancellation improves. D12 also stays HIGH despite better institutional wording because equipment remains wrong. D14 moves HIGH to MEDIUM with a remaining delivery wording concern. D15 changes from clean to HIGH by substituting district for county. B and F introduce that same D15 regression. An additional district issue persists on D13. D05 regional terminology, D08 physical equipment and D11 supplier aspect warrant review. B/F still have the D03 fishing reading. The transition tables preserve changed categories even when maximum severity stays constant.

On C, three formerly HIGH drafts improve below HIGH, offset by D15. Three rewrites disappear on D03, D04 and D14. D08 still requires rewriting. B/F avoid rewriting D03, D08 and D14, yet retain eight HIGH drafts. Fluency is strongest on B/F, while C leads observed factual accuracy, adequacy, completeness and terminology. B/C/F tie on register and freedom from additions. Without independent language review these patterns cannot establish the most natural broadcast style.

Paired C minus A differences. HIGH and rewrite columns are percentage point changes. All exclusions are exploratory.

| Sample | N | Factual | Adequacy | HIGH pp | Rewrite pp |
|---|---:|---:|---:|---:|---:|
| Matched | 14 | +0.429 | +0.357 | −14.29 | −21.43 |
| Without D03 | 13 | +0.308 | +0.231 | −7.69 | −15.38 |
| Without D14 | 13 | +0.231 | +0.154 | −7.69 | −15.38 |
| Without D03 and D14 | 12 | +0.083 | 0 | 0 | −8.33 |
| Without D15 | 13 | +0.615 | +0.538 | −23.08 | −23.08 |
| Without all three | 11 | +0.273 | +0.182 | −9.09 | −9.09 |
| Smoke examples | 5 | +0.800 | +0.800 | −40.00 | −40.00 |
| Resolved story segments | 9 | +0.222 | +0.111 | 0 | −11.11 |
| Shared targets | 12 | +0.500 | +0.417 | −16.67 | −25.00 |

Including D10's valid scores gives +0.400 factual and +0.333 adequacy. Leaving out each resolved source in turn produces these 14 paired results.

| C minus A | Minimum | Median | Maximum | Positive / tied / negative | Greatest influence |
|---|---:|---:|---:|---|---|
| Factual | +0.231 | +0.462 | +0.615 | 14 / 0 / 0 | D14 |
| Adequacy | +0.154 | +0.385 | +0.538 | 14 / 0 / 0 | D14 |
| HIGH rate pp | −23.08 | −15.38 | −7.69 | 0 / 0 / 14 | D15 |
| Rewrite rate pp | −23.08 | −23.08 | −15.38 | 0 / 0 / 14 | D03, D04, D14 |
| Word ratio pp | −2.70 | −1.74 | +0.31 | 1 / 0 / 13 | D03 |

The core segment comparison survives any single deletion. D03 and D14 jointly account for five of six net factual rating points. Their joint omission eliminates the adequacy and HIGH advantages. The story-only subset shows no net HIGH advantage. These correlated deletions are influence checks only.

### Surface editing

Matched raw distances. Word operation columns count insertions, deletions, substitutions and unchanged tokens.

| Code | N | Exact | Word mean | Median | Macro % | Corpus % | Ins | Del | Sub | Kept | Char mean | Median | Macro % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 14 | 4 | 3.14 | 3.5 | 28.96 | 26.67 | 3 | 11 | 30 | 132 | 14.21 | 13.5 | 21.42 |
| B | 14 | 3 | 2.93 | 3.0 | 28.53 | 24.85 | 5 | 6 | 30 | 130 | 12.57 | 11.5 | 19.88 |
| C | 14 | 3 | 2.79 | 3.0 | 27.34 | 23.64 | 5 | 5 | 29 | 131 | 12.57 | 11.0 | 19.71 |
| D | 14 | 4 | 2.79 | 3.0 | 26.72 | 23.93 | 1 | 8 | 30 | 132 | 12.50 | 11.0 | 19.63 |
| E | 14 | 4 | 3.14 | 3.5 | 28.96 | 26.67 | 3 | 11 | 30 | 132 | 14.21 | 13.5 | 21.42 |
| F | 14 | 3 | 2.93 | 3.0 | 28.53 | 24.85 | 5 | 6 | 30 | 130 | 12.57 | 11.5 | 19.88 |

The implementation retains raw, NFC/whitespace/quotation-normalized and additionally case-folded comparisons. Raw character distance uses Unicode code points. Word tokenization preserves decimal and clock groups and counts punctuation separately. Levenshtein ties prefer a diagonal step then deletion then insertion. Divide by target length with null for zero and no cap. Macro averages defined segment ratios. Corpus divides summed costs by summed target lengths. Each candidate uses its own submission. No best-reference selection or formal HTER.

D's lower macro word distance with unchanged factual ratings and rewrite counts comes from only D02, D03, D05 and D12, with changes of −6.25, −13.33, −3.47 and −8.33 percentage points on those individual drafts. D05 has alternate target wording. The clean D06 headline has 30% surface changes. D15's HIGH error needs only 12.5%. D14's less severe variant needs 62.5% versus 50% for the HIGH draft. These comparisons cannot estimate cognitive effort.

### Resources and hypothetical break-even

Matched 14-source timings in seconds. Extra is cumulative relative to A in the same archive. Nearest-rank p95 equals maximum here. Full 15-source and 12-source comparisons, minimum, maximum, session positions, percentage changes and memory extrema are in performance/timing.csv.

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

Primary sessions contain 0, 0, 87 and 3 records around memory interruptions. Replication used one session. Greedy ran first, followed by rotating alternatives. Lengths, available memory and sessions differ. Thermal state and background activity were uncontrolled. RSS is observed shared process memory. Timing order reverses for equivalent B/F drafts. Do not infer statistical speed superiority.

Break-even assumes sequential work. Divide additional total latency by 14 for per-source delay and by three avoided rewrites for the threshold per avoided rewrite.

| Setting | Extra seconds primary / repeat | Extra per source | Threshold per avoided rewrite |
|---|---|---|---|
| B | 46.81 / 24.48 | 3.34 / 1.75 | 15.60 / 8.16 |
| C | 56.57 / 53.98 | 4.04 / 3.86 | 18.86 / 17.99 |
| D | −5.28 / −10.76 | faster observed | undefined |
| E | −2.04 / −1.86 | faster observed | undefined |
| F | 41.41 / 24.81 | 2.96 / 1.77 | 13.80 / 8.27 |

D/E avoid zero rewrites. A slower option with none avoided has no rewrite-only advantage. At a hypothetical 15 seconds saved per avoided rewrite C still adds 11.57 / 8.98 seconds. At 30 seconds it would save 33.43 / 36.02 seconds. The scenario table also covers 60 and 120 seconds. No editing times were measured. Minor changes can require significant review, rewrite labels are subjective and editing could overlap inference. All drafts require human review.

### Pareto and decision

Maximize all seven quality means and minimize HIGH and rewrite rates. Zero CRITICAL counts have no discriminatory power. Add mean latency or raw macro word ratio or both as costs. Exclude incomplete objective vectors. Strict dominance requires no worse on every objective and strictly better on at least one. The exploratory timing tolerance treats differences up to 0.5 s per source as tied, with no tolerance on quality. This is an assumption only.

| Objectives | Primary | Replication | Primary with tolerance | Replication with tolerance |
|---|---|---|---|---|
| Quality | B C F | B C F | unchanged | unchanged |
| Quality + latency | C D E F | B C D E | A B C E F | A B C D E F |
| Quality + edits | B C D F | B C D F | unchanged | unchanged |
| Combined | C D E F | B C D E | all six | all six |

Membership is sensitive to uncontrolled timing, especially for identical outputs. A remains a useful control despite strict dominance by E on observed cost. D's latency and edit differences warrant testing but it retains A's serious errors, slightly lower fluency and an extra issue. Keep A on constrained hardware. C is a defensible quality experiment where serious harm and rewriting matter more than added latency. B to C reduces HIGH drafts by two with no further rewrite reduction. A default change requires stronger evidence on D15, whole-document consistency, more independent stories, actual editing effort and explicit owner review.

## Commands and evidence

Git Bash from the active repository with existing private inputs.

```bash
cd ~/Documents/multilingual/kenyan-news
source .venv/Scripts/activate
export PYTHONUTF8=1
pwd
git status --short
which python
python --version
python -m pip check
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
python -m news.cli translate --help
doc=data/reviews/m14c2/document_review_completed_v1.csv
a=$(python -m scripts.run_baseline_selection --document-reviews "$doc")
b=$(python -m scripts.run_baseline_selection --document-reviews "$doc")
echo "$a" "$b"
diff -r -x selection_manifest.json "$a" "$b"
python - "$a" "$b" <<'PY'
from pathlib import Path
from sys import argv
from scripts.baseline_evidence import canonical
x,y = [canonical(Path(p),'selection_manifest.json') for p in argv[1:]]
assert x == y
PY
python -m scripts.compare_regressions runs/m14a-adb2da3bf4ad417395c3dd3492f7dab1/predictions.jsonl --profile beam_5
```

Omit --document-reviews to explicitly run pending. A supplied copy is snapshotted privately. The original template must remain blank. The importer validates original IDs, text and line breaks, version, scores, reviewer grouping and duplicate issue consistency. Context-only labels and whole-document ratings are separate. New returns require manual confirmation of provenance.

Primary runs/m14c3-de407ad237ec429a970e29685ff7b47f and repeat runs/m14c3-94c2a91d367346858e8b7c6e4fa1ab71 match across 34 files plus canonical manifests excluding only run_id. Earlier aab8dd74 was exploratory. Baseline 69/69 and final 80/80 offline tests. Eleven new tests include guarded package generation, synthetic scoring and profile doubles. The five-language plan and translation help passed. All 90 historical comparisons were unchanged. No heavy model, network request or inference required.

Profiles reference canonical decoding_experiments.json pinned by semantic digest and validate the six definitions against archived effective parameters during analysis. The optional --decoding-profile argument records profile, fingerprint, checkpoint and generation parameters in JSONL and metrics. Without it, historical provider generation arguments are unchanged. Forced Swahili BOS and disabled total-length cap remain provider responsibilities. No output cache exists. Weights remain shared. Future result caching must key on profile fingerprint and source plus model revisions. Real inference through the new switch remains untested.

Regression input may be an M1.4A archive predictions.jsonl with its environment and effective configuration files, or single-profile development JSONL with example_id, source, source_revision (segment SHA-256), text, status, truncated, model, model_revision, tokenizer_revision, configuration and fingerprint (profile fingerprint). Convert general document exports to these development IDs before comparing. Archived tokenizer revision is inferred from the pinned provider. Optional --human JSON is keyed by example ID with verified source, text, eligible, serious (category list) and rewrite. Use only validated returns. The comparator reports identity, structural and local risk differences separately. Changed wording is not a failure of meaning. No automatic approval.

## Limitations, decisions and next action

The [M1 audit](../docs/m1_acceptance.csv) classifies every requirement. **Engineering PASS WITH LIMITATIONS.** Existing real inference and document exports support engineering completion. Independent linguistic validation, license clearance for deployment, production acceptance and publication remain pending. Prioritize whole-document review, a separate bilingual assessment, counterbalanced timing and resolution of the register before promotion.

**M2 ready for engineering with limitations.** See [technical handoff](../docs/m2_readiness.md). No engineering blocker for proposed supported routes. Duruma remains human-required absent a validated provider. Swahili rules and profile preferences do not establish other languages' quality. No M2 implementation, model change, training or release occurred.
