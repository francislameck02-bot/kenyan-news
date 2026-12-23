# Codex instructions

Read docs/Kenyan_News_Codex_Roadmap.md before implementing a milestone. Current state includes route planning, English-to-Swahili document translation and decoding experiments. Start with M1 unless Edna requests another scope.

- Keep the flat news/ package. Run from the root. Use python -m unittest discover -s tests -v with the selected interpreter.
- Keep heavy dependencies optional. Never load a model on import. Separate offline tests from real inference. Report pending tests honestly.
- Use configs/routes.json as the proposed default graph. Map short codes to language tokens inside providers. Preserve English facts and paragraph order. Detect truncated or missing output.
- Do not fabricate gold references or approvals. Keep test stories out of prompts, examples, glossaries and training. Never publish private scripts, data, recordings, credentials or weights.
- Preserve the plan subcommand. Implement translate separately. Do not treat a plan or mock as a translation. Duruma has no native NLLB target.
- Use reports/milestone-template.md for evidence. Record commands, model and data revisions, results, limitations and next action.

## Project scope and environment

Deliver the full project through M10. Translation comes first. Completion includes reviewed narration, evaluation and reproducible setup for all five target languages. Document manual steps and unresolved gaps. Keep early benchmark samples separate from final acceptance.
Use Windows Git Bash, Python 3.12.10 and the local .venv. Activate with source .venv/Scripts/activate. Use python -m pip inside that environment. Record dependencies in pyproject.toml. Avoid Conda and global installs.
