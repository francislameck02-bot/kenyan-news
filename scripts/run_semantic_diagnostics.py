"""M1.4B. Only consumes saved development records."""
import argparse
import csv
import json
import math
import platform
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from time import perf_counter
from uuid import uuid4

from news.semantic import Candidate, Engine, LEVELS
from scripts.semantic_archive import checksum, reconcile

FIELDS = ("affected_fact source_evidence target_evidence error_category human_severity error_present "
          "adequacy fluency terminology factual_accuracy reviewer_comments suggested_correction "
          "reviewer_id annotation_version").split()


def write_csv(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def write(path, data):
    path.write_text(data, encoding="utf8")


def summary(rows, field):
    result = []
    for value in sorted({f[field] for r in rows for f in r["findings"]}):
        hits = [(r["review_id"], f) for r in rows for f in r["findings"] if f[field] == value]
        result.append({field: value, "findings": len(hits), "pairs": len({i for i, _ in hits}),
                       "unique_findings": len({(i, f["rule_id"], f["source_span"], f["target_span"])
                                               for i, f in hits})})
    return result


def export(out, rows, ids, manifest):
    findings = [f for r in rows for f in r["findings"]]
    for name, data in (("candidate_diagnostics", rows), ("diagnostic_findings", findings)):
        write(out / (name + ".jsonl"), "".join(encode(x)+"\n" for x in data))
    for field in ("category", "severity"):
        stats = summary(rows, field)
        if stats:
            write_csv(out / (field + "_summary.csv"), stats)
    groups = defaultdict(list)
    by_id = defaultdict(list)
    terms = defaultdict(list)
    comparison = []
    for r in rows:
        groups[r["configuration"]].append(r)
        by_id[r["review_id"]].append(r)
        for key, state in r["coverage"].items():
            terms[key, state].append(r["review_id"])
        comparison.append({k: r[k] for k in ("example_id", "source", "text", "configuration",
                                              "review_id", "flags", "candidate_severity")} |
                          {"semantic": encode(r["findings"])})
    write_csv(out / "source_comparison.csv", comparison)
    write_csv(out / "configuration_summary.csv", [
        dict(configuration=c, records=len(group), flagged=sum(bool(r["findings"]) for r in group),
             findings=sum(len(r["findings"]) for r in group),
             newly_flagged=sum(bool(r["findings"]) and not r["flags"] for r in group))
        for c, group in groups.items()])
    if terms:
        write_csv(out / "terminology_coverage.csv", [
            dict(concept=k, state=s, records=len(v), pairs=len(set(v))) for (k,s),v in terms.items()])
    mapping, review, blind = {}, [], []
    for (example, text), rid in ids.items():
        group = by_id[rid]
        flags = {}
        for r in group:
            for f in r["findings"]:
                flags[f["rule_id"], f["source_span"], f["target_span"]] = f
        mapping[rid] = dict(example_id=example, configurations=[r["configuration"] for r in group],
                            finding_ids=[f["diagnostic_id"] for r in group for f in r["findings"]])
        base = dict(review_id=rid, english=group[0]["source"], swahili=text)
        blind.append(base | dict.fromkeys(FIELDS, ""))
        review.append(dict(**base, findings=len(flags),
                           severity=max((f["severity"] for f in flags.values()), key=LEVELS.index, default=None),
                           evidence=encode(list(flags.values()))))
    write_csv(out / "annotation_template.csv", blind)
    write_csv(out / "diagnostic_review.csv", review)
    write(out / "diagnostic_review_mapping.json", encode(mapping))
    manifest.update(records=len(rows), pairs=len(review), flagged=sum(bool(r["findings"]) for r in rows),
                    flagged_pairs=sum(bool(r["findings"]) for r in review), findings=len(findings),
                    unique_findings=sum(r["findings"] for r in review))
    write(out / "diagnostic_manifest.json", encode(manifest))
    write(out / "environment.json", encode(dict(python=platform.python_version(), os=platform.platform())))
    write(out / "limitations.md", "HUMAN EVALUATION PENDING\n\nProvisional lexical checks only. "
          "Unflagged drafts still require review. See docs/semantic_review.md for scope and blinding.")


def run(primary, replica, rules):
    start = perf_counter()
    engine = Engine(rules)
    loaded = perf_counter()
    data, ids, examples, manifest = reconcile(primary, replica)
    manifest.update(diagnostic_version="1.4B.1", rule_version=engine.version, rules_sha256=checksum(rules))
    earlier = defaultdict(dict)
    rows, times = [], []
    for r in sorted(data, key=lambda r: (r["configuration"], r["example_id"])):
        key = r["example_id"]
        story = examples[key]["story_id"]
        context = " ".join(x["source"] for i,x in examples.items() if i != key and x["story_id"] == story)
        item = Candidate(r["source"], r["text"], key, r["configuration"], r["run_id"])
        tick = perf_counter()
        result = engine.check(item, context, earlier[story, item.configuration])
        times.append(perf_counter()-tick)
        rows.append(dict(**r, **result, review_id=ids[key, item.target], rule_version=engine.version))
    reporting = perf_counter()
    out = Path("runs") / ("m14b-" + uuid4().hex)
    out.mkdir()
    export(out, rows, ids, manifest)
    end = perf_counter()
    try:
        import psutil
        peak = getattr(psutil.Process().memory_info(), "peak_wset", None)
    except ImportError:
        peak = None
    metrics = dict(total_s=end-start, rule_loading_s=loaded-start, reporting_s=end-reporting,
                   check_s=sum(times), overhead_s=reporting-loaded-sum(times), mean_s=mean(times),
                   median_s=median(times), p95_s=sorted(times)[math.ceil(.95*len(times))-1],
                   peak_rss_bytes=peak, records=len(rows), pairs=len(ids))
    write(out / "diagnostic_metrics.json", encode(metrics))
    print(out.as_posix())
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--replica", type=Path, required=True)
    parser.add_argument("--rules", type=Path, default=Path("configs/semantic_checks/swh_dev_v1.json"))
    args = parser.parse_args()
    if args.input.name != "predictions.jsonl":
        parser.error("Expected predictions.jsonl")
    run(args.input.parent, args.replica, args.rules)
