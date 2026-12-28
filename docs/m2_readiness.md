# M2 technical readiness

Ready with limitations for later engineering. No general engineering blocker identified. Independent Swahili evaluation remains necessary for acceptance. The planner describes proposed routes only.

Keep provider mappings eng_Latn → swh_Latn, som_Latn and luo_Latn for direct English drafts. Plan Kamba through the shared Swahili pivot to kam_Latn, comparing direct English later. Duruma has no native NLLB target. Never send dug_Latn or substitute another language. Return explicit unsupported status and human translation fallback until a separate validated provider is available.

Use one sequential CPU worker, isolate failures by target, store intermediates and reuse the pivot only with matching source, checkpoint, tokenizer, profile fingerprint and pivot revision. Keep reviewed and raw pivots separate and invalidate stale derivatives after edits. Validate each mapping, target-specific decoding and linguistic checks independently. Swahili rules and decoding choices have no automatic authority elsewhere. Record reviewer identity and approval separately for each target. No release follows from successful execution.
