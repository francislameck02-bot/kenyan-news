# M1.5G · Multilingual readiness audit

**Ready with limitations for M2 engineering.** The route planner covers all five targets. The cached tokenizer supports the proposed NLLB routes for Swahili, Somali, Dholuo and Kamba, including direct Kamba as a comparison. The CLI currently generates only English-to-Swahili drafts. Duruma requires a human workflow while a separate provider is unverified.

## Scope and changes

Audited the proposed graph in configs/routes.json, the CLI, the Swahili document translation path and the NLLB provider in the established project workspace at base commit cb2a6e5, with the existing milestone work in the working tree. Updated the tracker. No model weights loaded or translations generated during this audit.

## Data, hardware and model revisions

The tokenizer check used the cached facebook/nllb-200-distilled-600M snapshot f8d333a098d19b4fd9a8b18f94170487ad3f821d in the Windows Python 3.12.10 environment. The planner used examples/story.txt. No benchmark source was sent to a provider.

## Commands and evidence

From the repository root in Git Bash:

~~~bash
source .venv/Scripts/activate
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
python -m news.cli translate --input examples/story.txt --targets som luo kam dug --offline
~~~

All 143 offline tests passed. The planner emitted five ordered steps with a shared English-to-Swahili leg and a human-required Duruma leg. The final command returned exit code 3 with the current Swahili-only implementation message. To repeat the tokenizer probe, instantiate NllbProvider with local_only=True for each route leg below, call load_tokenizer(), and record target_id and whether model is None. For swh to dug the constructor raised the expected unsupported-direction error.

## Results by language and route

| Output | Route | Evidence and remaining work |
|---|---|---|
| Swahili | eng_Latn → swh_Latn | Cached target ID 256168. Existing document CLI and historical inference evidence. Greedy isolated remains the performance baseline. |
| Somali | eng_Latn → som_Latn | Cached target ID 256159. Implement direct document execution and test fidelity with a bilingual reviewer. |
| Dholuo | eng_Latn → luo_Latn | Cached target ID 256111. Implement direct document execution and test fidelity with a bilingual reviewer. |
| Kamba | eng_Latn → swh_Latn → kam_Latn | Cached Kamba ID 256082 for both Swahili and English inputs. Implement the pivot, retain the intermediate draft and compare direct English separately. |
| Duruma | English → Swahili → human Duruma translation | Planner requires human translation. NLLB rejects the direction at construction. M2 needs an explicit per-target status and a reviewer handoff. |

## Limitations, decisions and next action

M2 should return a traceable draft or an explicit status for each target and preserve successful drafts if a different route fails. Reuse one Swahili intermediate per compatible source and configuration and retain its provenance. Keep raw experimental pivots distinct from edited pivots and invalidate downstream results when the relevant source or pivot changes. Real inference, target-specific checks, bilingual review and release decisions remain separate. Duruma provider access and usage terms remain unverified.

### Pending better-machine run from M1.5E

Eligibility v2 includes owner-approved DEV2-005 r2. The historical comparison and benchmark used 11 stories. The 12-story reuse run stopped at 56/168 slots, all verified historical outputs, with zero new generations and about 2.59 GiB minimum available RAM against a 3 GiB load threshold. All 154 historical outputs were verified for reuse. The remaining new work comprises 14 DEV2-005 slots and 10 generation calls after identical inputs are reused.

On the better machine, use the same repository-relative paths and the pinned local checkpoint. Preserve the preparation, historical full run, referenced pilot archive and interrupted output directory, including their manifests and dependencies. The run artifacts are local and should be transferred privately. From the repository root in the prepared environment:

~~~bash
source .venv/Scripts/activate
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python -m scripts.run_context_full --resume \
  --preparation runs/m15e-prep-bd4d7bcea43849f5889b64afbe12cb38 \
  --out runs/m15e-full-12-reuse-1bc2567e721d4efd9ec9b963df3a4b09 \
  --reuse-full runs/m15e-full-7335aaf257214a20a6ff410ce16d83f6
~~~

After completion, verify the new archive and compare the seven DEV2-005 sentence pairs. Report alignment holds, isolated fallbacks and factual errors, including whether the signs are placed at both ends of each of the two paths.
