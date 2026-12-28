# Independent annotation guide · development v1

A coordinator gives each bilingual editor only a copy of annotation_template.csv. Keep IDs and both texts unchanged. Keep the mapping, reports, automated findings and configuration names inaccessible during assessment. Preserve the original M1.4A sheet. Review all candidates, including apparently ordinary ones. Save UTF-8 CSV with the same headings. Use one pseudonym and annotation version per file.

Compare the English facts, speaker, time, place, scope and degree of certainty with the Swahili. Record exact excerpts and affected_fact. Leave unavailable evidence blank. Mark error_present as yes for an error and duplicate the row for each additional error, distinguishing facts or evidence. Mark no once with blank category and severity only after checking the whole pair. Leave uncertain decisions blank and explain in reviewer_comments. A partial decision holds the pair out of scoring. Scores are optional, from 1 (unusable) through 3 (substantial editing) to 5 (fully satisfactory) for adequacy, fluency, terminology and factual_accuracy. Suggested corrections remain proposals.

Use these exact error_category values.

- terminology covers domain wording. administration covers government units. institution covers public bodies and official titles. infrastructure covers equipment.
- action covers event identity or omission. attribution covers claims and speakers. modality covers uncertainty. aspect covers timing and completion. negation covers polarity.
- entity covers names and acronyms. addition covers unsupported concepts. quantity covers values, units, dates and clocks. direction covers trends.
- consistency covers incompatible wording across segments, if independently available. integrity covers missing output. Use other for uncovered issues.

For human_severity use INFO for incidental issues, LOW for minor wording problems, MEDIUM for ambiguity affecting understanding, HIGH for a material change of fact and CRITICAL for plausible serious harm such as a false death report. Automated levels indicate review urgency only. Discuss disputed local usage with Kenyan Swahili editors, consulting agency terminology in context. Preserve independent files unchanged. Record disagreements and adjudication in a separate version with evidence and rationale. Never silently merge reviewers or treat corrections as approvals.

## Scoring contract

Import one complete assessment file at a time. A yes list must be exhaustive for the pair. Blank rows carry no negative evidence. Exact duplicates collapse. Conflicting labels fail validation. Candidate detection asks whether any flag and any error occur. Category detection uses the Cartesian product of reviewed IDs and the fixed category vocabulary, including other. Critical detection uses the same units and requires CRITICAL on both sides within the same category. A wrong category can therefore match only the broad any-error question. Union flags across configurations for the same ID, including contextual warnings. Counts do not measure individual occurrences. Many absent categories inflate true negatives. Coverage is reviewed IDs divided by all IDs. Undefined ratios are null. No reviewed IDs yields only coverage and pending status.

The checks cover limited vocabulary and selected numerical formats. Unflagged means no detected risks under the implemented checks. All drafts still require human assessment.
