"""Explicit development smoke run. Never use these examples as gold data."""
import argparse
import json
import logging
import threading
import warnings
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from news.providers.nllb import NllbProvider


class GenerationWarnings(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


EXAMPLES = [
    "The government has announced new measures to support small businesses.",
    "The Kwale County Government allocated KSh 250 million to improve healthcare services in Kinango.",
    "The inflation rate decreased from 5.2 percent to 4.8 percent in June.",
    "The Cabinet Secretary denied allegations that the project had been cancelled.",
    "Heavy rainfall is expected in Mombasa, Kilifi and Kwale counties over the next three days.",
]


def main():
    import psutil
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    start = perf_counter()
    process = psutil.Process()

    def memory():
        return dict(available=psutil.virtual_memory().available, rss=process.memory_info().rss)

    provider = NllbProvider(local_only=args.offline)
    folder = Path("runs") / datetime.now(timezone.utc).strftime("m12-%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    print(folder, flush=True)
    initial = memory()
    metrics = dict(model=provider.model_id, revision=provider.revision, initial=initial,
                   generation=provider.generation, timings=provider.timings,
                   peak_rss=initial["rss"], min_available=initial["available"])
    done = threading.Event()

    def sample():
        while not done.wait(0.1):
            current = memory()
            metrics["peak_rss"] = max(metrics["peak_rss"], current["rss"])
            metrics["min_available"] = min(metrics["min_available"], current["available"])

    monitor = threading.Thread(target=sample)
    monitor.start()
    failed = False
    try:
        import torch
        torch.set_num_interop_threads(1)
        provider.load_tokenizer()
        metrics["before_load"] = memory()
        print(metrics, flush=True)
        if metrics["before_load"]["available"] < 3 * 2**30:
            raise MemoryError("Less than 3 GiB available before loading. Free memory and retry.")
        provider.load()
        metrics["after_load"] = memory()
        metrics["checkpoint_bytes"] = (provider.directory / "pytorch_model.bin").stat().st_size
        metrics["device"] = str(provider.model.device)
        metrics["dtype"] = str(provider.model.dtype)
        print(metrics, flush=True)
        with (folder / "results.jsonl").open("x", encoding="utf-8") as stream:
            for number, source in enumerate(EXAMPLES, 1):
                row = dict(id=number, source=source, before=memory(), status="failed",
                           text=None, truncated=None)
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    logger = logging.getLogger("transformers")
                    capture = GenerationWarnings()
                    logger.addHandler(capture)
                    tick = perf_counter()
                    try:
                        draft = provider.translate(source)
                        row.update(asdict(draft))
                        row["tokens_per_s"] = draft.generated_tokens / draft.latency_s
                        row["status"] = "truncated" if draft.truncated else "complete"
                    except Exception as error:
                        row.update(error=str(error), latency_s=perf_counter() - tick)
                    finally:
                        logger.removeHandler(capture)
                    row["warnings"] = capture.messages + [str(w.message) for w in caught]
                failed |= row["status"] != "complete"
                row["after"] = memory()
                print(json.dumps(row, ensure_ascii=False), file=stream, flush=True)
                print(json.dumps(row), flush=True)
    finally:
        done.set()
        monitor.join()
        metrics["total_s"] = perf_counter() - start
        (folder / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        print(metrics)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
