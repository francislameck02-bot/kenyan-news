# Kenyan News Translation

Start from the folder containing this README. The CLI plans routes offline using the standard library. The optional NLLB provider generates document drafts for Swahili, Somali, Dholuo and Kamba one segment at a time.

## Windows quick start with Git Bash

The planner supports Python 3.11+. For the Windows x64 CPU setup use CPython 3.12.10. Create the environment once at its final path from the repository root, then activate it in each new terminal.

~~~bash
py -3.12 -m venv .venv
source .venv/Scripts/activate
python -c 'import pathlib, sys; print(sys.executable); assert pathlib.Path(sys.prefix).samefile(".venv")'
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets kam som luo dug swh
~~~

The planner needs no external dependencies. In VS Code select `.venv/Scripts/python.exe`. After moving a checkout, preserve the old environment and recreate it locally. Activation scripts can retain absolute paths.

## Optional CPU environment for NLLB

Run in the activated environment above. Install the CPU wheel from PyTorch first, then resolve its dependencies and the project extra from PyPI. Complete both steps before importing torch. The exact `+cpu` pin prevents fallback to another build.

~~~bash
.venv/Scripts/python.exe -m pip install --index-url https://pypi.org/simple pip==26.3.1
.venv/Scripts/python.exe -m pip install --no-deps --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.16.0+cpu
.venv/Scripts/python.exe -m pip install --index-url https://pypi.org/simple --only-binary=:all: -c configs/cpu-win-py312.txt -e '.[translation]'
python -m pip check
HF_HUB_OFFLINE=1 python -c 'import torch, psutil, sentencepiece; from transformers import AutoTokenizer, NllbTokenizer, AutoModelForSeq2SeqLM, M2M100ForConditionalGeneration; assert torch.version.cuda is None and torch.ones(2).sum().item() == 2'
~~~

The pip constraints capture the tested Windows runtime. Refresh them with `python -m pip freeze --exclude-editable` in a clean verified environment when changing pins. No model files are needed for these checks.

The plan command returns JSON. Swahili is scheduled once and can be hidden from requested outputs. Duruma remains a manual translation step. Targets are swh, som, luo, kam and dug. Source scripts must be UTF-8.

## Real English to Swahili smoke test

After installing the optional CPU environment, run from the repository root in Git Bash.

~~~bash
source .venv/Scripts/activate
python -m scripts.smoke_test_nllb
# Repeat with no network once the files are cached
HF_HUB_OFFLINE=1 python -m scripts.smoke_test_nllb --offline
~~~

The first run fetches config and tokenizer files from [Meta's NLLB checkpoint](https://huggingface.co/facebook/nllb-200-distilled-600M/tree/f8d333a098d19b4fd9a8b18f94170487ad3f821d), checks both language tokens, then fetches the single 2.46 GB PyTorch file. Allow extra disk space for temporary files. The default cache is ~/.cache/huggingface/hub outside Git. Set HF_HOME before starting Python to relocate it. Windows without symlink support can use more space. If the cache is incomplete, check network access and disk space and rerun online with the same revision. Keep weights-only loading enabled.

Use one worker with four CPU threads, FP32 and batch one. Aim for 6 GiB available before starting. The runner stops below 3 GiB after tokenizer initialization. This guard cannot guarantee sufficient memory. If Windows starts paging heavily, interrupt the run, free memory and retry. The provider itself leaves resource checks to its caller.

Each run writes metrics.json and, after model load, UTF-8 results.jsonl under a new runs/m12-* folder. Inspect status, truncated and warnings before using a draft. These five fictional examples are development probes only. A nonzero exit indicates an error or incomplete output. No translation is approved for publication. Review the model card's noncommercial terms.

~~~python
from news.providers.nllb import NllbProvider

provider = NllbProvider(source="eng", target="swh", local_only=True)
provider.load()  # Optional. First translation also loads it.
draft = provider.translate("The meeting starts on Friday.")
if draft.truncated:
    raise RuntimeError("Incomplete draft")
print(draft.text)
~~~

Reuse the same provider sequentially. Inputs over 512 tokens including special tokens are rejected. The default generation cap is 256 new tokens. The provider accepts model_id and revision together for compatible single-file NLLB repositories. Use a trusted immutable revision. Only the default English to Swahili pair is exercised here.

## Translate a news script

Use the CPU setup above. The first online smoke test populates the model cache. For a cached document run in Git Bash, choose a fresh output name. The Kwale story is fictional development material and must stay out of frozen evaluation data.

~~~bash
source .venv/Scripts/activate
HF_HUB_OFFLINE=1 python -m news.cli translate --input examples/news_story.txt --targets swh --output runs/m13/new.jsonl --offline
~~~

Omit --output for a unique folder under runs/. Use --offline to require cached files. Without that flag, the provider may fetch missing assets. Keep private scripts and outputs outside version control. Only swh executes. Use plan for all five proposed routes.

- Input is nonempty UTF-8 text with an optional BOM. Use blank lines between paragraphs and put the headline on its own line. Use a blank line after the headline to disambiguate wrapped prose. CRLF and LF are preserved. The first unpunctuated line before further text is treated as a headline.
- Local rules handle quoted endings, titles, decimals, common dates and times. Initials, ambiguous abbreviations, punctuation and hard line breaks still need review. Over 512 NLLB tokens including specials, try clause breaks at semicolons, colons or selected comma-conjunction pairs. If any clause cannot fit, retain the whole failed source. Never clip it.
- new.jsonl holds raw segment drafts, errors, source text, offsets, IDs, revision, route, token counts and latency in seconds. Offsets are zero-based Unicode indices with exclusive ends after BOM removal. Concatenate separator_before + source_text + separator_after in order to recover the decoded source. Child IDs link to the original sentence. new.swh.txt uses the same separators around unchanged drafts. Failed or capped segments get explicit placeholders and an incomplete banner.
- new.metrics.json includes timings, token totals, memory in bytes and run configuration. new.review.json lists flagged IDs and structural issues. One sequential CPU model serves all segments. Allow several seconds per segment and aim for 6 GiB available RAM. CLI imports stay lightweight.
- Exit codes are 0 for a complete draft, 2 for input, configuration or output errors, 3 for unsupported execution, 4 for incomplete results and 5 for initialization failure. Existing artifacts are never overwritten. Check the cache, installed CPU extra and free memory on exit 5.

For Python callers, pass decoded text and an NllbProvider instance to news.translate.translate_document. It returns rows, reconstructed text, metrics and a review summary. Reuse the provider sequentially. Pass a news.checks.Thresholds instance to change the default character ratio range (0.4–2.5), exact word-copy minimum (4 words), or repeated n-gram threshold (3 occurrences of a bigram). Adjacent repeated phrases of 2–5 words also trigger review.

Review number_missing, number_added and percentage_changed against the source. Checks compare digit counts by value, allowing common grouping, decimal, clock and percentage formats. They cannot verify units, number words, currency scale, names or meaning. Subdivision and repetition signals are advisory. Missing, empty or duplicate results and incomplete generation require investigation. A complete draft still needs bilingual review.

## Multilingual drafts · M2

~~~bash
HF_HUB_OFFLINE=1 python -m news.cli translate --input examples/story.txt \
  --targets swh som luo kam dug --kamba-route both --offline --output runs/m2/example.jsonl
~~~

Use `--kamba-route direct` for English-to-Kamba and `--kamba-route pivot` for Kamba through a draft Swahili intermediate. Without an override, the configured route applies. `both` writes a distinct result for each Kamba route. A Kamba-only request can generate its own Swahili intermediate.

Multilingual output is JSONL. Find each route's status in its `target` record and follow `run_id` to its `leg` record for draft text, timings and review flags. The `segment` records contain the individual translations and failure details. Pivot-based Kamba also records the upstream run and draft revision. Exit code 4 means at least one model route failed, was incomplete or was blocked. Other completed drafts remain in the JSONL.

Duruma returns `needs_human_translation`. A Duruma-only request requires no model. When the batch also generates Swahili successfully, the Duruma record links that draft for editorial review before human translation. See the [M2 report](reports/milestone_02_multilingual_drafts.md) for verification and pending real inference.

## Offline English to Swahili risk checks · M1.4B

Use the two existing private M1.4A archives from the project root with the activated environment.

```bash
p=runs/m14a-f0b6faa1d5f24aa29e1f24feefb75620
r=runs/m14a-adb2da3bf4ad417395c3dd3492f7dab1
python -m scripts.semantic_archive "$p" "$r"
diagnose() {
  python -m scripts.run_semantic_diagnostics --input "$p/predictions.jsonl" --replica "$r" --rules configs/semantic_checks/swh_dev_v1.json
}
diagnose
```

Each call creates a new local runs/m14b-* folder. No translation model is required. Keep the annotation template separate from diagnostic evidence and mappings. Unflagged translations still need review. See the [annotation guide](docs/semantic_review.md), [evidence and reproduction commands](reports/milestone_01_04b_semantic_diagnostics.md) and [milestone tracker](docs/milestone_tracker.md).

## M1 baseline and document assessment

Greedy remains the default and historical control. For a separately authorized future Swahili translation, the optional translate argument `--decoding-profile beam_5` selects the provisional quality research profile. See [profile roles](configs/decoding_profiles.json) and [generation definitions](configs/decoding_experiments.json). The model characteristics and limits remain fixed. JSONL and metrics include the selected profile and fingerprint. No translation output cache is used.

The following offline commands consume existing private development archives and do not translate.

```bash
python -m news.cli translate --help
python -m scripts.run_baseline_selection --document-reviews data/reviews/m14c2/document_review_completed_v1.csv
python -m scripts.compare_regressions runs/m14a-adb2da3bf4ad417395c3dd3492f7dab1/predictions.jsonl --profile greedy_baseline
```

Use a copy of the private document sheet for returns. Leave uncertain rows explicit and preserve internal paragraph breaks. Omission of the argument or a blank template leaves document evaluation pending. Do not share coordinator artifacts with independent reviewers. See the [engineering summary](reports/milestone_01_translation_baseline_summary.md) and [decision report](reports/milestone_01_04c3_baseline_selection.md) for scope, regression schema, provenance and limitations.

## Work with Codex

Read AGENTS.md and docs/Kenyan_News_Codex_Roadmap.md. The roadmap lists future commands. Keep the offline plan usable without installing a model. Record verified dependencies in pyproject.toml under optional extras when adding each feature.

## Project layout

- news/ holds importable Python code. Run commands at the project root.
- configs/routes.json holds the proposed language graph independent of model-specific tags.
- examples/ contains fictional input safe to commit.
- tests/ contains offline regression checks.
- data/ separates private inputs, training material and evaluation references.
- runs/ holds generated predictions, model artefacts and timing logs locally.
- reports/ holds reviewed summaries only. Start from milestone-template.md.
- docs/ holds the roadmap. Treat docs as documentation, not executable commands.

## Grow as needed

M1 adds news/translate.py, news/segment.py and news/providers/nllb.py. M2 uses the shared plan and adds provider capability checks. M3–M4 add news/evaluation/ and reference schemas. M6 adds training/ for experiments only. M7 adds news/api.py and news/worker.py. M9 adds news/audio/. Keep one translation service shared between CLI and API.

If this is a new standalone directory, run git init, then git status --short --untracked-files=all and review the list before committing. If you already have a repository, copy the files into it and reconcile existing instructions before use.
