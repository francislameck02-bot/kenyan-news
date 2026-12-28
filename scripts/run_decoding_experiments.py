"""M1.4A. Run from the repository root with python -m scripts.run_decoding_experiments."""
import argparse
import copy
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import threading
import time
from pathlib import Path
from uuid import uuid4

from news.providers.nllb import MODEL, REVISION, NllbProvider
from news.segment import sentences
from scripts.smoke_test_nllb import EXAMPLES

BASE = "greedy_baseline"
OLD = Path("runs/m12-20261221T172541717862Z")
STORY = Path("runs/m13/verified.jsonl")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate configuration key")
    return dict(pairs)


def validate(configs):
    for name, cfg in configs.items():
        if not name or set(cfg) != {"num_beams", "repetition_penalty", "no_repeat_ngram_size"}:
            raise ValueError("Invalid decoding configuration")
        for key, low, high in (("num_beams", 1, 5), ("no_repeat_ngram_size", 0, 256)):
            if type(cfg[key]) is not int or not low <= cfg[key] <= high:
                raise ValueError(key)
        p = cfg["repetition_penalty"]
        if type(p) not in (int, float) or not math.isfinite(p) or p <= 0:
            raise ValueError("repetition_penalty")
    if configs.get(BASE) != dict(num_beams=1, repetition_penalty=1., no_repeat_ngram_size=0):
        raise ValueError("Greedy baseline required")


def verify_sources(records, provider):
    text = Path("examples/news_story.txt").read_bytes().decode("utf-8-sig")
    spans = list(sentences(text))
    previous = lines(OLD / "results.jsonl")
    document = lines(STORY)
    meta = read(OLD / "metrics.json")
    if (meta["model"], meta["revision"], meta["generation"]) != (MODEL, REVISION, provider.generation):
        raise ValueError("M1.2 settings mismatch")
    if read(STORY.with_suffix(".metrics.json"))["generation"] != provider.generation:
        raise ValueError("M1.3 settings mismatch")
    if len(records) != 15 or len({s["example_id"] for s in records}) != 15:
        raise ValueError("Expected 15 unique examples")
    expected = {}
    for s, original, row in zip(records, EXAMPLES + [text[t.start:t.end] for t in spans],
                                previous + document, strict=True):
        if s["source"] != original or digest(original) != s["sha256"]:
            raise ValueError("Source changed")
        if "source_text" in row:
            if (row["model_id"], row["model_revision"], row["segment_id"], row["paragraph_id"],
                    row["source_revision"]) != (MODEL, REVISION, s["segment_id"], s["paragraph_id"], digest(text)):
                raise ValueError("Document mismatch")
            values = row["source_text"], row["translated_text"], row["source_token_count"], row["generated_token_count"]
        else:
            values = row["source"], row["text"], row["source_tokens"], row["generated_tokens"]
        if original != values[0]:
            raise ValueError("Previous prediction source changed")
        expected[s["example_id"]] = values[1:]
    return expected


def schedule(records, configs):
    others = [key for key in configs if key != BASE]
    for s in records:
        yield s, BASE
    for i, s in enumerate(records):
        shift = i % len(others) if others else 0
        for name in others[shift:] + others[:shift]:
            yield s, name


def resume(rows, order, fingerprint, expected):
    if len(rows) > len(order):
        raise ValueError("Extra rows")
    for row, (s, name) in zip(rows, order):
        key = s["example_id"]
        if (row["fingerprint"], row["example_id"], row["configuration"]) != (fingerprint, key, name):
            raise ValueError("Incompatible or duplicated record")
        if name == BASE and (row["status"] != "complete" or
                (row["text"], row["source_tokens"], row["generated_tokens"]) != expected[key]):
            raise ValueError(f"Baseline mismatch at {key}. Stop before alternatives.")
    return order[len(rows):]


def candidate(provider, cfg):
    # Share model/tokenizer, replace the call arguments rather than mutating them.
    view = copy.copy(provider)
    view.generation = {**provider.generation, **cfg}
    return view


class Monitor:
    def __init__(self, psutil):
        self.system = psutil
        self.process = psutil.Process()
        self.stop = threading.Event()
        self.current = None
        self.total = {}
        self.sample()

    def sample(self):
        rss = self.process.memory_info().rss
        available = self.system.virtual_memory().available
        for stats in (self.total, self.current):
            if stats is not None:
                stats["peak_rss"] = max(stats.get("peak_rss", 0), rss)
                stats["min_available"] = min(stats.get("min_available", available), available)

    def run(self):
        while not self.stop.wait(.1):
            self.sample()


def predict(view, source, monitor):
    monitor.current = {}
    monitor.sample()
    start = time.perf_counter()
    try:
        draft = view.translate(source)
        row = dict(vars(draft), status="truncated" if draft.truncated else "complete", error=None)
    except (RuntimeError, ValueError) as exc:
        row = dict(text="", source_tokens=view.count_tokens(source), generated_tokens=0,
                   truncated=False, status="failed", error=type(exc).__name__)
    row["latency_s"] = time.perf_counter() - start
    monitor.sample()
    row.update(monitor.current)
    monitor.current = None
    return row


def execute(folder, restarting):
    import psutil
    started = time.perf_counter()
    monitor = Monitor(psutil)
    available = monitor.total["min_available"]
    print(folder, "available bytes", available, flush=True)
    if available < 3 * 2**30:
        raise MemoryError("Free memory before starting")
    thread = threading.Thread(target=monitor.run, daemon=True)
    thread.start()
    session = dict(initial_available=available, session_id=uuid4().hex)
    env_path = folder / "environment.json"
    env = None
    try:
        provider = NllbProvider(local_only=True)
        path = Path("configs/decoding_dev_v1.json")
        records = read(path)
        expected = verify_sources(records, provider)
        configs = json.loads(Path("configs/decoding_experiments.json").read_text(encoding="utf-8"),
                             object_pairs_hook=unique)
        validate(configs)
        order = list(schedule(records, configs))
        import torch
        torch.set_num_interop_threads(1)
        provider.load()
        if (provider.tokenizer.convert_tokens_to_ids(provider.source), provider.target_id) != (256047, 256168):
            raise ValueError("Language mapping changed")
        session.update(provider.timings)
        settings = {}
        views = {}
        for name, config in configs.items():
            view = views[name] = candidate(provider, config)
            effective = copy.deepcopy(provider.model.generation_config)
            unused = effective.update(**view.generation, forced_bos_token_id=provider.target_id)
            if unused:
                raise ValueError(unused)
            effective.validate(strict=True)
            settings[name] = effective.to_dict()
        meta = dict(model=MODEL, revision=REVISION, source=provider.source, target=provider.target,
                    source_id=256047, target_id=provider.target_id, python=platform.python_version(),
                    system=platform.platform(), cpu=os.getenv("PROCESSOR_IDENTIFIER"),
                    cores=psutil.cpu_count(False), logical=psutil.cpu_count(), ram=psutil.virtual_memory().total,
                    device=str(provider.model.device), dtype=str(provider.model.dtype), batch_size=1,
                    threads=torch.get_num_threads(), interop=torch.get_num_interop_threads(),
                    versions={d.metadata["Name"]: d.version for d in importlib.metadata.distributions()})
        manifest = dict(version="development-v1", examples=records,
                        checksum=digest(path.read_text(encoding="utf-8")),
                        sequence=[[s["example_id"], n] for s, n in order])
        fingerprint = digest(json.dumps([folder.name, manifest, settings, meta, expected], sort_keys=True))
        manifest["fingerprint"] = fingerprint
        file = folder / "predictions.jsonl"
        if restarting:
            if (read(folder / "experiment_manifest.json") != manifest or
                    read(folder / "decoding_configs.json") != json.loads(json.dumps(settings))):
                raise ValueError("Incompatible run")
            rows = lines(file)
            env = read(env_path)
        else:
            save(folder / "experiment_manifest.json", manifest)
            save(folder / "decoding_configs.json", settings)
            rows = []
            file.touch(exist_ok=False)
            env = dict(meta, sessions=[])
        todo = resume(rows, order, fingerprint, expected)
        if not todo:
            return
        env["sessions"].append(session)
        save(env_path, env)
        start = time.perf_counter()
        provider.translate(records[0]["source"])
        session["warmup_s"] = time.perf_counter() - start
        print("Warm-up complete", session, flush=True)
        for s, name in todo:
            # Wait out temporary dips after paging in the checkpoint.
            deadline = time.perf_counter() + 90
            while psutil.virtual_memory().available < 768 * 2**20:
                if time.perf_counter() >= deadline:
                    raise MemoryError("Sustained low available RAM. Resume later.")
                time.sleep(2)
            key = s["example_id"]
            row = predict(views[name], s["source"], monitor)
            row.update(run_id=folder.name, fingerprint=fingerprint, session_id=session["session_id"],
                       example_id=key, source=s["source"], configuration=name,
                       differs_from_A=row["text"] != expected[key][0])
            rows.append(row)
            tmp = file.with_suffix(".tmp")
            tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            tmp.replace(file)
            resume(rows, order, fingerprint, expected)
            print(len(rows), key, name, row["status"], round(row["latency_s"], 2), flush=True)
            if row["min_available"] < 512 * 2**20:
                raise MemoryError("Memory pressure. Resume later.")
    finally:
        monitor.stop.set()
        thread.join()
        if env is not None:
            session.update(monitor.total, elapsed_s=time.perf_counter()-started)
            save(env_path, env)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", type=Path)
    args = parser.parse_args()
    folder = args.resume or Path("runs") / ("m14a-" + uuid4().hex)
    if not args.resume:
        folder.mkdir(parents=True)
    execute(folder, bool(args.resume))
    from scripts.decoding_results import export
    export(folder)


if __name__ == "__main__":
    main()
