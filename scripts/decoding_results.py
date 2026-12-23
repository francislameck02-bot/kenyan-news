"""Descriptive statistics and deduplicated reviewer exports. No ML imports."""
import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from statistics import mean, median
from uuid import uuid4

from news.checks import numbers, review
from scripts.run_decoding_experiments import lines, read, save


def diagnose(row):
    source, text = row["source"], row["text"]
    words = re.findall(r"\w+", text.casefold())
    flags = review(source, text)
    if row["truncated"]:
        flags.append("generation_limit_or_missing_eos")
    before, after = numbers(source)[0], numbers(text)[0]
    out = dict(flags=flags, missing_numbers=list(map(str, (before-after).elements())),
               added_numbers=list(map(str, (after-before).elements())),
               empty=not text.strip(), copy="source_copy" in flags,
               length_ratio=row["generated_tokens"]/row["source_tokens"])
    for n in range(1, 4):
        counts = Counter(tuple(words[i:i+n]) for i in range(len(words)-n+1))
        total = sum(counts.values())
        out[f"repeat_{n}"] = (total-len(counts))/total if total else 0.
    out["adjacent"] = [" ".join(words[i:i+n]) for n in range(2, 6)
                       for i in range(len(words)-2*n+1) if words[i:i+n] == words[i+n:i+2*n]]
    return out


def aggregate(rows):
    times = sorted(r["latency_s"] for r in rows)
    good = [r for r in rows if r["status"] == "complete"]
    generated = sum(r["generated_tokens"] for r in rows)
    stats = dict(inputs=len(rows), successful=len(good), failed=len(rows)-len(good),
                 truncated=sum(r["truncated"] for r in rows),
                 source_tokens=sum(r["source_tokens"] for r in rows), generated_tokens=generated,
                 total_s=sum(times), mean_s=mean(times), median_s=median(times),
                 p95_s=times[math.ceil(.95*len(times))-1], min_s=min(times), max_s=max(times),
                 tokens_per_s=generated/sum(times), peak_rss=max(r["peak_rss"] for r in rows),
                 min_available=min(r["min_available"] for r in rows),
                 changed=sum(r["differs_from_A"] for r in good),
                 flagged=sum(bool(r["flags"]) for r in rows),
                 numerical=sum(bool(r["missing_numbers"] or r["added_numbers"] or
                                    "percentage_changed" in r["flags"]) for r in good),
                 adjacent=sum(bool(r["adjacent"]) for r in good))
    for key in ("repeat_1", "repeat_2", "repeat_3", "length_ratio"):
        stats[key] = mean(r[key] for r in good) if good else None
    return stats


def blind(rows):
    candidates = defaultdict(list)
    for r in rows:
        if r["status"] == "complete":
            candidates[r["example_id"], r["source"], r["text"]].append(r["configuration"])
    items = list(candidates.items())
    random.SystemRandom().shuffle(items)
    reviews, mapping = [], {}
    for (example, source, text), configs in items:
        key = uuid4().hex
        reviews.append(dict(review_id=key, source_example_id=example, english=source, swahili=text,
                            adequacy="", fluency="", terminology="", factual_accuracy="",
                            critical_error="", error_category="", reviewer_comments="", suggested_correction=""))
        mapping[key] = dict(example_id=example, configurations=configs)
    return reviews, mapping


def csv_file(path, data):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def export(folder):
    manifest = read(folder / "experiment_manifest.json")
    configs = read(folder / "decoding_configs.json")
    path = folder / "predictions.jsonl"
    rows = lines(path)
    if [[r["example_id"], r["configuration"]] for r in rows] != manifest["sequence"]:
        raise ValueError("Incomplete experiment")
    groups = defaultdict(list)
    pairs = {}
    for row in rows:
        row.update(diagnose(row))
        groups[row["configuration"]].append(row)
        pairs[row["example_id"], row["configuration"]] = row["text"]
    temp = path.with_suffix(".tmp")
    temp.write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows), encoding="utf-8")
    temp.replace(path)
    metrics = {key: aggregate(groups[key]) for key in configs}
    save(folder / "performance_metrics.json", metrics)
    csv_file(folder / "configuration_summary.csv", [dict(configuration=k, **v) for k,v in metrics.items()])
    comparison = []
    for s in manifest["examples"]:
        key = s["example_id"]
        comparison.append(dict(example_id=key, english=s["source"], challenges=", ".join(s["challenges"]),
                               **{name: pairs[key, name] for name in configs}))
    csv_file(folder / "error_comparison.csv", comparison)
    # Never replace a reviewer sheet on resume.
    mapping = folder / "review_mapping.json"
    sheet = folder / "blind_human_review.csv"
    if not mapping.exists() and not sheet.exists():
        reviews, keys = blind(rows)
        save(mapping, keys)
        csv_file(sheet, reviews)
    print(len(rows), "predictions exported to", folder)
