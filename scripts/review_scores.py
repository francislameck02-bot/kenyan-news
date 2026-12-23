"""M1.4C.1 independent review import and scoring. No inference."""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean, median

from news.semantic import LEVELS
from scripts.evaluate_semantic_diagnostics import ratio, score
from scripts.semantic_archive import read, require, checksum

VERSION = "M14C1-v1"
# Fixed editorial taxonomy with a one-to-one private crosswalk.
GROUPS = {
    "participants": ["entity"], "jurisdiction": ["administration"], "public_body": ["institution"],
    "word_choice": ["terminology"], "equipment": ["infrastructure"], "event": ["action"],
    "speaker": ["attribution"], "certainty": ["modality"], "timing": ["aspect"],
    "polarity": ["negation"], "trend": ["direction"], "measurement": ["quantity"],
    "extra": ["addition"], "coherence": ["consistency"], "missing": ["integrity"],
    "other": ["other"]}
CODES = {key: group for group, keys in GROUPS.items() for key in keys}
BASE = "adequacy fluency terminology factual_accuracy news_register completeness additions".split()
FIXED = ["package_version", "review_id", "english", "swahili"]
DETAIL = ("reviewer_id annotation_version error_present issue human_severity affected_fact "
          "source_evidence target_evidence comments proposed_correction editing_seconds rewrite").split()


def dimensions(kind):
    return BASE + (["contextual_consistency"] if kind == "document" else [])


def template(kind, rid, item):
    return dict(package_version=VERSION, review_id=rid, english=item["english"],
                swahili=item["swahili"]) | dict.fromkeys(dimensions(kind)+DETAIL, "")


def import_reviews(path, mapping, kind, adjudicated=False):
    require(kind in ("segment","document"), "Unknown assessment kind")
    scores = dimensions(kind)
    grouped = defaultdict(list)
    submitted = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        extended = reader.fieldnames == (
            FIXED + ["correct_swahili_translation"] + scores + DETAIL)
        require(extended or reader.fieldnames == FIXED + scores + DETAIL, "Invalid headers")
        for line, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), f"Malformed row {line}")
            rid = row["review_id"]
            require(rid in mapping, f"Unknown ID at {line}")
            expected = template(kind, rid, mapping[rid])
            require(all(row[k].replace("\r\n","\n") == expected[k] for k in FIXED),
                    f"Changed package or text at {line}")
            grouped[rid].append({k:v.strip() for k,v in row.items() if k not in FIXED})
            if extended:
                submitted[rid].append(dict(csv_row=line, **row))
    require(grouped.keys() == mapping.keys(), "Missing candidates")
    identity = {}
    result = {}
    for rid, rows in grouped.items():
        first = rows[0]
        complete = True
        errors = {}
        decisions = set()
        for r in rows:
            for key in ("reviewer_id", "annotation_version"):
                if r[key]:
                    require(identity.setdefault(key, r[key]) == r[key], f"Mixed {key}")
            require(all(first[k] == r[k] for k in scores+["editing_seconds","rewrite"]),
                    f"Conflicting scores or editing data {rid}")
            require(all(r[k] in ("","1","2","3","4","5") for k in scores), f"Invalid score {rid}")
            require(r["rewrite"] in ("","yes","no"), "Invalid rewrite")
            if r["editing_seconds"]:
                seconds = float(r["editing_seconds"])
                require(math.isfinite(seconds) and seconds >= 0, "Invalid seconds")
            flag, code, level = r["error_present"], r["issue"], r["human_severity"]
            require(flag in ("","yes","no","uncertain") and (not code or code in GROUPS)
                    and (not level or level in LEVELS), f"Invalid error fields {rid}")
            if flag in ("yes","no"):
                decisions.add(flag)
            if flag == "no":
                require(not any(r[k] for k in ("issue","human_severity","affected_fact",
                        "source_evidence","target_evidence","proposed_correction")), "Conflicting clean label")
            if flag == "yes" and code and level and r["affected_fact"]:
                key = (code, r["affected_fact"], r["source_evidence"], r["target_evidence"])
                require(key not in errors, f"Duplicate or conflicting severity {rid}")
                errors[key] = level
            elif flag != "no":
                complete = False
            complete &= bool(r["reviewer_id"] and r["annotation_version"])
        require(len(decisions) <= 1 and (len(rows)==1 or decisions == {"yes"}), "Conflicting or duplicate rows")
        values = {k:int(first[k]) for k in scores if first[k]}
        scored = len(values)==len(scores) and bool(first["reviewer_id"] and first["annotation_version"])
        if complete and scored:
            state = "adjudicated" if adjudicated else "fully reviewed"
        elif complete:
            state = "error-annotated"
        elif scored:
            state = "linguistically scored"
        else:
            state = "partially reviewed" if any(first.values()) else "unreviewed"
        result[rid] = dict(state=state, eligible=complete and scored, scores=values,
                           errors=[(k[0],v) for k,v in errors.items()],
                           seconds=float(first["editing_seconds"]) if first["editing_seconds"] else None,
                           rewrite=first["rewrite"])
    assessment = dict(identity=identity, adjudicated=adjudicated, records=result, file_sha256=checksum(path))
    if extended:
        assessment.update(schema=f"{kind}-editorial-v1", submitted=dict(submitted))
    return assessment


def counts(p, h, units):
    out = score(p, h, units)
    tp, fp, fn = (out[k] for k in ("tp","fp","fn"))
    tn = out["tn"]
    return out | dict(units=len(units), accuracy=ratio(tp+tn,len(units)), specificity=ratio(tn,tn+fp),
                     denominators=dict(accuracy=len(units),specificity=tn+fp,precision=tp+fp, recall=tp+fn,
                     f1=2*tp+fp+fn, false_negative_rate=tp+fn))


def eligible(data):
    return {i for i,r in data.items() if r["eligible"]}


def metrics(data, mapping):
    ids = eligible(data)
    report = dict(reviewed=len(ids), unreviewed=len(mapping)-len(ids), total=len(mapping),
                  coverage=ratio(len(ids),len(mapping)), states=Counter(r["state"] for r in data.values()))
    if not ids:
        return report | dict(status="HUMAN EVALUATION PENDING")
    def strongest(items):
        levels = {}
        for i,c,l in items:
            levels[i,c] = max(levels.get((i,c),0), LEVELS.index(l))
        return levels
    predicted = strongest((i,CODES[f["category"]],f["severity"]) for i in ids for f in mapping[i]["findings"])
    human = strongest((i,c,l) for i in ids for c,l in data[i]["errors"])
    p,h = set(predicted),set(human)
    units = {(i,c) for i in ids for c in GROUPS}
    critical = {u for u in h if human[u]==LEVELS.index("CRITICAL")}
    matched = p & h
    same = sum(predicted[u]==human[u] for u in matched)
    return report | dict(
        candidate=counts({i for i,c in p},{i for i,c in h},ids),
        category=counts(p,h,units),
        by_category={k:counts({i for i,c in p if c==k},{i for i,c in h if c==k},ids) for k in GROUPS},
        critical={name:counts({u for u in p if predicted[u]>=limit},critical,units)
                  for name,limit in (("any",0),("high_or_above",3),("critical_only",4))},
        severity=dict(equal=same, matched=len(matched), agreement=ratio(same,len(matched)),
                      table=Counter(LEVELS[predicted[u]]+"/"+LEVELS[human[u]] for u in matched)))


def quality(data, mapping, kind):
    groups = defaultdict(dict)
    for i,item in mapping.items():
        for cfg in item["configurations"]:
            key = item["source_id"]
            require(key not in groups[cfg], "Duplicate source assignment")
            groups[cfg][key] = data[i]
    cards = {}
    for cfg, group in groups.items():
        rows = [r for r in group.values() if r["eligible"]]
        times = [r["seconds"] for r in rows if r["seconds"] is not None]
        issues = [e for r in rows for e in r["errors"]]
        n = sum(bool(r["errors"]) for r in rows)
        cards[cfg] = dict(reviewed=len(rows), total=len(group), error_candidates=n,
                          error_rate=ratio(n,len(rows)), critical=sum(l=="CRITICAL" for c,l in issues),
                          categories=Counter(c for c,l in issues), editing_n=len(times),
                          mean_seconds=mean(times) if times else None, median_seconds=median(times) if times else None,
                          rewrite=Counter(r["rewrite"] for r in rows if r["rewrite"]),
                          distributions={k:Counter(r["scores"][k] for r in rows) for k in dimensions(kind)})
    pairs = {}
    for a,b in combinations(sorted(groups),2):
        left,right = groups[a], groups[b]
        common = eligible(left) & eligible(right)
        pairs[a+" to "+b] = {k:{s:("improved" if right[s]["scores"][k]>left[s]["scores"][k]
            else "regressed" if right[s]["scores"][k]<left[s]["scores"][k] else "unchanged")
            for s in sorted(common)} for k in dimensions(kind)}
    return dict(status="descriptive" if eligible(data) else "HUMAN EVALUATION PENDING",
                unique_reviewed=len(eligible(data)), cards=cards, paired=pairs)


def agreement(pairs, ordinal=False):
    n = len(pairs)
    equal = sum(a==b for a,b in pairs)
    def distance(a,b):
        return abs(a-b) if ordinal else int(a!=b)
    observed = sum(distance(a,b) for a,b in pairs)
    expected = sum(distance(a,b) for a,_ in pairs for _,b in pairs)
    return dict(n=n, equal=equal, raw=ratio(equal,n), observed_distance=observed,
                expected_distance_sum=expected, kappa=1-observed*n/expected if expected else None)


def compare(a,b,kind):
    ids = eligible(a) & eligible(b)
    def categories(row):
        return {k for k,l in row["errors"]}
    return dict(overlap=len(ids), missing_either=len(a)-len(ids),
        any_error=agreement([(bool(a[i]["errors"]),bool(b[i]["errors"])) for i in ids]),
        categories={k:agreement([(k in categories(a[i]),k in categories(b[i])) for i in ids]) for k in GROUPS},
        ordinal={k:agreement([(a[i]["scores"][k],b[i]["scores"][k]) for i in ids],True)
                 for k in dimensions(kind)})


def analyze(folder, kind, files, adjudication=None):
    name = "candidate" if kind=="segment" else "document"
    manifest = read(folder/"manifest.json") if (folder/"manifest.json").exists() else None
    filename = "coordinator/"+name+"_mapping.json"
    if manifest:
        require(manifest["version"]==VERSION and checksum(folder/filename)==manifest["files"][filename],
                "Mapping or version mismatch")
    mapping = read(folder/filename)
    results = {}
    def process(path, final=False):
        assessment = import_reviews(path,mapping,kind,final)
        require("submitted" not in assessment,
                "Use scripts.run_document_review for document post-edits or scripts.run_review_evaluation for segments")
        data = assessment["records"]
        return assessment | dict(metrics=metrics(data,mapping), quality=quality(data,mapping,kind))
    for path in files:
        result = process(path)
        key = result["identity"].get("reviewer_id","unknown")
        require(key not in results, "Repeated reviewer")
        results[key] = result
    comparisons = [dict(reviewers=[a,b], **compare(results[a]["records"],results[b]["records"],kind))
                   for a,b in combinations(results,2) if "unknown" not in (a,b)]
    return dict(independent=results, agreement=comparisons or "unavailable",
                adjudicated=process(adjudication,True) if adjudication else None)


if __name__=="__main__":
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("kind",choices=["segment","document"])
    parser.add_argument("files",type=Path,nargs="+")
    parser.add_argument("--adjudication",type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(**vars(args)), indent=2, ensure_ascii=False))
