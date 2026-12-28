# M2 · Multilingual draft routing

## Scope and changes

The document CLI supports direct Somali and Dholuo, direct and Swahili-pivot Kamba, and a human translation status for Duruma. The configured Kamba route defaults to the Swahili pivot. The CLI can select the direct route or run both for comparison. Swahili-only translation retains its original output format and decoding options.

The multilingual JSONL records the English source and revision, model legs, segment results, timings and one status per requested route. The Swahili intermediate is saved as a draft and used once within a batch, including when Swahili is also requested. Each pivot-based Kamba leg identifies its exact Swahili draft by run ID and content hash. An incomplete pivot blocks only dependent Kamba. Independent drafts and statuses remain in the batch.

## Data, hardware and model revisions

Windows Git Bash with the project Python 3.12.10 environment. The provider defaults to the pinned NLLB-200 distilled 600M checkpoint at f8d333a098d19b4fd9a8b18f94170487ad3f821d, using greedy decoding. The execution path shares one model instance across sequential legs with direction-specific tokenizers. Offline verification used test doubles and the tracked example text for a Duruma-only CLI smoke check. Historical M1.5G tokenizer verification is documented in the [readiness audit](milestone_01_05g_multilingual_readiness.md).

## Commands and evidence

~~~bash
source .venv/Scripts/activate
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python -m unittest discover -s tests -v
python -m news.cli translate --input examples/story.txt --targets dug --offline --output runs/m2/duruma.jsonl
~~~

All 147 tests passed. The Duruma smoke check emitted a batch and a needs_human_translation result and left PyTorch and Transformers unloaded. Offline tests verified both Kamba routes, successful Somali output when the pivot fails, the Duruma handoff, and reuse of the Swahili result and model within a five-language batch.

## Results by language and route

| Requested draft | Implemented path | Run evidence |
|---|---|---|
| Swahili | English → Swahili | Existing M1 real inference and offline compatibility coverage |
| Somali | English → Somali | Offline execution with a model double |
| Dholuo | English → Dholuo | Offline execution with a model double |
| Kamba | English → Kamba or English → draft Swahili → Kamba | Offline execution with a model double for both routes |
| Duruma | Human translation from approved Swahili, checked against English | Real CLI status verified. Approved text and human translation are pending. |

## Limitations, decisions and next action

Engineering and offline verification are complete for this scope. Real M2 inference and bilingual review remain pending. Mechanical review flags are screening signals. The Swahili percentage-word check is limited to English-to-Swahili. Kamba uses a raw machine pivot for draft comparisons and requires bilingual review against English. The Duruma status identifies the manual next step. Any linked Swahili pivot must be reviewed and approved before a translator uses it.

On a machine with the pinned checkpoint cached and sufficient memory, run the example through all model paths:

~~~bash
python -m news.cli translate --input examples/story.txt --targets swh som luo kam dug \
  --kamba-route both --offline --output runs/m2/multilingual.jsonl
~~~

Inspect each target record and its linked model leg, including the Swahili pivot and all segment review flags. The pending DEV2-005 M1.5E comparison has a separate resume command in the [readiness audit](milestone_01_05g_multilingual_readiness.md#pending-better-machine-run-from-m15e).
