"""Profile an independent invocation of the unchanged document CLI, offline."""
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter


def main():
    folder = Path(sys.argv[1])
    path = folder / "profile.jsonl"
    times = Counter()
    start = perf_counter()
    from news import cli, translate
    from news.providers.nllb import NllbProvider

    times["application_imports"] = perf_counter()-start
    tick = perf_counter()
    import psutil
    times["psutil_import"] = perf_counter()-tick
    if psutil.virtual_memory().available < 3 * 2**30:
        raise MemoryError("Wait for available memory")
    tick = perf_counter()
    import torch
    times["torch_import"] = perf_counter()-tick
    tick = perf_counter()
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    times["auto_imports"] = perf_counter()-tick

    # Nonoverlapping operations only. Do not sum nested provider timing fields.
    def instrument(obj, attribute, label):
        original = getattr(obj, attribute)

        def timed(*args, **kwargs):
            if attribute == "load_tokenizer" and args[0].tokenizer is not None:
                return original(*args, **kwargs)
            t = perf_counter()
            result = original(*args, **kwargs)
            times[label] += perf_counter()-t
            return result

        setattr(obj, attribute, timed)

    instrument(NllbProvider, "_load_model", "model_stage")
    instrument(NllbProvider, "load_tokenizer", "tokenizer_calls")
    instrument(translate, "review", "integrity")
    instrument(translate, "audit", "integrity")
    # Instrument result encoding only after inference.
    import news.document_run as run
    measure = run.measure
    def measured(*args):
        t = perf_counter()
        result = measure(*args)
        times["measure_wall"] = perf_counter()-t
        instrument(cli.json, "dumps", "json_encode")
        return result

    run.measure = measured
    cli_start = perf_counter()
    code = cli.main(["translate", "--input", "examples/news_story.txt", "--targets",
                     "swh", "--offline", "--output", str(path)])
    wall = perf_counter()-start
    if code:
        raise SystemExit(code)
    metrics = json.loads(path.with_suffix(".metrics.json").read_text(encoding="utf-8"))
    # Ignore repeated tokenizer checks within fit and translation.
    times["segmentation"] = metrics["segmentation_s"]
    times["inference"] = metrics["inference_s"]
    measure_wall = times.pop("measure_wall")
    times["cli_io_and_setup"] = wall - (cli_start-start) - measure_wall - times["json_encode"]
    times["residual"] = wall - sum(times.values())
    results = dict(total_s=wall, seconds=times)
    print(results)
    path.with_suffix(".stages.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
