"""Read-only cross-check of M1.4A development archives."""
import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def archive(folder: Path):
    manifest = read(folder / "experiment_manifest.json")
    settings = read(folder / "decoding_configs.json")
    env = read(folder / "environment.json")
    dev = Path("configs/decoding_dev_v1.json")
    specs = read(Path("configs/decoding_experiments.json"))
    examples = {x["example_id"]: x for x in manifest["examples"]}
    require(len(examples) == len(set(x["source"] for x in examples.values())) == 15
            and manifest["examples"] == read(dev)
            and manifest["checksum"] == sha256(dev.read_text(encoding="utf8").encode()).hexdigest(),
            "Development input mismatch")
    require(settings.keys() == specs.keys() and len(settings) == 6, "Configuration set")
    for name, spec in specs.items():
        for k, v in dict(spec, max_new_tokens=256, do_sample=False, forced_bos_token_id=256168).items():
            require(settings[name][k] == v, (name, k))
    path = folder / "predictions.jsonl"
    rows = list(map(json.loads, path.read_text(encoding="utf8").splitlines()))
    keys = [(r["example_id"], r["configuration"]) for r in rows]
    require(list(map(list, keys)) == manifest["sequence"] and len(rows) == 90
            and set(keys) == {(i, c) for i in examples for c in settings}, "Incomplete grid")
    groups = defaultdict(list)
    sessions = {s["session_id"]: 0 for s in env["sessions"]}
    for r in rows:
        i = r["example_id"]
        require(r["source"] == examples[i]["source"] and
                sha256(r["source"].encode()).hexdigest() == examples[i]["sha256"]
                and r["run_id"] == folder.name and r["fingerprint"] == manifest["fingerprint"]
                and r["status"] == "complete" and not (r["error"] or r["truncated"] or r["empty"])
                and r["text"].strip() and min(r["source_tokens"], r["generated_tokens"]) > 0, i)
        groups[i, r["text"]].append(r["configuration"])
        sessions[r["session_id"]] += 1
    require([r["session_id"] for r in rows] == list(Counter(sessions).elements()), "Session order")
    mapping = read(folder / "review_mapping.json")
    with (folder / "blind_human_review.csv").open(encoding="utf-8-sig", newline="") as f:
        sheet = list(csv.DictReader(f))
    ids = {}
    for review in sheet:
        key = review["source_example_id"], review["swahili"]
        rid = review["review_id"]
        require(rid and key in groups and review["english"] == examples[key[0]]["source"]
                and mapping[rid] == dict(example_id=key[0], configurations=groups[key]), "Review mismatch")
        ids[key] = rid
    require(len(sheet) == len(ids) == len(groups) and set(ids.values()) == mapping.keys()
            and len(mapping) == len(groups), "Review coverage")
    meta = dict(run=folder.name, sessions=sessions, input_sha256=checksum(path),
                configuration_sha256=checksum(folder / "decoding_configs.json"),
                development_sha256=manifest["checksum"], fingerprint=manifest["fingerprint"],
                pairs=len(ids), records=len(rows), model=env["model"], revision=env["revision"])
    return rows, ids, examples, meta


def reconcile(primary, replica):
    rows, ids, examples, meta = archive(primary)
    other, _, _, verification = archive(replica)
    require(primary.resolve() != replica.resolve(), "Same archive")
    for filename in ("environment.json", "decoding_configs.json"):
        a, b = [read(folder / filename) for folder in (primary, replica)]
        for data in (a, b):
            data.pop("sessions", None)
        require(a == b, filename)
    def canonical(records):
        return {(r["example_id"], r["configuration"]):
                (r["source"], r["text"], r["source_tokens"], r["generated_tokens"]) for r in records}
    require(canonical(rows) == canonical(other), "Source, output or token mismatch")
    return rows, ids, examples, dict(primary=meta, replica=verification, exact_matches=len(rows))


if __name__ == "__main__":
    import sys
    print(json.dumps(reconcile(*map(Path, sys.argv[1:]))[-1], indent=2))
