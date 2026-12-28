# Milestone 1.2 · NLLB CPU inference · 21 December 2026

**READY WITH LIMITATIONS**. The official model produced five raw English-to-Swahili drafts. Completion checks establish a functioning inference path only. None of the translations has human approval.

## Scope and changes

Added news/providers/__init__.py and news/providers/nllb.py for lazy single-sentence inference, scripts/smoke_test_nllb.py for explicit measurements and tests/test_nllb_provider.py for independent doubles. Updated setuptools packages in pyproject.toml and setup, usage and troubleshooting in README.md. Preserved existing M0/M1.1 work. No dependency, route, CLI, dataset or document processing changes. Evidence is local under ignored runs/. No commits.

## Data, hardware and model revisions

Five user-supplied fictional development sentences in the smoke script. No frozen references or training use. No BLEU, chrF++ or accuracy estimates.

- [facebook/nllb-200-distilled-600M](https://huggingface.co/facebook/nllb-200-distilled-600M/tree/f8d333a098d19b4fd9a8b18f94170487ad3f821d) at f8d333a098d19b4fd9a8b18f94170487ad3f821d resolved from the official Hub API. Only pytorch_model.bin (2,460,457,927 bytes, 2.29 GiB) was listed for weights. No official Safetensors at this revision. Used restricted weights-only loading and disabled remote code. No other model. CC BY-NC 4.0 research baseline per [model card](https://huggingface.co/facebook/nllb-200-distilled-600M).
- [Transformers NLLB APIs](https://huggingface.co/docs/transformers/model_doc/nllb) worked with AutoTokenizer (NllbTokenizer from tokenizer.json) and AutoModelForSeq2SeqLM (M2M100ForConditionalGeneration). Actual round trips validated eng_Latn 256047 and swh_Latn 256168. Set source on initialization, force target via forced_bos_token_id. No legacy language dictionary. No separate SentencePiece model file needed.
- Windows x64, project .venv/Scripts/python.exe 3.12.10. Verified torch 2.16.0+cpu, transformers 5.27.1, sentencepiece 0.2.3, safetensors 0.8.0, huggingface-hub 2.8.0, psutil 7.2.2. Intel i5-10310U, 4 physical and 8 logical cores. Single CPU FP32 instance, 4 intra-op threads, 1 inter-op, eval, gradients disabled, inference_mode, batch 1, greedy beam 1, no sampling, max_new_tokens 256. Reject over 512 input tokens. Flag missing EOS or reaching the generation cap even with forced EOS.
- Preflight via psutil found 15.78 GiB total, 3.98 GiB available, 39.4 MiB process RSS and 120.26 GiB free on C:. Empty model cache. The 6 GiB target was advisory. Used separate download and load processes, checked available memory again and confirmed ZIP format eligible for installed Transformers' automatic torch mmap path. No system changes.
- Timed anonymous hf_hub_download calls against the pinned revision. Four config/metadata files and tokenizer.json took 11.19 s combined. First tokenizer initialization took 1.535 s before requesting weights. Checkpoint fetch took 1,024.73 s including Hub overhead. Windows warned of degraded cache symlink support and the Hub warned of anonymous rate limits. The single cached snapshot worked offline.

## Commands and evidence

From the root with Git Bash, after preflight, Hub staging and tokenizer validation. The README online command combines the same fetches and loading. No second weight download.

~~~bash
source .venv/Scripts/activate
python -m unittest discover -s tests -v
python -m news.cli plan --input examples/story.txt --targets swh som luo kam dug
python -c 'import sys,news.cli,news.providers.nllb; assert not {"torch","transformers"} & sys.modules.keys()'
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_PROGRESS_BARS=1 python -m scripts.smoke_test_nllb --offline
~~~

13/13 offline tests passed, including 10 provider doubles and 3 route regressions. CLI and provider imports stayed lightweight. plan_only scheduled eng → swh once, direct som and luo, swh → kam and swh → dug (human_required).

## Results by language and route

English → Swahili, first run runs/m12-20261221T172430672798Z and repeat runs/m12-20261221T172541717862Z. Each contains results.jsonl and metrics.json. The repeat added Transformers log capture alongside Python warnings. Both runs logged the same warning for every sentence, max_new_tokens 256 takes priority over max_length 200. First JSONL warnings arrays only captured Python warnings. Use the repeat for structured warnings. Both runs produced identical text. All rows complete, none flagged truncated.

| ID | English development input | Raw Swahili draft |
|---|---|---|
| 1 | The government has announced new measures to support small businesses. | Serikali imetangaza hatua mpya za kusaidia biashara ndogo ndogo. |
| 2 | The Kwale County Government allocated KSh 250 million to improve healthcare services in Kinango. | Serikali ya Kaunti ya Kwale ilitoa KSh milioni 250 ili kuboresha huduma za afya huko Kinango. |
| 3 | The inflation rate decreased from 5.2 percent to 4.8 percent in June. | Kiwango cha kiwango cha kuongezeka kwa kiwango cha juu kilipungua kutoka asilimia 5.2 hadi asilimia 4.8 mwezi Juni. |
| 4 | The Cabinet Secretary denied allegations that the project had been cancelled. | Katibu wa Baraza la Waziri alikataa madai kwamba mradi huo ulikataliwa. |
| 5 | Heavy rainfall is expected in Mombasa, Kilifi and Kwale counties over the next three days. | Mvua kubwa inatarajiwa katika mikoa ya Mombasa, Kilifi na Kwale katika siku tatu zijazo. |

| ID | Source tokens | New tokens | First run s | New tokens/s | RAM available after (GiB) | Repeat s |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 13 | 13 | 3.597 | 3.614 | 2.252 | 4.083 |
| 2 | 22 | 25 | 5.269 | 4.744 | 2.317 | 6.083 |
| 3 | 19 | 26 | 6.133 | 4.239 | 2.264 | 6.555 |
| 4 | 18 | 23 | 6.033 | 3.813 | 2.262 | 4.756 |
| 5 | 26 | 28 | 6.199 | 4.517 | 2.271 | 5.538 |

perf_counter measured tokenization, generation and decoding per sentence excluding initialization. Source counts include specials. New counts include forced target and EOS, excluding decoder start. Throughput divides these counts by sentence latency. First row is first generation, rows 2–5 reuse the same model. Total includes imports inside main, initialization, inference and result writes, excluding prior staging. psutil sampled available system memory and process RSS roughly every 100 ms plus stage snapshots. Observed extrema can miss short spikes and need not coincide.

| Measurement | First | Repeat |
|---|---:|---:|
| Cached tokenizer file lookup s | 0.011 | 0.009 |
| Tokenizer initialization s | 3.344 | 3.318 |
| Cached weight lookup s | 0.0013 | 0.0017 |
| Model initialization s | 9.119 | 8.970 |
| Total cached run s | 52.302 | 49.207 |
| Initial available GiB | 4.41 | 5.04 |
| Initial process RSS MiB | 18.18 | 18.44 |
| Before weight load available GiB | 3.86 | 4.67 |
| After load available GiB | 2.72 | 3.55 |
| After load RSS GiB | 1.50 | 1.50 |
| Peak observed RSS GiB | 2.82 | 2.82 |
| Minimum available GiB | 1.42 | 2.01 |

## Limitations, decisions and next action

These are development observations, not a performance benchmark or a quality evaluation. Example 2 retains the amount and names but ilitoa may imply disbursement instead of allocation. Example 3 retains the percentages yet repeats kiwango and obscures inflation. Example 4 renders cancellation as rejection and the office title needs review. Example 5 uses mikoa for counties. Retain raw drafts for bilingual review.

For M1.3 keep one sequential FP32 CPU worker, four threads, batch one and the pinned cache. Aim for 6 GiB free. Monitor memory through first generation as RSS rises beyond initial loading. Preserve sentence and paragraph IDs, flag missing or capped outputs and review numbers, official titles, administrative units and negation against English. Resolve the redundant generation length setting and compare with these drafts before changing defaults. Document translation and approval remain pending.
