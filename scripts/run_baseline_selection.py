"""Offline M1.4C.3. Fixed archived inputs, optional separate document returns."""
import argparse
import csv
import platform
import sys
from math import isclose
from pathlib import Path
from shutil import copyfile

from news import baseline_selection as bs
from scripts.baseline_evidence import EVALUATIONS, evidence, documents
from scripts.compare_regressions import WATCH
from scripts.review_comparison import timing
from scripts.review_package import ARCHIVES, lines, save
from scripts.run_review_evaluation import PACKAGE, table
from scripts.semantic_archive import checksum, read, require
from uuid import uuid4


def stress(out,grid,sets,examples):
    ids = sets["matched"]
    loo,stats = bs.sensitivity(grid,ids)
    table(out/"leave_one_source_out.csv",loo)
    table(out/"influence_summary.csv",stats)
    exclusions = (["D03"],["D14"],["D03","D14"],["D15"],["D03","D14","D15"])
    table(out/"special_case_exclusions.csv",[r for drop in exclusions
          for r in bs.compare(grid,[i for i in ids if i not in drop],"omit "+"+".join(drop))])
    table(out/"source_group_comparison.csv",[r for key in sorted({x["milestone"] for x in examples.values()})
          for r in bs.compare(grid,[i for i in ids if examples[i]["milestone"]==key],key)])


def transitions(out,grid,ids):
    rows = []
    for c,g in grid.items():
        for i in ids:
            a,b = grid[bs.CONTROL][i],g[i]
            rows.append(dict(configuration=c,source_id=i,english=b["english"],greedy_id=a["review_id"],
                             review_id=b["review_id"],word_ratio=b["edits"]["raw"]["word"]["ratio"],
                             char_ratio=b["edits"]["raw"]["char"]["ratio"],**b["scores"],**bs.transition(a,b)))
    table(out/"source_level_comparison.csv",rows)
    for field in ("introduced","resolved","persistent"):
        table(out/(field+"_serious.csv"),[r for r in rows if r["configuration"]!=bs.CONTROL and r[field]])


def resources(grid,sets,profiles,docmap,out):
    cards = []
    archive = []
    for role,folder in zip(("primary","replication"),ARCHIVES[:2]):
        raw = lines(folder/"predictions.jsonl")
        for scope,ids in sets.items():
            stats = bs.compare(grid,ids,scope)
            perf = {t["configuration"]:t for t in timing(raw,dict(all=ids,matched=ids),role) if t["scope"]=="all"}
            for row in stats:
                c = row["configuration"]
                samples = [r for r in raw if r["configuration"]==c and r["example_id"] in ids]
                t = perf[c] | dict(scope=scope,min_s=min(r["latency_s"] for r in samples),
                       max_s=max(r["latency_s"] for r in samples),percent_change=100*(perf[c]["relative"]-1),
                       session_count=len(perf[c]["sessions"]),
                       session_positions={s:[j for j,x in enumerate(raw,1) if x["session_id"]==s and
                                          x["configuration"]==c and x["example_id"] in ids]
                                          for s in perf[c]["sessions"]})
                archive.append(t)
                d = docmap[c]
                cards.append(row | t | profiles[c]["generation"] | dict(original=len(grid[c]),scored=row["n"],
                       document_id=d["review_id"],document_reviewed=d["eligible"],
                       contextual_consistency=d["contextual_consistency"],excluded_sources=sorted(set(grid[c])-set(ids))))
    for t in archive:
        primary = next(x for x in archive if x["run"]=="primary" and x["scope"]==t["scope"]
                       and x["configuration"]==t["configuration"])
        t["mean_change_from_primary_s"] = t["mean_s"]-primary["mean_s"]
    table(out/"timing.csv",archive)
    matched = [r for r in cards if r["scope"]=="matched"]
    thresholds,scenarios = [],[]
    for r in matched:
        c = r["configuration"]
        if c==bs.CONTROL:
            continue
        base = grid[bs.CONTROL]
        rewrites = [base[i]["rewrite"] for i in sets["matched"]]
        result = bs.break_even(r["delta_s"],r["n"],rewrites.count("yes") if all(rewrites) else None,r["rewrites"])
        thresholds.append(dict(run=r["run"],configuration=c,**result))
        for duration in (15,30,60,120):
            scenarios.append(dict(run=r["run"],configuration=c,assumed_seconds=duration,
                 hypothetical_net_seconds=result["avoided"]*duration-r["delta_s"] if result["avoided"] is not None else None))
    table(out/"break_even_analysis.csv",thresholds)
    table(out/"hypothetical_editing_scenarios.csv",scenarios)
    return cards,matched


def run(document_reviews=None,root=Path("runs")):
    manifest,grid,examples,docs,profiles,validation = evidence()
    sets = manifest["subsets"]
    out = root/("m14c3-"+uuid4().hex)
    out.mkdir()
    for folder in ("quality","sensitivity","performance","decision","document_evaluation","editorial","acceptance"):
        (out/folder).mkdir()
    status,docmap = documents(out/"document_evaluation",document_reviews,docs,grid,examples)
    save(out/"review_provenance.json",dict(segment=manifest["provenance"],document=status))
    save(out/"input_validation.json",validation)
    save(out/"environment.json",dict(python=platform.python_version(),interpreter=sys.executable,platform=sys.platform))
    cards,matched = resources(grid,sets,profiles,docmap,out/"performance")
    with (EVALUATIONS[0]/"quality/configuration_quality_summary.csv").open(encoding="utf-8-sig",newline="") as f:
        archived = {(r["configuration"],r["scope"]):r for r in csv.DictReader(f)}
    for row in cards:
        if row["scope"]!="shared_target":
            ref = archived[row["configuration"],row["scope"]]
            require(all(isclose(float(ref[k]),row[k]) for k in (*bs.DIMS,"high","critical","errors"))
                    and int(ref["annotations"])==row["issues"]
                    and int(ref["rewrite"])==row["rewrites"],"Quality reconciliation failed")
    table(out/"quality/consolidated_scorecard.csv",cards)
    stress(out/"sensitivity",grid,sets,examples)
    transitions(out/"quality",grid,sets["all"])
    decisions = out/"decision"
    front,dominance = bs.frontier(matched)
    table(decisions/"pareto_frontier.csv",front)
    table(decisions/"dominance_comparison.csv",dominance)
    save(decisions/"equivalent_configurations.json",bs.equivalent(grid,sets["all"]))
    save(decisions/"regression_watchlist.json",WATCH)
    save(decisions/"provisional_baseline_decision.json",dict(profiles=profiles,control=bs.CONTROL,
        default=bs.CONTROL,resource=bs.CONTROL,provisional_segment_candidate="beam_5",
        decision_type="documented analyst judgement on pinned evidence, no automatic promotion",
        document_status=status["status"],owner_approval="pending",independent_validation="pending"))
    copyfile(EVALUATIONS[0]/"corrections/editorial_variations.csv",out/"editorial/editorial_variations.csv")
    corrections = lines(EVALUATIONS[0]/"corrections/development_corrections.jsonl")
    save(out/"editorial/unresolved_conventions.json",[r for r in corrections if r["unresolved_variations"]])
    for name,target in (("swahili_editorial_decisions.md","editorial"),("m1_acceptance.csv","acceptance"),
                        ("m2_readiness.md","acceptance"),("baseline_decision.md","decision")):
        copyfile(Path("docs")/name,out/target/name)
    save(out/"acceptance/m1_readiness.json",dict(engineering="PASS WITH LIMITATIONS",development=status["status"],
         independent="PENDING",production="PENDING",publication="not authorized",m2="engineering ready with limitations"))
    (out/"limitations.md").write_text("One developer with AI assistance and prior exposure. One story. "
        "No editing times or independent validation. See decision/baseline_decision.md.",encoding="utf8")
    save(out/"selection_manifest.json",dict(run_id=out.name,method="M14C3-v1",evaluations=[p.name for p in EVALUATIONS],
         evaluation_sha256=checksum(EVALUATIONS[0]/"evaluation_manifest.json"),review_package=PACKAGE.name,
         evaluation=manifest,document=status,profiles=profiles,
         files={p.relative_to(out).as_posix():checksum(p) for p in out.rglob("*") if p.is_file()}))
    return out


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--document-reviews",type=Path)
    print(run(**vars(parser.parse_args())).as_posix())
