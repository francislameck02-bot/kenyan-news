"""M1.4C.2 pinned developer review evaluation. Run from the repository root."""
import argparse
import json
import math
import platform
import sys
from pathlib import Path
from shutil import copyfile
from uuid import uuid4

from scripts import editorial_analysis as editorial
from scripts import review_comparison as compare
from scripts.review_package import ARCHIVES, lines, save, write_csv
from scripts.review_scores import import_reviews
from scripts.semantic_archive import checksum, read, reconcile, require

PACKAGE = Path("runs/m14c1-68aadcb1c55e4c509a1af65b1ea19a01")
REPEAT = Path("runs/m14c1-381fe92eb40c4c7f8b4a739e4d9d3dfd")
REVIEWS = Path("data/reviews/m14c2/segment_review_completed_v1.csv")


def table(path,rows):
    if rows:
        write_csv(path,[{k:json.dumps(v,ensure_ascii=False,sort_keys=True) if isinstance(v,(list,dict)) else v
                        for k,v in row.items()} for row in rows])


def jsonl(path,rows):
    path.write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in rows),encoding="utf8")


def verify_grid(mapping,rows,ids,examples):
    for r in rows:
        i = r["example_id"]
        rid = ids[i,r["text"]]
        item = mapping[rid]
        require((item["source_id"],item["source_revision"],item["english"],item["swahili"])==
                (i,examples[i]["sha256"],r["source"],r["text"]) and r["configuration"] in item["configurations"],
                f"Invalid candidate mapping {rid}")
    require(set(ids.values())==mapping.keys() and sum(len(r["configurations"]) for r in mapping.values())==len(rows),
            "Mapping coverage mismatch")


def verify():
    manifest = read(PACKAGE/"manifest.json")
    require(manifest==read(REPEAT/"manifest.json"),"Package mismatch")
    for folder in (PACKAGE,REPEAT):
        for filename,sha in manifest["files"].items():
            require(checksum(folder/filename)==sha,filename)
    raw,ids,examples,lineage = reconcile(*ARCHIVES[:2])
    require(lineage==manifest["lineage"] and manifest["archives"]==[p.name for p in ARCHIVES],"Lineage mismatch")
    for folder in ARCHIVES[2:]:
        for filename,sha in manifest["diagnostic_sha256"].items():
            require(checksum(folder/filename)==sha,filename)
    mapping = read(PACKAGE/"coordinator/candidate_mapping.json")
    verify_grid(mapping,raw,ids,examples)
    docs = read(PACKAGE/"coordinator/document_mapping.json")
    assessment = import_reviews(PACKAGE/"reviewer/document_review.csv",docs,"document")
    require(all(r["state"]=="unreviewed" for r in assessment["records"].values()),"Document labels found")
    for d in docs.values():
        require(d["english"]==Path("examples/news_story.txt").read_text(encoding="utf8").strip(),"Document order")
        for s in d["segments"]:
            require(mapping[s["review_id"]]["swahili"]==s["swahili"],"Document segment")
    return manifest,raw,examples,mapping,docs


def run(root=Path("runs")):
    require(checksum(REVIEWS)==editorial.SHA,"Authoritative checksum mismatch")
    manifest,raw,examples,mapping,docs = verify()
    assessment = import_reviews(REVIEWS,mapping,"segment")
    meta = editorial.provenance(assessment)
    data = editorial.candidates(assessment,mapping)
    validation = editorial.validation(data,meta)
    sources,queue = editorial.corrections(data,examples,meta)
    metrics,detail = editorial.diagnostic(data)
    metrics.update(provenance=meta, scope="segment-local, development only")
    grid = compare.groups(data)
    sets = compare.subsets(grid)
    cards,ordinal,edits = compare.quality(grid,sets)
    pairs,changes = compare.paired(grid,sets["matched"])
    times = []
    for role,folder,rows in (("primary",ARCHIVES[0],raw),("replication",ARCHIVES[1],lines(ARCHIVES[1]/"predictions.jsonl"))):
        archived = read(folder/"performance_metrics.json")
        for t in compare.timing(rows,sets,role):
            if t["scope"]=="all":
                for k in ("total_s","mean_s","median_s","p95_s","generated_tokens","tokens_per_s","peak_rss","min_available"):
                    require(math.isclose(t[k],archived[t["configuration"]][k],rel_tol=1e-12),k)
            times.append(t)
    out = root/("m14c2-"+uuid4().hex)
    out.mkdir()
    for name in ("inputs","assessments","corrections","diagnostics","quality","post_editing","performance","reviewer"):
        (out/name).mkdir()
    copyfile(REVIEWS,out/"inputs"/REVIEWS.name)
    require(checksum(out/"inputs"/REVIEWS.name)==editorial.SHA,"Input snapshot mismatch")
    save(out/"review_provenance.json",meta)
    save(out/"environment.json",dict(python=platform.python_version(),interpreter=sys.executable,
                                    platform=sys.platform,bits=64 if sys.maxsize>2**32 else 32))
    save(out/"input_validation.json",validation)
    jsonl(out/"assessments/reviewed_candidates.jsonl",data.values())
    scores = [dict(review_id=k,source_id=r["source_id"],configurations=r["configurations"],decision=r["decision"],
                   resolved=r["eligible"],severity=r["severity"],rewrite=r["rewrite"],**r["scores"]) for k,r in data.items()]
    table(out/"assessments/candidate_quality_scores.csv",scores)
    table(out/"assessments/unresolved_reviews.csv",[r for r in scores if not r["resolved"]])
    jsonl(out/"corrections/development_corrections.jsonl",sources)
    table(out/"corrections/editorial_variations.csv",queue)
    table(out/"corrections/terminology_candidates.csv",editorial.terminology(data))
    save(out/"diagnostics/diagnostic_metrics.json",metrics)
    table(out/"diagnostics/category_metrics.csv",[dict(issue=k,**v) for k,v in metrics["by_category"].items()])
    table(out/"diagnostics/severity_analysis.csv",detail)
    for label,name in (("FP","false_positives"),("FN","false_negatives")):
        table(out/"diagnostics"/(name+".csv"),[r for r in detail if r["category_result"]==label])
    for filename,rows in (("configuration_quality_summary",cards),("ordinal_score_distributions",ordinal),
                          ("paired_configuration_comparison",pairs),("severity_transitions",changes)):
        table(out/"quality"/(filename+".csv"),rows)
    table(out/"post_editing/candidate_edit_distances.csv",[
        dict(review_id=i,source_id=r["source_id"],mode=mode,exact=values["exact"],
             **{unit+"_"+k:v for unit in ("char","word") for k,v in values[unit].items()})
        for i,r in data.items() for mode,values in (r["edits"] or {}).items()])
    table(out/"post_editing/configuration_edit_summary.csv",edits)
    table(out/"performance/archived_performance.csv",times)
    table(out/"performance/quality_resource_comparison.csv",compare.combined(cards,edits,times))
    for name in ("document_review.csv","reviewer_instructions.md","scoring_rubric.md"):
        copyfile(PACKAGE/"reviewer"/name,out/"reviewer"/name)
    save(out/"document_evaluation_status.json",dict(variants=len(docs),reviewed=0,
         status="DOCUMENT-LEVEL HUMAN EVALUATION PENDING"))
    (out/"limitations.md").write_text("AI-assisted, personally verified developer review with prior exposure. "
        "No independent gold, publication approval or acceptance. Local flags only. D10 uncertain. "
        "Edit distance measures text differences only. See reports/milestone_01_04c2_review_evaluation.md.",
        encoding="utf8")
    diag = read(ARCHIVES[2]/"diagnostic_manifest.json")
    save(out/"evaluation_manifest.json",dict(run_id=out.name,evaluation_version="M14C2-v1",
         command="python -m scripts.run_review_evaluation",review_source=REVIEWS.as_posix(),
         package=PACKAGE.name,replication_package=REPEAT.name,package_sha256=checksum(PACKAGE/"manifest.json"),
         package_version=manifest["version"],archives=manifest["archives"],lineage=manifest["lineage"],
         rule_version=diag["rule_version"],rules_sha256=diag["rules_sha256"],provenance=meta,subsets=sets,
         session_boundaries={p.name:read(p/"environment.json")["sessions"] for p in ARCHIVES[:2]},
         identical_to_greedy={c:[i for i in g if g[i]["review_id"]==grid[compare.GREEDY][i]["review_id"]]
                              for c,g in grid.items()},
         files={p.relative_to(out).as_posix():checksum(p) for p in out.rglob("*") if p.is_file()}))
    return out


if __name__=="__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(run().as_posix())
