# Milestone 1 · English to Swahili translation baseline · 22 December 2026

**Engineering complete with limitations.** The application can produce reviewable English-to-Swahili document drafts on the existing CPU. Independent linguistic evaluation, production acceptance and publication authorization remain pending.

## Scope and changes

The project investigates whether Kenyan news scripts can be translated into faithful, editable drafts before later reviewed narration. M0 audited the machine. M1.1 established a project-local CPU environment. M1.2 demonstrated real inference. M1.3 added token-aware document processing. M1.4A compared six settings. M1.4B added deterministic risk checks. M1.4C.1 separated local from contextual evidence. M1.4C.2 evaluated developer assessments and edits. M1.4C.3 adds a provisional research decision, opt-in profiles and regression checks.

The flat news package separates route planning, segmentation, optional provider loading, translation, integrity checks and structured exports. UTF-8 input retains paragraph separators, revision hashes, source offsets and IDs. Oversized units are subdivided or fail visibly. Drafts, metrics, review files and ordered Swahili text use separate outputs.

## Data, hardware and model revisions

Windows 11, Intel Core i5-10310U, four physical cores, eight logical processors, about 15.78 GiB RAM, Python 3.12.10. Single CPU FP32 model, four threads, one inter-op thread, batch one and 256 new tokens. facebook/nllb-200-distilled-600M at f8d333a098d19b4fd9a8b18f94170487ad3f821d. Recheck noncommercial license and deployment rights before use beyond research.

## Results by language and route

English → Swahili only. Both archived runs agreed on 90 predictions across 15 segments and six configurations. Thirty distinct pairs were scored by one AI-assisted developer with prior exposure. Twenty-eight error decisions resolved. Local flags detected 21/23 erroneous pairs but only 28/45 positive category cells. Lexical choice is a major gap. No critical-error recall estimate is possible.

On 14 matched sources, beam 5 had six HIGH drafts versus greedy's eight and one full rewrite versus four. Removing two influential examples eliminates the net HIGH count advantage. A county designation regresses. Additional inference averaged about four seconds per segment. Surface edits cannot estimate reviewer time. Keep greedy as the historical control, CPU fallback and application default. Beam 5 is an opt-in research candidate. No configuration is approved for publication.

## Commands and evidence

Run from Git Bash with the local environment and existing private archives.

```bash
source .venv/Scripts/activate
export PYTHONUTF8=1
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
python -m news.cli translate --help
python -m scripts.run_baseline_selection --document-reviews data/reviews/m14c2/document_review_completed_v1.csv
```

See the [decision report](milestone_01_04c3_baseline_selection.md) and [acceptance audit](../docs/m1_acceptance.csv).

## Limitations, decisions and next action

The story contains correlated segments. Its four variants have no completed document assessments at this audit. Resolve clock conventions and terminology, obtain independent bilingual evidence on more stories, measure editing time and review the decision before any default change. [M2 technical preparation](../docs/m2_readiness.md) is ready with limitations. No multilingual inference or narration has been implemented here.

## M1.4C.3A document evaluation addendum · 22 December 2026

The [document assessment](milestone_01_04c3a_document_review.md) supersedes the pending status above. Four distinct drafts of one English story now have development ratings from the project owner. Document-specific AI assistance and personal verification are unknown. Independent evaluation, production acceptance and publication clearance remain pending.

All four drafts require full rewriting. The 18 coherence annotations include ten HIGH findings. County identity and tank references break across paragraphs. Greedy scored 1/5 for both factual accuracy and contextual consistency. Beam 3 and Beam 5 scored 2/5 on each and tied on all eight dimensions despite differing text. No configuration avoided a document rewrite. The earlier hypothetical segment thresholds cannot establish document editing savings.

Keep greedy as default and control. Beam 5 remains a provisional segment research candidate. Compare Beam 3 on additional complete stories before paying for wider search. Preserve both editorial versions until adjudication, especially the intended civil time and spoken convention. M1 engineering remains complete with limitations. M2 engineering preparation remains ready with limitations.
