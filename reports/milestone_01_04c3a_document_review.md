# M1.4C.3A document review and M1 evidence reconciliation

22 December 2026 | Ready with limitations

## Scope and changes

**Executive summary.** The project owner scored four Swahili drafts of one development story. All four require full rewriting. Beam 3 and Beam 5 tied on every document rating despite different text. Neither resolved the institutional and water tank references. Keep greedy as the application default and control. No document winner emerged.

The offline addendum reads the original package and frozen predictions. The shared reader now recognizes four exact headers (segment 23 or 24 columns, document 24 or 25). The extended forms insert `correct_swahili_translation` after the raw target. Unknown or duplicate headers fail. The reader preserves multiline quoted UTF-8 cells, original identifiers, individual corrections and repeated findings. It separates scores from editorial alternatives. Conflicting ratings or duplicate annotations fail validation. The private byte copy preserves original line endings.

## Data, hardware and model revisions

The download `~/Downloads/document_review_completed_v1.csv` matched the expected SHA-256 and the new private archive `data/reviews/m14c2/document_review_submitted_v1.csv` exactly.

```text
39CE20BDFE469913973DB715A1D82A5F81FBADB46EDD325D0D99E43C3C8D37D8
```

The project file named `document_review_completed_v1.csv` still matched the blank template (SHA-256 A68590856D530A0AAA21663098FAD396397815724393EE07730726E2BCA5A374). It was left intact. Both reviews and runs remain Git-ignored. Each run creates a checksum-verified, read-only snapshot with exclusive creation. Filesystem permissions can be changed by the owner.

The submitted 25-column schema passed. English, raw Swahili, paragraph sequence, package, source revisions, review IDs and configuration assignments matched the archived package. No duplicate finding, score conflict, invalid category, severity, out-of-range score or conflicting rewrite response was found. All four IDs have eight ratings and a rewrite decision. All 18 findings were retained. No editing times were recorded. All supplied reconciliation targets matched.

**Provenance.** One project developer, `sw_reviewer_01`, version `v1`, supplied the review with prior exposure to results. AI assistance and personal verification are documented for the earlier segment review only. Both are unknown for this document submission. Agreement is unmeasured. Corrections are development proposals. Independent assessment, production acceptance and publication clearance remain pending.

Archived CPU FP32 runs used facebook/nllb-200-distilled-600M at model/tokenizer revision `f8d333a098d19b4fd9a8b18f94170487ad3f821d` on Windows 11, Intel i5-10310U. No model was loaded for scoring. The input manifest retains historical lineage through these primary runs.

- Package `m14c1-68aadcb1c55e4c509a1af65b1ea19a01`
- Segment evaluation `m14c2-11793b5549654853830dc7eac0a4bbbd`
- Baseline `m14c3-de407ad237ec429a970e29685ff7b47f`

## Results by language and route

### English to Swahili document scores

Higher is better on each 1–5 scale. Free means freedom from additions. Shared ID prefixes indicate identical text. All six rows map to one source.

| Configuration | ID prefix | Adequacy | Fluency | Terms | Facts | Register | Complete | Free | Context | Rewrite |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Greedy | 94a37b | 2 | 3 | 1 | 1 | 2 | 3 | 3 | 1 | Yes |
| No-repeat trigram | 94a37b | 2 | 3 | 1 | 1 | 2 | 3 | 3 | 1 | Yes |
| Penalty 1.1 | 9a6147 | 2 | 3 | 1 | 1 | 2 | 3 | 3 | 1 | Yes |
| Beam 3 | b35b88 | 2 | 3 | 2 | 2 | 3 | 4 | 5 | 2 | Yes |
| Beam 3 + penalty | b35b88 | 2 | 3 | 2 | 2 | 3 | 4 | 5 | 2 | Yes |
| Beam 5 | f62c1c | 2 | 3 | 2 | 2 | 3 | 4 | 5 | 2 | Yes |

### Contextual errors and diagnostic coverage

All 18 submitted labels are coherence. The following themes are analyst descriptions. Totals are 10 HIGH, 4 MEDIUM, 4 LOW and 0 CRITICAL.

| Theme | Findings | Evidence and overlap with local issues |
|---|---|---|
| Institutional continuity | 4 HIGH | D07/D08/D13/D15 change Kwale's identity and obscure who issued the report. Local administrative errors can contribute. |
| Tank reference | 4 HIGH | D08 to D12 shifts from mizinga to masanduku hayo. Local noun errors also break the demonstrative link. |
| Unsupported antecedent | 2 HIGH | D14 refers to previously unidentified children in the greedy and penalty drafts. The missing antecedent compounds a local meaning error. |
| County labels | 4 MEDIUM | D07 and D13 use inconsistent administrative terms for Kwale and Kilifi. This can overlap institutional drift. |
| Headline number | 4 LOW | D06 plural versus D07 singular becomes visible across units. This may be stylistic. |

The private error CSV links each finding to its evidence, explanation, proposed correction, segment references and configurations. Keep the 45 segment findings separate. A repeated noun error and the resulting broken reference may describe the same failure. No combined count or automatic merge is justified.

Six archived LOW county transitions across unique drafts expand to nine warnings by configuration. Greedy and penalty drafts flagged D07–08 and D13–15, Beam 3 flagged D08–13 and Beam 5 flagged D07–08. These indicate inconsistent administrative wording and possible institutional changes. They do not establish the intended publisher. None directly tested tank identity, missing antecedents or headline number.

Both draft detection and the supported draft × coherence comparison give TP 4, FP 0, FN 0, TN 0. Precision, recall and F1 are each 100% on four positive variants of one story. Specificity is undefined. There are no clean controls and no defensible one-to-one occurrence alignment. Occurrence precision and recall remain undefined. Earlier segment detection remains 21/23 positive candidates and 28/45 category matches.

### Editorial resolution

Two full corrections occur in 16 and 2 records. Spreadsheet rows 4 and 8 respectively disagree with other rows inside `doc-b35b88ec5daa9c4234586a87` and `doc-9a614725cbb7e1ca55fc8fe2`. All scores stand. Review both in `document_editorial_resolution.csv` alongside `editorial_document_variants.jsonl`. Frequency gives no editorial mandate.

- The comma after 15 Januari leaves the date unchanged.
- Aliwapa walimu maelezo and alitoa maelezo kwa walimu differ in phrasing.
- Saa nne na nusu asubuhi (10:30 a.m.) and saa 4:30 asubuhi require explicit spoken and numeric conventions. Civil readers could infer a six-hour difference. Confirm the intended 10:30 civil time before narration. D10 remains unresolved.
- Bado hatujamchagua versus bado hatujachagua changes explicit object marking. Check the provider reference.
- Both documents use matangi and mtoa huduma. Reconcile those terms with segment proposals matanki and msambazaji separately.

No preferred correction, candidate-specific document distance or gold reference was assigned.

### Segment and document comparison

Segment means and rewrite counts use matching sources within each scope. The 14 include five separate examples and nine resolved story units. Both segment scopes exclude D10. The complete draft includes all ten story units. Ordinal document judgments cannot be subtracted from segment means to estimate a quality loss.

| Group | 14 adequacy / facts | 14 HIGH / rewrites | Story 9 adequacy / fluency / terms / facts | Story 9 rewrites |
|---|---|---|---|---:|
| Greedy, no-repeat, penalty | 3.43 / 3.29 | 8 / 4 | 3.67 / 4.44 / 3.44 / 3.44 | 2 |
| Beam 3 with or without penalty | 3.50 / 3.29 | 8 / 1 | 3.78 / 4.56 / 3.44 / 3.56 | 0 |
| Beam 5 | 3.79 / 3.71 | 6 / 1 | 3.78 / 4.56 / 3.56 / 3.67 | 1 |

Beam 3 illustrates the gap most clearly. None of nine resolved story segments needed rewriting individually, yet the complete story required a rewrite. Fluent sentences can conceal accumulating terminology failures. Beam drafts had better continuity scores and avoided the children finding, yet both HIGH reference problems persisted.

### Cost and provisional decision

Against greedy, all three beam settings avoided three rewrites on 14 resolved segments. Dividing extra generation seconds by three yields hypothetical editing seconds needed per avoided rewrite. The second pair of columns sums archived generation times over ten story calls. These are uncontrolled measurements and exclude human work.

| Configuration | Segment threshold primary / repeat (s) | Story generation primary / repeat (s) |
|---|---|---|
| Greedy | undefined | 44.27 / 65.55 |
| No-repeat | undefined | 41.77 / 38.82 |
| Penalty | undefined | 41.48 / 36.98 |
| Beam 3 | 15.60 / 8.16 | 77.52 / 59.28 |
| Beam 3 + penalty | 13.80 / 8.27 | 74.68 / 59.83 |
| Beam 5 | 18.86 / 17.99 | 81.99 / 64.59 |

Every comparison avoided zero document rewrites. Seconds per avoided document rewrite are null (blank CSV). No measured editorial savings exist. Beam 5 cost 4.47 and 5.31 seconds more than Beam 3 on the story with no additional recorded document benefit.

Keep the [previous segment analysis](milestone_01_04c3_baseline_selection.md), severity transitions, post-edit evidence and Pareto results separate. Recalculated segment Pareto membership agreed. Beam 5 retains a provisional segment role, sensitive to D03 and D14. Removing both ties adequacy and HIGH counts with greedy and leaves only 0.083 factual advantage. D15 still shows a serious administrative regression. Use Beam 3 as the lower observed cost document comparator. Retain greedy for constrained use and as control. No combined score or promotion.

## Commands and evidence

Local Python 3.12.10 passed pip check. The original 80 tests passed before changes. All 90 passed afterward including the guarded offline repeat. The planner returned plan_only for five targets with human-required Duruma. No dependency, decoding default, semantic rule, weight, historical review or prediction changed.

Primary `runs/m14c3a-070c778793da4f1388381a96f4cd9288/` and repeat `runs/m14c3a-eb5d2447a93a46d59d53eef7b05e154d/` have 16 byte-identical payloads each. Hash-validated manifests match after excluding run ID. The manifests index all validation, provenance, score, diagnostic, editorial, comparison and decision files.

Reproduce in Git Bash with the private archives present.

```bash
cd ~/Documents/multilingual/kenyan-news
source .venv/Scripts/activate
export PYTHONUTF8=1
pwd
git status --short
which python
python --version
python -m pip check
sha256sum data/reviews/m14c2/document_review_submitted_v1.csv
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
a=$(python -m scripts.run_document_review | tr -d '\r')
b=$(python -m scripts.run_document_review | tr -d '\r')
echo "$a" "$b"
diff -r -x reproducibility_manifest.json "$a" "$b"
python - "$a" "$b" <<'PY'
from pathlib import Path
from scripts.baseline_evidence import canonical
import sys
x,y = [canonical(Path(p),'reproducibility_manifest.json') for p in sys.argv[1:]]
assert x == y
PY
```

## Limitations, decisions and next action

M1 engineering is complete with limitations. M2 engineering preparation is ready with limitations and M2 has not started. One correlated development story, one exposed reviewer, unresolved editorial choices, missing editing times and no negative documents prevent acceptance claims.

**Proposed context study only.** Use additional permitted stories, hold out independent acceptance stories and retain isolated sentences as the paired control. Vary one factor at a time with fixed decoding and model revision. Test headline conditioning and previous-sentence conditioning where supported, paragraph input, terminology assistance, entity/reference tracking and controlled contextual post-editing. NLLB is sentence-oriented. Count tokens including special tokens against the project input budget before generation, split at recorded boundaries or reject overflow, and never silently truncate. Concatenation may contaminate output or translate the context itself.

Track source IDs and paragraph order through alignment. Audit missing or duplicated sentences, extra claims, leaked context, entity identity, antecedents and headline agreement. Include clean controls. Blind independent bilingual reviewers to conditions, adjudicate disagreements, measure timed editing, latency and peak memory, and compare paired outcomes by story. Keep this development story outside acceptance. No context experiments were implemented.
