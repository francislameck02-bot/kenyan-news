"""Compare one development profile at a time. Never infer quality from wording changes."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from news.checks import review
from news.decoding_profiles import profile
from news.semantic import Candidate, Engine
from scripts.review_package import ARCHIVES, digest, lines
from scripts.semantic_archive import read, require

WATCH = dict(D02="financial action",D03="inflation",D04="cancellation and denial",D05="county",
             D08="water infrastructure",D10="clock",D11="supplier selection",D12="authority and tanks",
             D13="county designation",D14="unsupported children",D15="administrative regression")


def inspect(r,engine):
    source,text = r["source"],r.get("text") or ""
    hits = engine.check(Candidate(source,text))["findings"]
    flags = sorted(review(source,text))
    return dict(complete=r.get("status")=="complete" and bool(text.strip()) and not r.get("truncated"),
                truncated=r.get("truncated"),empty=not text.strip(),structural=flags,
                numeric=[k for k in flags if k.startswith(("number","percentage"))],
                entities=[f["source_evidence"] for f in hits if f["category"]=="entity"],
                risks=sorted(f["rule_id"] for f in hits))


def compare(baseline, incoming, human=None):
    engine = Engine()
    grouped = defaultdict(list)
    for r in incoming:
        grouped[r["example_id"]].append(r)
    output = []
    for i in sorted(set(baseline)|set(grouped)):
        rows = grouped[i]
        if i not in baseline or len(rows)!=1:
            output.append(dict(source_id=i,status="unexpected" if i not in baseline else
                          "duplicate" if rows else "missing",records=len(rows),exact=False))
            continue
        a,b = baseline[i],rows[0]
        keys = ("source","source_revision","model","model_revision","tokenizer_revision","configuration","fingerprint")
        changed = [k for k in keys if not a.get(k) or a.get(k)!=b.get(k)]
        if b.get("source_revision")!=digest(b["source"]) and "source_revision" not in changed:
            changed.append("source_revision")
        before,after = inspect(a,engine),inspect(b,engine)
        assessment = (human or {}).get(i)
        regression = None
        if assessment and assessment.get("eligible") and a.get("eligible") and not changed:
            require(assessment["source"]==b["source"] and assessment["text"]==b["text"],"Review mismatch")
            regression = dict(new_serious=sorted(set(assessment["serious"])-set(a["serious"])),
                              new_rewrite=assessment["rewrite"]=="yes" and a["rewrite"]=="no")
        output.append(dict(source_id=i,metadata_changes=changed,same_text=a["text"]==b.get("text"),
              exact=not changed and before==after and after["complete"] and a["text"]==b.get("text"),
              before=before,after=after,new_risks=sorted(set(after["risks"])-set(before["risks"])),
              human_regression=regression))
    return output


def archive_rows(path,configuration):
    env = read(path.parent/"environment.json")
    settings = read(path.parent/"decoding_configs.json")[configuration]
    p = profile(configuration)
    require(all(settings[k]==v for k,v in p["effective"].items()),"Incompatible generation settings")
    return [r | dict(source_revision=digest(r["source"]),model=env["model"],model_revision=env["revision"],
            tokenizer_revision=env.get("tokenizer_revision",env["revision"]),fingerprint=p["fingerprint"])
            for r in lines(path) if r["configuration"]==configuration]


def baseline_rows(cfg,evaluation):
    raw = archive_rows(ARCHIVES[0]/"predictions.jsonl",cfg)
    ids = {r["source_id"]:r for r in lines(evaluation/"assessments/reviewed_candidates.jsonl")
           if cfg in r["configurations"]}
    return {r["example_id"]:r | dict(eligible=a["eligible"],rewrite=a["rewrite"],
            serious=[c for c,l in a["errors"] if l in ("HIGH","CRITICAL")])
            for r in raw for a in [ids[r["example_id"]]]}


if __name__=="__main__":
    from scripts.baseline_evidence import EVALUATIONS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions",type=Path)
    parser.add_argument("--profile",default="greedy_baseline")
    parser.add_argument("--human",type=Path)
    args = parser.parse_args()
    rows = (archive_rows(args.predictions,args.profile) if args.predictions.name=="predictions.jsonl"
            and (args.predictions.parent/"decoding_configs.json").exists() else lines(args.predictions))
    print(json.dumps(compare(baseline_rows(args.profile,EVALUATIONS[0]),rows,
                             read(args.human) if args.human else None),indent=2,ensure_ascii=False))
