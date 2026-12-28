"""Evaluate one independent reviewer/version per invocation."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from news.semantic import CATEGORIES, LEVELS
from scripts.run_semantic_diagnostics import FIELDS
from scripts.semantic_archive import read, require


def ratio(a, b):
    return a / b if b else None


def score(predicted: set, truth: set, universe: set):
    predicted = predicted & universe
    tp, fp, fn = len(predicted & truth), len(predicted - truth), len(truth - predicted)
    return dict(tp=tp, fp=fp, fn=fn, tn=len(universe - predicted - truth),
                precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                f1=ratio(2*tp, 2*tp+fp+fn), false_negative_rate=ratio(fn, fn+tp))


def evaluate(predictions: dict, annotations: list[dict]):
    labels = defaultdict(set)
    facts = {}
    reviewers = set()
    incomplete = set()
    for row in annotations:
        rid = row["review_id"]
        require(rid in predictions, "Unknown review ID")
        present, category, level = (row[k].strip() for k in
                                    ("error_present", "error_category", "human_severity"))
        if not present:
            if any(row[k].strip() for k in FIELDS):
                incomplete.add(rid)
            continue
        require(present in ("yes", "no"), "Expected yes/no")
        reviewer = row["reviewer_id"].strip(), row["annotation_version"].strip()
        if not all(reviewer) or (present == "yes" and not (category and level)):
            incomplete.add(rid)
            continue
        require((present == "no" and not category and not level) or
                (present == "yes" and category in CATEGORIES and level in LEVELS), "Invalid label")
        reviewers.add(reviewer)
        labels[rid].add((category, level))
        require(len(reviewers) == 1, "Separate reviewers and versions")
        require(("", "") not in labels[rid] or len(labels[rid]) == 1, "Conflicting assessments")
        fact = rid, category, row["affected_fact"].strip(), row["source_evidence"], row["target_evidence"]
        require(facts.setdefault(fact, level) == level, "Conflicting severity for one error")
    reviewed = set(labels) - incomplete
    result = dict(reviewed=len(reviewed), unreviewed=len(predictions)-len(reviewed),
                  coverage=ratio(len(reviewed), len(predictions)))
    if not reviewed:
        return dict(**result, status="HUMAN EVALUATION PENDING")
    def pairs(data, critical=False):
        return {(rid,c) for rid in reviewed for c,l in data[rid] if c and (not critical or l=="CRITICAL")}
    pred, actual = pairs(predictions), pairs(labels)
    units = {(rid,c) for rid in reviewed for c in CATEGORIES}
    return dict(**result, candidate=score({i for i,c in pred}, {i for i,c in actual}, reviewed),
                category=score(pred, actual, units),
                critical=score(pairs(predictions, True), pairs(labels, True), units),
                by_category={c: score({i for i,k in pred if k==c}, {i for i,k in actual if k==c},
                                      reviewed) for c in sorted(CATEGORIES)})


def load(folder, path):
    mapping = read(folder / "diagnostic_review_mapping.json")
    records = (folder / "candidate_diagnostics.jsonl").read_text(encoding="utf8").splitlines()
    predictions = {rid: set() for rid in mapping}
    texts, configs, findings = {}, defaultdict(list), defaultdict(list)
    for record in map(json.loads, records):
        rid = record["review_id"]
        text = record["source"], record["text"]
        require(mapping[rid]["example_id"] == record["example_id"] and
                texts.setdefault(rid, text) == text, "Mapping mismatch")
        configs[rid].append(record["configuration"])
        for f in record["findings"]:
            predictions[rid].add((f["category"], f["severity"]))
            findings[rid].append(f["diagnostic_id"])
    require(set(texts) == set(mapping) and all(configs[i] == m["configurations"] and
            findings[i] == m["finding_ids"] for i,m in mapping.items()), "Incomplete mapping")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == ["review_id", "english", "swahili", *FIELDS], "Use annotation template")
        rows = list(reader)
    for r in rows:
        require(None not in r and None not in r.values() and
                texts.get(r["review_id"]) == (r["english"], r["swahili"]), "Invalid annotation row")
    return evaluate(predictions, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("annotations", type=Path)
    args = parser.parse_args()
    print(json.dumps(load(args.folder, args.annotations), indent=2))
