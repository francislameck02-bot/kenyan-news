# M1.4C.1 · Evaluation readiness · 22 December 2026

**READY WITH LIMITATIONS. HUMAN EVALUATION PENDING.**

## Scope and changes

The previous union of all flags sharing a segment ID let different histories affect the same isolated assessment. The new M14C1-v1 package separates 30 isolated pairs from four complete document variants. A reviewer should start with [segment_review.csv](../runs/m14c1-68aadcb1c55e4c509a1af65b1ea19a01/reviewer/segment_review.csv). This report is for coordinators only. Anyone already exposed to findings can help with editorial verification, but their judgments should be identified as exposed and kept outside a strictly blinded evaluation.

New scripts/review_package.py handles replay, provenance, context, blinding, packaging and resource reconstruction. scripts/review_scores.py handles independent and adjudicated files. Added tests/test_review_readiness.py, docs/reviewer_instructions.md, docs/scoring_rubric.md, docs/evaluation_protocol.md and this report. Updated docs/milestone_tracker.md. Existing diagnostic logic and legacy outputs remain unchanged. Use the versioned importer here instead of the historical union scorer.

## Data, hardware and model revisions

Confirmed Git Bash in C:/Users/edna.maina/Documents/multilingual/kenyan-news with local .venv Python 3.12.10. Archived Windows 11 CPU FP32, i5-10310U, four cores and eight logical processors, four inference threads, one inter-op thread, batch one, 256-token cap. facebook/nllb-200-distilled-600M revision f8d333a098d19b4fd9a8b18f94170487ad3f821d. No new inference, model fetch, timing experiment, dependency, decoding change, human label or approval.

Verified these read-only archives under runs/.

- m14a-f0b6faa1d5f24aa29e1f24feefb75620 and m14a-adb2da3bf4ad417395c3dd3492f7dab1. Both contain 15 sources × six configurations. All 90 pairs match by source, target, saved input and generated token counts. No missing, empty, failed or truncated rows. The original review IDs and full settings match their own archives. The replication only supplies a reproducibility and resource comparison.
- m14b-dc46630dd8e54e01a446ddd40a9b4e21 and m14b-a7a93037224c46f49a2b039c895a36be. Nonperformance files agree. Candidate SHA-256 6adaede31629c74508f15bb772ae141afd283355a04378ee4bd6a1533874e7b5 also matches the earlier d940 and 96de runs. The exploratory 38ef run differs and is excluded. M1.4B.1 uses swh_dev_v1 with 34 IDs. Rechecked 44 authored fixtures, 22 controls and 22 risky contrasts. No gold or acceptance data.
- Replayed 91 flags over 62/90 configuration records and confirmed the historical union of 38 findings across 24/30 pairs. No labels found in the archived annotation template. The new manifest records lineage, source and resource digests, and output hashes.

## Results by language and route

Direct English to Swahili, development only. The 15 source segments comprise five isolated smoke inputs and ten segments of one shared story. D01–D05 lack authentic document context. They never enter document review. The headline and three body paragraphs reconstructed from D06–D15 match examples/news_story.txt. Six source-to-document assignments produce four distinct complete drafts. Greedy and no-repeat share one, beam 3 and beam 3 with repetition penalty share another. Beam 5 and repetition penalty each contribute a distinct draft. These are correlated variants of a single story.

### Scope audit

- Local resource checks are government, county, district, ministry, cabinet, wra, allocation, disbursement, inflation, procurement, supplier, cancel, reject, deny, allegation, approval, forecast, possible, probable and selection. The local built-ins are range, actor, value, clock, entity, negation and empty.
- tanks, fall, rise and delivery accept a source context cue either locally or elsewhere. An isolated replay with empty context determines eligibility. children and deaths retain a local support decision but can attach extra surrounding evidence. The isolated payload excludes that evidence. conflict uses translated history for the same story and configuration. Earlier term states are updated across multiple rules.
- Each observed record was rechecked with original context and again with empty history and no surrounding text. Compare all semantic content including spans, reason, severity and source revision after removing diagnostic ID, configuration and source run. Abort on unexpected disagreement. The only observed contextual differences were nine conflict warnings. The other 82 findings reduce to 34 local findings on 23/30 pairs. No isolated disagreement. Nine contextual flags reduce to six across the four complete variants. Counts differ from the legacy segment union because the document is the unit.
- D13 has the same Swahili in all six rows. All have the local county warning. Beam 3 and beam 3 with repetition penalty transition from the earlier recognized Kaunti to Wilaya. The other four retain a suspicious administrative state and have no transition warning. The additional signal is confined to the corresponding document variant. No error is confirmed. A change back to a suitable term can also trigger a transition.

### Review package and schema

Primary runs/m14c1-68aadcb1c55e4c509a1af65b1ea19a01. Repeat runs/m14c1-381fe92eb40c4c7f8b4a739e4d9d3dfd. Earlier exploratory packages are excluded. The root manifest.json and environment.json are private.

The reviewer/ directory contains reviewer_instructions.md, scoring_rubric.md, segment_review.csv and document_review.csv. Give reviewers separate copies, withhold document context until segment submission and keep returned files immutable. UTF-8 BOM CSV supports spreadsheet import. Stable IDs are ordered by a digest independent of ranking. No private flags or configuration fields appear. Read the [rubric](../docs/scoring_rubric.md) for five individual anchors per dimension and harm definitions. Rate seven dimensions on segments and add contextual consistency for documents. Document scores cover the full text. Document error labels cover only issues requiring wider context.

The private coordinator/ directory contains candidate_mapping.json, document_mapping.json, diagnostic_scope.json, review_validation.json, segment_scorecard.json, document_scorecard.json, performance_comparison.csv, performance_summary.json, paired_latency.csv and evaluation_protocol.md. Mappings preserve exact texts, revisions, source and story IDs, segments, contribution lists and scoped findings. Source run IDs are linked by the root manifest.

Validate package version, complete ID coverage and text, one pseudonym and annotation version per file, integer scores 1–5, optional nonnegative finite editing seconds and rewrite decisions. Repeated rows must agree on scores and editing metadata. Each yes row needs a distinct issue/fact/evidence combination and severity. Reject contradictory or duplicate errors and contradictory clean rows. Explicit no is required for clean candidates. Partial, uncertain, error-only and score-only assessments are retained separately and excluded from scoring. Preserve original files and pass a separate consensus copy with --adjudication.

### Evaluation definitions

See [coordinator protocol](../docs/evaluation_protocol.md) for exact formulas and handling of missing evidence. Coverage requires exhaustive labels and complete scores. Count each eligible review ID once for any-error, and each eligible ID × issue once for category evaluation. Context predictions match whole variants only. The private one-to-one crosswalk prevents unrelated categories receiving critical credit. Evaluate human CRITICAL cells at three automated thresholds, any, HIGH or above, and CRITICAL alone. Keep maximum severity within each cell. Compare harm and urgency descriptively on matched cells. No occurrence-level claims. Confusion counts, per-category scores, precision, recall, F1 and false-negative rates carry raw denominators. Undefined ratios are null. No aggregate accuracy.

Scorecards expand each eligible ID only to its producing configurations. Report distributions, annotated errors, critical counts, rewrite decisions and editing times. Within each reviewer, match by English source and compare each dimension separately, retaining ties. Pairwise agreement uses overlapping fully assessed IDs before adjudication, exact agreement, nominal Cohen’s kappa for errors and linear weighted kappa for scores. Missing overlap or constant marginal ratings can make kappa undefined. Small samples and class imbalance constrain interpretation.

Current status is 0/30 segments and 0/4 documents reviewed. Agreement unavailable. No human quality estimate, reference metric, statistical significance or winner.

### Existing performance evidence

Every row below contains 15 completed records. Recomputed all fields from saved prediction records and compared with both archived CSV and JSON summaries. Time in seconds. Memory is sampled peak process RSS and minimum system availability in MiB. Relative is total divided by same-run greedy time. Change compares the replica with the primary for each configuration. Nearest-rank p95 equals maximum for 15 observations.

| Run | Configuration | Total | Mean | Median | p95 | Min | Max | Tokens | Tokens/s | Relative | RSS | Available | Change % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| primary | greedy_baseline | 72.43 | 4.83 | 4.77 | 6.84 | 2.95 | 6.84 | 295.00 | 4.07 | 1.00 | 2888.50 | 898.04 | 0.00 |
| primary | beam_3 | 121.73 | 8.12 | 8.57 | 10.84 | 5.07 | 10.84 | 293.00 | 2.41 | 1.68 | 2921.76 | 268.30 | 0.00 |
| primary | beam_5 | 131.87 | 8.79 | 8.76 | 12.97 | 5.60 | 12.97 | 295.00 | 2.24 | 1.82 | 2958.47 | 626.83 | 0.00 |
| primary | repetition_penalty_1_1 | 66.01 | 4.40 | 4.54 | 6.11 | 2.81 | 6.11 | 292.00 | 4.42 | 0.91 | 2933.32 | 843.51 | 0.00 |
| primary | no_repeat_ngram_3 | 69.15 | 4.61 | 4.74 | 6.51 | 2.65 | 6.51 | 295.00 | 4.27 | 0.95 | 2914.77 | 818.86 | 0.00 |
| primary | beam_3_repetition_1_1 | 116.52 | 7.77 | 8.18 | 9.73 | 5.26 | 9.73 | 293.00 | 2.51 | 1.61 | 2920.54 | 782.82 | 0.00 |
| replica | greedy_baseline | 89.56 | 5.97 | 5.36 | 11.31 | 2.54 | 11.31 | 295.00 | 3.29 | 1.00 | 2887.22 | 1019.38 | 23.64 |
| replica | beam_3 | 109.78 | 7.32 | 6.93 | 16.87 | 4.10 | 16.87 | 293.00 | 2.67 | 1.23 | 2916.68 | 921.23 | -9.82 |
| replica | beam_5 | 139.29 | 9.29 | 7.11 | 22.37 | 4.04 | 22.37 | 295.00 | 2.12 | 1.56 | 2947.97 | 834.95 | 5.63 |
| replica | repetition_penalty_1_1 | 71.88 | 4.79 | 4.60 | 8.39 | 2.36 | 8.39 | 292.00 | 4.06 | 0.80 | 2915.85 | 803.31 | 8.91 |
| replica | no_repeat_ngram_3 | 80.74 | 5.38 | 4.59 | 17.38 | 2.31 | 17.38 | 295.00 | 3.65 | 0.90 | 2914.06 | 682.83 | 16.76 |
| replica | beam_3_repetition_1_1 | 111.30 | 7.42 | 6.93 | 15.04 | 3.92 | 15.04 | 293.00 | 2.63 | 1.24 | 2920.18 | 780.68 | -4.48 |

The 90 calls total 577.71 s primary and 602.55 s replication (+4.30%). Paired_latency.csv in coordinator/ gives 180 ordered measurements, same-source greedy deltas and ratios, matched replica deltas and session IDs. Primary session counts were 0, 0, 87 and 3, with one final call each for beam 5, repetition penalty and no-repeat after restart. Replica used one 90-row session. Greedy ran first. Available memory varied and process RSS includes shared allocations. Generated lengths vary by setting. CPU frequency, thermals and background workload were uncontrolled or unrecorded. Timing differences cannot establish causality or semantic quality. Keep experiments separate.

Proposed future protocol only: rotate all six settings including greedy through six starting positions on matched sources, log seed and balance order, warm up consistently, record session interruptions, clock frequency, thermal state, memory and background load. Retain one CPU FP32 instance, batch one, four threads and one inter-op thread, existing safeguards and sequential execution. No timing rerun here.

## Commands and evidence

```bash
cd ~/Documents/multilingual/kenyan-news
source .venv/Scripts/activate
export PYTHONUTF8=1
python -V
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
python -m news.cli translate --help
a=$(python -m scripts.review_package)
b=$(python -m scripts.review_package)
echo "$a" "$b"
diff -r "$a" "$b"
python -m scripts.review_scores "$a" segment "$a/reviewer/segment_review.csv"
python -m scripts.review_scores "$a" document "$a/reviewer/document_review.csv"
```

For returned files replace the last file argument with one or more independent copies of the same kind. The optional --adjudication argument takes a separate file. Keep stdout private.

58/58 offline tests passed, including the previous 45 and 13 new tests. Synthetic cases cover score validation, missing and conflicting labels, severity thresholds, paired changes, coverage and agreement. Regression checks include actual D13 differences, source gates, mapping invariance, document merging and blind exports. Package generation passed with a socket audit guard and no provider, torch or transformers import. Final package directories compared byte-for-byte equal. Planner retained five routes including manual Duruma. Translation help remained available.

## Limitations, decisions and next action

M1.4C remains in progress. Before M1.4C.2 arrange independent Kenyan Swahili assessment, preserve raw returns, inspect disagreement before adjudication and flag prior exposure. One story cannot establish general performance. The workflow cannot guarantee a reviewer has reported every error or prove independence from a pseudonym. Earlier archive files, CLI and defaults are unchanged. No M1.4C.2, M1.4C.3 or M2 work performed.
