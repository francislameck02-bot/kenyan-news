# Independent English to Swahili review

Work privately. Read scoring_rubric.md. Use a separate copy of each CSV and leave the originals untouched. In Excel import as UTF-8 with comma delimiter and double-quote text qualifier. Set the first four columns to Text, wrap text and expand row heights. Preserve internal paragraph breaks. Save as CSV UTF-8. Do not sort individual columns.

1. Complete segment_review.csv first. Read each English passage and Swahili draft in isolation. Record uncertainty if context is insufficient. Save and freeze this file before opening document_review.csv.
2. In document_review.csv read both full texts including the headline. Rate the whole draft. In the error rows record only issues that require wider context to establish, such as changing references across paragraphs. Do not repeat errors already evident in a single segment. A document can have low quality scores yet no additional contextual error.
3. Keep package_version, review_id, english and swahili unchanged. Enter the same reviewer_id (a pseudonym) and annotation_version (e.g. v1) throughout each file. Assign every applicable score from 1 to 5. Higher is better. The additions score measures freedom from unsupported material.
4. For a completed assessment enter yes or no in error_present. Use no only after checking the entire unit. Leave issue through target_evidence and proposed_correction empty for no. Use uncertain with comments when unresolved. Blank means unknown.
5. For yes, enter one issue code, human_severity and affected_fact per row. Quote relevant source_evidence and target_evidence where available. Identify the passage in affected_fact. Duplicate the whole row for each additional issue. Keep identity, scores, editing_seconds and rewrite identical within an ID. List every error once. Use comments for rationale and proposed_correction for an optional edit.
6. Optionally enter total editing_seconds as a nonnegative number and rewrite as yes or no for whether a full rewrite is required. Return both files privately to the coordinator. Do not discuss ratings before submission.

## Editorial issue codes

Choose the most specific code for the primary harm. Use participants for names, actors or recipients, jurisdiction for levels of government, public_body for institutions or titles, equipment for physical assets, word_choice for other terminology, event for changed actions, speaker for attribution, certainty for likelihood, timing for tense or aspect, polarity for negation, trend for direction, measurement for quantities, dates or times, extra for unsupported content, missing for omissions, coherence for inconsistent references, and other for remaining issues.
