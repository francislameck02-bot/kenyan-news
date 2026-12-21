# Kenyan News Translation

Start from the folder containing this README. The starter uses Python 3.11+ and its standard library. It plans routes offline. It does not load models, translate or call a remote service.

## Windows quick start with Git Bash

Use Python 3.11 from the repository root. Create the environment once, then activate it in each new terminal.

~~~bash
python -m venv .venv
source .venv/Scripts/activate
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets kam som luo dug swh
~~~

If several Python versions are installed, use py -3.11 -m venv .venv for creation. The starter needs no external dependencies. In VS Code select the .venv interpreter.

The example returns a JSON plan. Swahili is computed once in the plan and can be hidden from requested outputs. Duruma remains a manual translation step. All automatic steps are proposals pending actual inference. Targets are swh, som, luo, kam and dug. Source scripts must be UTF-8.

## Work with Codex

Read AGENTS.md and docs/Kenyan_News_Codex_Roadmap.md. The roadmap lists future commands. Only plan works in the starter. Ask Codex to implement M1 first. Keep the offline plan usable without installing a model. Record verified dependencies in pyproject.toml under optional extras when adding each feature.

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
