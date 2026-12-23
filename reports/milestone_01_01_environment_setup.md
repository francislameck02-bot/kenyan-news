# Milestone 1.1 · CPU environment · 21 December 2026

## Scope and changes

Reviewed AGENTS.md, README.md, pyproject.toml, roadmap, M0 report and tracked layout. HEAD f67cb4121540b217442404ed9511622a2adcad7f. The only pre-existing untracked file was the M0 report. Kept it unchanged. Updated README.md and pyproject.toml, added configs/cpu-win-py312.txt and this report. No application, route or test changes. No model, tokenizer files or datasets downloaded. No inference or language quality results.

## Environment and corrective actions

M0 findings reproduced. Python launcher reported only 3.12.10 AMD64. Direct .venv Python used this checkout and contained only pip 26.3.1. Both pyvenv.cfg creation command and Bash activation embedded the prior Documents/kenyan-news path without multilingual. Sourcing selected that old path. This is consistent with copying or moving a venv. Editing Bash alone would leave other generated launchers suspect.

After checking paths and Git ignore coverage, moved the complete original directory to ignored runs/venv-before-m11/ and retained it. To recover, deactivate, move the new environment aside and move the backup back to .venv. That restores the original stale paths too. Recreated at the final location using py -3.12. Activation and direct invocation now use ~/Documents/multilingual/kenyan-news/.venv/Scripts/python.exe, sys.prefix is the enclosing .venv and sys.base_prefix is %LOCALAPPDATA%/Programs/Python/Python312. Bundled pip 25.0.1 upgraded locally to 26.3.1.

## Compatibility decisions

- Followed [PyTorch Windows CPU guidance](https://pytorch.org/get-started/locally/). Used the official cp312 win_amd64 +cpu wheel alone from the CPU index, with PyPI resolving dependencies separately. The extra pins the build. Base dependencies remain empty.
- [Transformers NLLB documentation](https://huggingface.co/docs/transformers/model_doc/nllb) and [model card](https://huggingface.co/facebook/nllb-200-distilled-600M) support direct Auto classes. Avoid the removed v5 translation pipeline. [Checkpoint config](https://huggingface.co/facebook/nllb-200-distilled-600M/blob/main/config.json) declares M2M100ForConditionalGeneration. The [file listing](https://huggingface.co/facebook/nllb-200-distilled-600M/tree/main) shows tokenizer.json and pytorch_model.bin. Prefer verified safetensors if available at the chosen revision. Otherwise use a trusted pinned revision with weights-only loading, remote code disabled and current torch above the 2.6 minimum for restricted binary loading. Safetensors installation does not change the checkpoint format.
- [SentencePiece](https://github.com/google/sentencepiece) supports the tokenizer assets. Start with AutoTokenizer and the serialized tokenizer. No direct protobuf dependency for that path. Recheck if conversion is needed. Pydantic validation and Accelerate device dispatch are unnecessary for this single CPU check. psutil measures memory. Hub and Safetensors are part of the Transformers stack.

Typer 0.29.5 requires Pydantic 2.14.4 (installed transitively). Neither protobuf nor accelerate was installed. No excluded libraries were needed.

## Runtime and regression results

**READY WITH LIMITATIONS**. Installed torch 2.16.0+cpu, transformers 5.27.1, sentencepiece 0.2.3, safetensors 0.8.0, huggingface-hub 2.8.0 and psutil 7.2.2. Full resolved runtime in [pip constraints](../configs/cpu-win-py312.txt). pip check passed. Offline constrained dry run passed against installed packages. Clean-room reinstall was not repeated. See [README](../README.md) for recreation.

All six imports passed offline. NllbTokenizerFast resolved to NllbTokenizer. AutoTokenizer and AutoModelForSeq2SeqLM imported and M2M100Config mapped to M2M100ForConditionalGeneration. CPU dot product returned 5. CUDA build version None and availability false. No tokenizer or checkpoint was instantiated. No inference timing measured.

CLI import left all six libraries unloaded. Three offline tests passed in 0.002 s. Example plan_only returned eng → swh once, eng → som, eng → luo, swh → kam and swh → dug (human_required). No translations produced.

## Hardware, limitations and next action

M0 Intel i5-10310U and 15.78 GiB visible RAM. Current count 4 physical cores and 8 logical processors. Torch reported 4 intra-op and 4 inter-op threads. Available memory fell from M0's 4.12 GiB to 3.34 GiB before setup, 3.08 GiB with imports and 3.31 GiB after exit. These are snapshots, not peak measurements.

For M1.2 first free memory. The listed 2.46 GB file alone is about 2.29 GiB. Loading overhead and decoding buffers may cause paging. Aim for about 6 GiB available as a conservative planning target, not a measured minimum. Watch psutil available RAM and process RSS before and after each load. Stop on heavy paging. Start with one worker, one shared CPU FP32 model, four intra-op threads, one inter-op thread set before parallel work, eval() and torch.inference_mode(), batch one. Load the tokenizer first at the same pinned revision, check eng_Latn and swh_Latn IDs and force the intended target. Use short sentences within 512 tokens including specials. Reject truncation. Reuse the [Hub cache](https://huggingface.co/docs/huggingface_hub/guides/manage-cache) outside Git. No quantization or conversion recommended before a measured baseline.

## Commands and evidence

PowerShell inspection used Get-Content for the required files and .venv/pyvenv.cfg, Select-String VIRTUAL_ENV= .venv/Scripts/activate, git ls-files and git status --short. Checked download and installation progress with Get-ChildItem and Get-Process. Verified the original and backup paths before the move. Git Bash blocks ran at the repository root with set -e via Git for Windows bash.exe -s.

```powershell
Get-CimInstance Win32_OperatingSystem | Format-List FreePhysicalMemory
Get-Item .venv,runs | Format-List FullName,Attributes
```

```bash
py -0p
python -V
source .venv/Scripts/activate
which python
.venv/Scripts/python.exe -c 'import sys,platform; print(sys.executable,sys.prefix,sys.base_prefix,platform.machine())'
.venv/Scripts/python.exe -m pip list --disable-pip-version-check
git rev-parse HEAD
git check-ignore runs/venv-before-m11/
.venv/Scripts/python.exe -m pip index versions torch --index-url https://download.pytorch.org/whl/cpu --disable-pip-version-check
```

```powershell
Move-Item -LiteralPath .venv -Destination runs/venv-before-m11
Get-Content runs/venv-before-m11/pyvenv.cfg
```

After the CPU install started, added the translation extra before resolving the remaining packages. Run the following in order for the audit sequence only. Use README for a fresh install.

```bash
py -3.12 -m venv .venv
source .venv/Scripts/activate
which python
python -c 'import sys,pathlib; print(sys.executable,sys.prefix,sys.base_prefix); assert sys.version_info[:3]==(3,12,10) and pathlib.Path(sys.prefix).samefile(".venv")'
.venv/Scripts/python.exe -m pip --version
.venv/Scripts/python.exe -m pip install --index-url https://pypi.org/simple pip==26.3.1
.venv/Scripts/python.exe -m pip index versions transformers | cut -c1-190
.venv/Scripts/python.exe -m pip install --no-deps --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.16.0+cpu

source .venv/Scripts/activate
until test -f .venv/Lib/site-packages/torch-2.16.0+cpu.dist-info/INSTALLER; do sleep 3; done
.venv/Scripts/python.exe -m pip install --index-url https://pypi.org/simple --only-binary=:all: -e '.[translation]' --progress-bar off

source .venv/Scripts/activate
.venv/Scripts/python.exe -m pip --version
python -m pip check
python -m pip show pydantic | grep -E 'Version|Required-by'
python -m pip freeze --exclude-editable | tr -d '\r' > configs/cpu-win-py312.txt
cat configs/cpu-win-py312.txt
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
HF_HUB_OFFLINE=1 python - <<'PY'
import sys, pathlib, site, news.cli
print(sys.executable,sys.prefix,sys.base_prefix,site.ENABLE_USER_SITE)
assert pathlib.Path(sys.prefix).samefile(".venv") and not site.ENABLE_USER_SITE
assert not set(sys.modules).intersection({"torch","transformers","sentencepiece","huggingface_hub","safetensors","psutil"})
print("CLI lightweight")
import torch, transformers, sentencepiece, psutil, safetensors, huggingface_hub
print(torch.__version__,transformers.__version__,sentencepiece.__version__,psutil.__version__,safetensors.__version__,huggingface_hub.__version__)
print(torch.version.cuda,torch.cuda.is_available(),torch.get_num_threads(),torch.get_num_interop_threads(),psutil.cpu_count(),psutil.cpu_count(logical=False))
assert torch.version.cuda is None and not torch.cuda.is_available()
with torch.inference_mode():
    x=torch.tensor([1.,2.],device="cpu")
    assert x.dot(x).item()==5
print("CPU dot=5",psutil.virtual_memory().available)
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM,NllbTokenizer,M2M100Config,M2M100ForConditionalGeneration
print(AutoTokenizer,NllbTokenizer,getattr(transformers,"NllbTokenizerFast",None),AutoModelForSeq2SeqLM)
assert AutoModelForSeq2SeqLM._model_mapping[M2M100Config] is M2M100ForConditionalGeneration
print("M2M100 OK",psutil.virtual_memory().available)
PY
git status --short

source .venv/Scripts/activate
.venv/Scripts/python.exe -m pip install --dry-run --no-index -c configs/cpu-win-py312.txt 'kenyan-news-translation[translation]==0.1.0' -q
python -c 'import psutil; print(psutil.virtual_memory().available/2**30)'
git diff --check
```
