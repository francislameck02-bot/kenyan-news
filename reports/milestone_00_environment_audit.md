# Milestone 0 · Environment audit · 21 December 2026

**READY WITH LIMITATIONS** for offline development. The local interpreter works and the planner passes its tests. Normal activation selects a different checkout. Python 3.11 was not detected and available RAM leaves little room for inference. Real translation remains unverified.

## Scope and changes

Only this report was added. Preserved the existing environment and working code. No installations, model or dataset downloads, inference, training, API, speech work, commits or pushes. No model revision, reference data, scores or approvals apply.

## Environment and virtual environment

- Windows 11 Pro 10.0.22631, AMD64. Git 2.56.1.windows.2. Git Bash launched by absolute path from PowerShell. VS Code interpreter selection was not inspected.
- The Windows launcher listed only CPython 3.12.10. PATH resolved Python under `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` followed by a WindowsApps alias. The initial shell was outside the project environment. Base package inventory contained only pip 25.0.1 under that installation’s Lib\site-packages. Unregistered installations cannot be ruled out.
- Existing Python 3.12.10 satisfies pyproject.toml (>=3.11). The activation script embeds `~/Documents/kenyan-news/.venv`, omitting the current parent directory `multilingual`. Activation alone selected that other environment.
- After the shell-local correction below, sys.executable was `~/Documents/multilingual/kenyan-news/.venv/Scripts/python.exe`. sys.prefix matched this checkout’s .venv, base_prefix pointed to Python312, user site was disabled and include-system-site-packages was false. The entire local package list was pip 26.3.1 in .venv/Lib/site-packages. pip check found no broken requirements. Standard python -m pip installs target this environment by default. No installation was attempted.

Use this sequence from the root in Git Bash until activation is repaired. Select this checkout’s .venv/Scripts/python.exe in VS Code. Avoid bare pip and explicit user or target overrides.

```bash
source .venv/Scripts/activate
export VIRTUAL_ENV="$PWD/.venv"
export PATH="$VIRTUAL_ENV/Scripts:$PATH"
python -m pip --version
```

## Hardware inventory and model feasibility

Windows reported an Intel Core i5-10310U @ 1.70 GHz, 8 logical processors, 15.78 GiB visible RAM (16,545,128 KiB) and 4.12 GiB free (4,324,508 KiB) at sampling. C: had 132,051,234,816 bytes free (123.0 GiB). Only Intel UHD Graphics appeared, driver 31.0.101.2140. No nvidia-smi on PATH or NVIDIA device reported. NVIDIA driver and CUDA compatibility could not be established. Plan for CPU only. Intel acceleration was untested.

Estimated weight storage uses nominal parameter count × bytes per parameter. Runtime also needs Python, libraries, loading buffers, activations and decoder caches. Half precision is a size comparison only.

| NLLB model | FP32 GiB | FP16 GiB | CPU assessment at sampled free RAM |
|---|---:|---:|---|
| distilled 600M | 2.24 | 1.12 | Plausible short single-segment trial after freeing memory. Paging possible. |
| 1.3B | 4.84 | 2.42 | FP32 weights alone exceed free RAM. Defer until more memory is available. |

- Start with one CPU worker, batch one and short segments. Measure peak memory, paging, cold loading and warm latency before increasing concurrency. No throughput or quality benchmark exists here.
- C: has room for an initial Hugging Face cache if used. Budget roughly 15–25 GiB for both models, temporary copies and revisions. Actual formats and cache location were not measured. Keep the cache outside Git and monitor duplication.
- LoRA still needs the base model and training activations. Local CPU training looks impractical at current headroom. Reassess on a measured GPU host after baseline evaluation.
- Future speech work should start with sequential small-model trials and separate private recording storage. Mono 16 kHz 16-bit PCM needs about 115 MB/hour before copies. Real-time performance and five-language coverage remain unknown.

## Repository assessment

At Git HEAD `f67cb4121540b217442404ed9511622a2adcad7f` the tree was clean with 14 tracked files. Data revision for the fictional example was Git blob `c3f2a7f9740f557e4aeed18b5c1e467ec9c4d164`. Routes and tests use the same HEAD. No private corpus was examined.

- Flat news/ contains __init__.py, cli.py and routes.py. The CLI imports .routes, reads UTF-8 with optional BOM, rejects blank scripts and supports only plan. Tests import news.routes from the checkout. The planner validates route endpoints and cycles, deduplicates requests and edges, and marks dug manually. No provider capabilities or output checks exist yet.
- Keep the flat layout despite the roadmap’s suggested src/news/. Version 0.1.0 uses setuptools>=68 for builds with no runtime dependencies. Builds were untested. Explicit packages = ["news"] would omit future subpackages. configs/routes.json is relative to the working directory and outside the declared package. Keep root execution and address package discovery and config distribution before shipping a wheel. No lockfile yet.
- data/README.md separates raw, training, gold/dev, gold/validation, gold/test and manifests by convention. No tracked splits or leakage checks establish actual separation. Keep pilot stories in development and enforce event and near-duplicate separation before evaluation. runs/ stores local outputs. No training experiments in application code. Keep future training/ separate.
- Ignore rules cover .venv, .env variants except .env.example, data and runs contents except their READMEs, models/, common weights, WAV/MP3 and databases. Probes found root a.bin, a.pth and token.json unprotected. Extend patterns before handling these files, keep credentials outside the tree and inspect staged files. Ignore rules cannot certify absence of secrets.

## Results by language and route

Three unittest cases passed in 0.003 s covering direct paths, hidden shared pivot with duplicate requests, and rejection of empty, unknown and mixed invalid requests. Five-target example returned plan_only, exit 0. Exactly five ordered edges appeared.

| Output | Planned edge | Mode |
|---|---|---|
| Swahili | eng → swh once, shared | model_candidate |
| Kamba | swh → kam | model_candidate |
| Somali | eng → som | model_candidate |
| Dholuo | eng → luo | model_candidate |
| Duruma | swh → dug | human_required |

Unknown xyz returned exit 2 and listed the five valid choices. Duruma has no native NLLB target. Retain human translation from approved Swahili with English fact checking until a provider is verified. No text was translated.

## Recommended M1 dependencies

Keep the planner dependency-free. For an optional translation extra use CPU [PyTorch](https://pypi.org/project/torch/) and [Transformers](https://pypi.org/project/transformers/) for direct seq2seq loading. Add [SentencePiece](https://pypi.org/project/sentencepiece/) only if the chosen tokenizer path requires it. PyPI lists CPython 3.12 Windows AMD64 wheels for torch and SentencePiece. Transformers requires Python >=3.11 in the metadata checked.

Let Transformers resolve [Safetensors](https://pypi.org/project/safetensors/) and [Hugging Face Hub](https://pypi.org/project/huggingface-hub/) unless directly importing their APIs. Prefer safe weights when available. Defer [Pydantic](https://pypi.org/project/pydantic/) until schema validation warrants it. These three list Python >=3.10. Metadata supports the detected Python version. Dependency resolution, native library loading and model compatibility remain untested. Record verified versions in pyproject.toml and lock after a real smoke test.

## Limitations, decisions and next action

First resolve the stale activation path. For strict 3.11 reproducibility, install 64-bit Python 3.11 with the Windows launcher and create a fresh environment at the final path once the existing one is safely preserved. Do not overlay it. Until then use the verified shell override for offline work. Before M1 inference, free RAM and remeasure, verify checkpoint terms and revision, and test the smallest CPU baseline. No M1 work started.

## Commands and evidence

PowerShell from the repository root, with Git Bash invoked as shown. Private attachment path redacted. Commands grouped by invocation. Public metadata checks used browser reads of the six linked PyPI pages and searches within them for Windows wheel tags or Python requirements. Report written via apply_patch.

**1** Read M0 scope. Clean status, 14 files, bash absent from PowerShell PATH, .venv present.

```powershell
Get-Content -Raw '<private attachment>\Pasted text.txt'; git status --short; git ls-files | Select-Object -First 60; Get-Command bash; Test-Path .venv
```

**2** Read required guidance and configuration. Git Bash exists and pyvenv.cfg records the previous path.

```powershell
Get-Content -Encoding UTF8 AGENTS.md,README.md,docs/Kenyan_News_Codex_Roadmap.md,pyproject.toml,configs/routes.json; (Get-Command git).Source; Test-Path 'C:\Program Files\Git\bin\bash.exe'; Get-Content .venv/pyvenv.cfg
```

**3** Reviewed modules, tests, ignore rules and template. Sandbox denied CIM, disk counters were unusable and base Python inaccessible. Git version, HEAD and stale activation path obtained.

```powershell
Get-Content news/*.py,tests/*.py,.gitignore,data/README.md,runs/README.md,reports/milestone-template.md; Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,TotalVisibleMemorySize,FreePhysicalMemory; Get-CimInstance Win32_Processor | Format-List Name,NumberOfLogicalProcessors; Get-CimInstance Win32_VideoController | Format-List Name,DriverVersion; Get-PSDrive C | Format-List Free,Used; Get-Command nvidia-smi -ErrorAction SilentlyContinue; Select-String VIRTUAL_ENV= .venv/Scripts/activate; & 'C:\Program Files\Git\bin\bash.exe' -c 'git --version; git rev-parse HEAD; py -0p; which -a python; python -V; python -m pip --version; source .venv/Scripts/activate; which python; python -V; .venv/Scripts/python.exe -V'
```

**4** Outside sandbox, hardware and Python checks succeeded as detailed above.

```powershell
Get-CimInstance Win32_OperatingSystem | Format-List Caption,Version,TotalVisibleMemorySize,FreePhysicalMemory; Get-CimInstance Win32_Processor | Format-List Name,NumberOfLogicalProcessors; Get-CimInstance Win32_VideoController | Format-List Name,DriverVersion; Get-PSDrive C | Format-List Free,Used; if(Get-Command nvidia-smi -ErrorAction SilentlyContinue){nvidia-smi | Select-Object -First 4}; & 'C:\Program Files\Git\bin\bash.exe' -c 'py -0p; which -a python; python -V; python -m pip --version; source .venv/Scripts/activate; which python; python -V; .venv/Scripts/python.exe -V'
```

**5** Base inventory succeeded. Nested quoting caused SyntaxError at import. Discarded this attempt for test evidence.

```powershell
& 'C:\Program Files\Git\bin\bash.exe' -c 'python -m pip list --disable-pip-version-check; source .venv/Scripts/activate; export VIRTUAL_ENV="$PWD/.venv"; export PATH="$VIRTUAL_ENV/Scripts:$PATH"; python -c "import sys,site,platform,sysconfig,news.routes,pathlib; print(sys.executable,sys.prefix,sys.base_prefix,site.ENABLE_USER_SITE,platform.machine(),sysconfig.get_path(\"purelib\"),news.routes.__file__); assert pathlib.Path(sys.prefix).samefile(\".venv\")"; python -m pip --version; python -m pip list --disable-pip-version-check; python -m pip check; python -m unittest discover -s tests -v; python -m news.cli plan --input examples/story.txt --targets kam som luo dug swh; echo plan=$?; python -m news.cli plan --input examples/story.txt --targets xyz; echo invalid=$?; git hash-object examples/story.txt; git check-ignore -v .env .venv/ data/training/a data/gold/test/a runs/a models/a a.safetensors a.bin a.pth token.json; git status --short'
```

**6** Standard input preserved quoting. Verified interpreter, imports, packages, tests, CLI statuses, example hash, ignore matches and clean status.

```powershell
@'
python -m pip list --disable-pip-version-check; source .venv/Scripts/activate; export VIRTUAL_ENV="$PWD/.venv"; export PATH="$VIRTUAL_ENV/Scripts:$PATH"; echo "import sys,site,platform,sysconfig,news.routes,pathlib; print(sys.executable,sys.prefix,sys.base_prefix,site.ENABLE_USER_SITE,platform.machine(),site.getsitepackages(),news.routes.__file__)" | python; python -m pip --version; python -m pip list --disable-pip-version-check; python -m pip check; python -m unittest discover -s tests -v; python -m news.cli plan --input examples/story.txt --targets kam som luo dug swh; echo plan=$?; python -m news.cli plan --input examples/story.txt --targets xyz; echo invalid=$?; git hash-object examples/story.txt; git check-ignore -v .env .venv/ data/training/a data/gold/test/a runs/a models/a a.safetensors a.bin a.pth token.json; git status --short
'@ | & 'C:\Program Files\Git\bin\bash.exe' -s
```

**7** Final status and report heading check for the sole new report.

```powershell
git status --short --untracked-files=all; Get-Content -Encoding UTF8 reports/milestone_00_environment_audit.md | Select-String '^#'
```
