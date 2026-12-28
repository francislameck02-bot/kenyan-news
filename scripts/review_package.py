"""Build a fresh, deterministic M1.4C.1 reviewer package from local archives."""
import argparse
import csv
import json
import math
import platform
import sys
from collections import defaultdict, Counter
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from shutil import copyfile
from statistics import mean, median
from uuid import uuid4

from news.semantic import Candidate, Engine, BUILTINS
from scripts.semantic_archive import require, read, checksum, reconcile
from scripts.run_semantic_diagnostics import write_csv
from scripts.review_scores import VERSION, template, analyze, CODES

ARCHIVES = [Path("runs")/name for name in (
    "m14a-f0b6faa1d5f24aa29e1f24feefb75620","m14a-adb2da3bf4ad417395c3dd3492f7dab1",
    "m14b-dc46630dd8e54e01a446ddd40a9b4e21","m14b-a7a93037224c46f49a2b039c895a36be")]


def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False), encoding="utf8")


def lines(path):
    return [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]


def digest(value):
    return sha256(value.encode()).hexdigest()


def performance(folders, out):
    summary, records, baseline = [], [], {}
    for role,folder in zip(("primary","replica"),folders):
        rows = lines(folder/"predictions.jsonl")
        archived = read(folder/"performance_metrics.json")
        with (folder/"configuration_summary.csv").open(encoding="utf-8-sig",newline="") as stream:
            table = {r["configuration"]:r for r in csv.DictReader(stream)}
        greedy = {r["example_id"]:r["latency_s"] for r in rows if r["configuration"]=="greedy_baseline"}
        for cfg in archived:
            group = [r for r in rows if r["configuration"]==cfg]
            times = sorted(r["latency_s"] for r in group)
            tokens = sum(r["generated_tokens"] for r in group)
            total = sum(times)
            stats = dict(successful=sum(r["status"]=="complete" for r in group),total_s=total,
                         mean_s=mean(times),median_s=median(times),p95_s=times[math.ceil(.95*len(times))-1],
                         min_s=min(times),max_s=max(times),generated_tokens=tokens,tokens_per_s=tokens/total,
                         peak_rss=max(r["peak_rss"] for r in group),min_available=min(r["min_available"] for r in group))
            for key,v in stats.items():
                require(all(math.isclose(float(ref[cfg][key]),v,rel_tol=1e-12) for ref in (table,archived)),
                        (role,cfg,key))
            start = baseline.setdefault(cfg,total)
            summary.append(dict(run=role,configuration=cfg,**stats,relative_to_greedy=total/sum(greedy.values()),
                                delta_primary_s=total-start,change_percent=100*(total/start-1),
                                sessions=dict(Counter(r["session_id"] for r in group))))
        for index,r in enumerate(rows,1):
            i,c,t = r["example_id"],r["configuration"],r["latency_s"]
            records.append(dict(run=role,sequence=index,session_id=r["session_id"],source_id=i,
                                configuration=c,latency_s=t,generated_tokens=r["generated_tokens"],
                                greedy_delta_s=t-greedy[i],greedy_ratio=t/greedy[i],
                                delta_primary_s=t-baseline.setdefault((i,c),t)))
    write_csv(out/"performance_comparison.csv",summary)
    write_csv(out/"paired_latency.csv",records)
    save(out/"performance_summary.json",summary)


def canonical(f):
    return {k:v for k,v in f.items() if k not in ("diagnostic_id","configuration","source_run_id")}


def rendered(parts, field):
    return "\n\n".join(" ".join(r[field] for r in group)
                       for _,group in groupby(parts,key=lambda r:r["paragraph_id"]))


def merge(mapping, rid, item, cfg):
    entry = mapping.setdefault(rid,item | dict(configurations=[]))
    require(all(entry[k]==v for k,v in item.items()) and cfg not in entry["configurations"],
            f"Non-invariant evidence or duplicate mapping {rid} {cfg}")
    entry["configurations"].append(cfg)


def partition(engine, row):
    local = engine.check(Candidate(row["source"],row["text"],row["example_id"],
                                   row["configuration"],row["run_id"]))["findings"]
    isolated = json.loads(json.dumps([canonical(f) for f in local]))
    extra = []
    remaining = isolated.copy()
    for f in row["findings"]:
        value = canonical(f)
        if value in remaining:
            remaining.remove(value)
        else:
            require(f["rule_id"]=="conflict" or f["context_evidence"] or
                    "context" in engine.rules.get(f["rule_id"],({},))[0], "Unexpected contextual delta")
            extra.append(value)
            if f["context_evidence"] and f["category"]=="addition":
                remaining.remove(value | dict(context_evidence=None))
    require(not remaining, "Isolated findings absent from archive")
    return isolated, extra


def build_maps(rows, examples, ids, engine):
    segments, documents = {}, {}
    stories = defaultdict(list)
    for i,x in examples.items():
        if x["paragraph_id"]:
            stories[x["story_id"]].append(i)
    grid = {(r["example_id"],r["configuration"]):r for r in rows}
    configs = sorted({r["configuration"] for r in rows})
    require(len(rows)==len(grid)==len(examples)*len(configs), "Invalid diagnostic grid")
    contextual = {}
    for (i,c),r in grid.items():
        x = examples[i]
        rid = ids[i,r["text"]]
        require(r["review_id"]==rid and r["source"]==x["source"],"Candidate mismatch")
        local, extra = partition(engine,r)
        require(not extra or x["paragraph_id"], "Context unavailable")
        merge(segments,rid,dict(english=r["source"],swahili=r["text"],source_id=i,
              story_id=x["story_id"],segment_id=x["segment_id"],source_revision=x["sha256"],findings=local),c)
        contextual[i,c] = extra
    for story, keys in stories.items():
        for cfg in configs:
            pieces = []
            for i in keys:
                r,x = grid[i,cfg],examples[i]
                pieces.append(dict(source_id=i,segment_id=x["segment_id"],paragraph_id=x["paragraph_id"],
                              source_revision=x["sha256"],review_id=r["review_id"],english=r["source"],
                              swahili=r["text"],findings=contextual[i,cfg]))
            en,sw = (rendered(pieces,k) for k in ("english","swahili"))
            rid = "doc-"+digest(json.dumps([story,en,sw]))[:24]
            merge(documents,rid,dict(source_id=story,story_id=story,source_revision=digest(en),
                  english=en,swahili=sw,segments=pieces,findings=[f for p in pieces for f in p["findings"]]),cfg)
    require(len(segments)==len(ids)==len({(v["english"],v["swahili"]) for v in segments.values()}),
            "Duplicate candidate")
    return segments,documents,contextual


def build(archives=ARCHIVES, root=Path("runs")):
    primary,replica,diag,repeat = archives
    raw, ids, examples, lineage = reconcile(primary,replica)
    require(diag.resolve()!=repeat.resolve(),"Duplicate diagnostic directory")
    def contents(folder):
        return {p.name:checksum(p) for p in folder.iterdir() if p.name!="diagnostic_metrics.json"}
    require(contents(diag)==contents(repeat),"Diagnostic archives disagree")
    manifest = read(diag/"diagnostic_manifest.json")
    require(all(manifest[k]==v for k,v in lineage.items()) and
            manifest["rules_sha256"]==checksum(Path("configs/semantic_checks/swh_dev_v1.json")), "Lineage")
    rows = lines(diag/"candidate_diagnostics.jsonl")
    grid = {(r["example_id"],r["configuration"]):r for r in raw}
    require(len(rows)==len(grid) and {(r["example_id"],r["configuration"]) for r in rows}==grid.keys(),
            "Incomplete diagnostics")
    engine = Engine()
    histories = defaultdict(dict)
    all_flags = []
    for r in rows:
        i,c = r["example_id"],r["configuration"]
        require(grid[i,c].items() <= r.items(), "Prediction changed")
        story = examples[i]["story_id"]
        context = " ".join(x["source"] for j,x in examples.items() if i!=j and x["story_id"]==story)
        replay = engine.check(Candidate(r["source"],r["text"],i,c,r["run_id"]),context,histories[story,c])
        require(json.loads(json.dumps(replay["findings"]))==r["findings"],"Archived rule mismatch")
        all_flags.extend(r["findings"])
    require(all_flags==lines(diag/"diagnostic_findings.jsonl"),"Finding mismatch")
    segments,docs,context = build_maps(rows,examples,ids,engine)
    archived_map = read(diag/"diagnostic_review_mapping.json")
    require(segments.keys()==archived_map.keys(),"Review ID mismatch")
    for rid,item in segments.items():
        require(archived_map[rid]==dict(example_id=item["source_id"],configurations=item["configurations"],
                finding_ids=[f["diagnostic_id"] for r in rows if r["review_id"]==rid for f in r["findings"]]),
                "Diagnostic mapping mismatch")
    with (diag/"annotation_template.csv").open(encoding="utf-8-sig",newline="") as stream:
        original = list(csv.DictReader(stream))
    require(len(original)==len(segments) and {r["review_id"] for r in original}==segments.keys()
            and all(all(r[k]==segments[r["review_id"]][k] for k in ("english","swahili"))
                    and not any(v for k,v in r.items() if k not in ("review_id","english","swahili"))
                    for r in original),"Unexpected annotations or altered template")
    require(all(d["english"]==Path("examples/news_story.txt").read_text(encoding="utf8").strip()
                for d in docs.values()) and docs, "Story reconstruction")
    unique = {(r["review_id"],f["rule_id"],str(f["source_span"]),str(f["target_span"]))
              for r in rows for f in r["findings"]}
    stats = dict(records=len(rows),pairs=len(ids),flagged=sum(bool(r["findings"]) for r in rows),
                 flagged_pairs=len({r["review_id"] for r in rows if r["findings"]}),
                 findings=len(all_flags),unique_findings=len(unique))
    require(all(manifest[k]==v for k,v in stats.items()),"Counts differ")
    fixtures = read(Path("tests/semantic_dev_v1.json"))
    expected = dict(read(Path("tests/semantic_expected_v1.json")))
    require({x[0] for x in fixtures}==expected.keys(),"Fixture mismatch")
    scope = {k:"local" for k in BUILTINS}
    scope["conflict"]="translated history"
    for k,(rule,_) in engine.rules.items():
        scope[k] = ("source context gate" if "context" in rule else
                    "local plus surrounding evidence" if rule["category"]=="addition" else "local")
    out = root/("m14c1-"+uuid4().hex)
    private, public = out/"coordinator",out/"reviewer"
    private.mkdir(parents=True)
    public.mkdir()
    for kind,mapping in (("segment",segments),("document",docs)):
        name = "candidate" if kind=="segment" else kind
        save(private/(name+"_mapping.json"),mapping)
        order = sorted(mapping,key=lambda rid:digest(VERSION+rid))
        write_csv(public/(kind+"_review.csv"),[template(kind,i,mapping[i]) for i in order])
    for name in ("reviewer_instructions","scoring_rubric","evaluation_protocol"):
        filename = name+".md"
        copyfile(Path("docs")/filename,(private if name=="evaluation_protocol" else public)/filename)
    require(all(c not in p.read_text(encoding="utf-8-sig") for p in public.iterdir()
                for c in {r["configuration"] for r in rows}),"Blinding failed")
    save(private/"diagnostic_scope.json",dict(rules=scope,human_crosswalk=CODES,
         contextual=[dict(source_id=i,configuration=c,findings=f) for (i,c),f in context.items() if f]))
    performance((primary,replica),private)
    validation = {}
    for kind in ("segment","document"):
        result = analyze(out,kind,[public/(kind+"_review.csv")])
        scorecard = result["independent"]["unknown"]
        require(set(scorecard["metrics"]["states"])=={"unreviewed"},"Unexpected labels")
        validation[kind] = scorecard["metrics"]
        save(private/(kind+"_scorecard.json"),result)
    save(private/"review_validation.json",validation)
    save(out/"environment.json",dict(python=platform.python_version(), system=sys.platform,
         windows=str(sys.getwindowsversion()) if sys.platform=="win32" else None))
    save(out/"manifest.json",dict(version=VERSION,archives=[p.name for p in archives],lineage=lineage,
         diagnostics=stats,diagnostic_sha256=contents(diag),rules=len(scope),fixtures=len(fixtures),
         clean=sum(v=="-" for v in expected.values()),sources=len(examples),
         isolated=[i for i,x in examples.items() if not x["paragraph_id"]],
         stories=len({d["story_id"] for d in docs.values()}),variants=len(docs),
         document_mappings=sum(len(d["configurations"]) for d in docs.values()),
         local_flags=sum(len(s["findings"]) for s in segments.values()),
         local_flagged_pairs=sum(bool(s["findings"]) for s in segments.values()),
         contextual_flags=sum(map(len,context.values())),
         document_flags=sum(len(d["findings"]) for d in docs.values()),
         files={p.relative_to(out).as_posix():checksum(p) for p in out.rglob("*") if p.is_file()}))
    return out


if __name__=="__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(build().as_posix())
