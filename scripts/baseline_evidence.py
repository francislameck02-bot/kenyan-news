"""Reconcile private development evidence without modifying the source packages."""
import json
from pathlib import Path
from shutil import copyfile

from news.decoding_profiles import load_profiles
from scripts import editorial_analysis as editorial
from scripts.review_comparison import groups, subsets
from scripts.review_package import ARCHIVES, digest, lines, rendered, save
from scripts.review_scores import dimensions, import_reviews, metrics
from scripts.run_review_evaluation import PACKAGE, REVIEWS, table, verify
from scripts.semantic_archive import checksum, read, require

EVALUATIONS = [Path("runs")/("m14c2-"+x) for x in (
    "11793b5549654853830dc7eac0a4bbbd","7de3df0621b14c718fa5d489f8303a49","ed2675f7dff5426b92f2a3f2b1a4fdc0")]
WORKING = REVIEWS.with_name("document_review_completed_v1.csv")


def canonical(folder, filename):
    manifest = read(folder/filename)
    require(manifest.pop("run_id")==folder.name,"Run ID mismatch")
    for name,sha in manifest["files"].items():
        require(checksum(folder/name)==sha,name)
    return manifest


def evidence(evaluations=EVALUATIONS):
    require(len({p.resolve() for p in evaluations})==3,"Expected three different runs")
    checks = [canonical(p,"evaluation_manifest.json") for p in evaluations]
    m = checks[0]
    require(all(v==m for v in checks),"M1.4C.2 manifest mismatch")
    package,raw,examples,mapping,docs = verify()
    require(m["package"]==PACKAGE.name and m["package_sha256"]==checksum(PACKAGE/"manifest.json")
            and m["lineage"]==package["lineage"] and checksum(REVIEWS)==editorial.SHA,"Lineage mismatch")
    primary = evaluations[0]
    assessment = import_reviews(REVIEWS,mapping,"segment")
    provenance = editorial.provenance(assessment)
    require(provenance==m["provenance"],"Review provenance")
    data = {r["review_id"]:r for r in lines(primary/"assessments/reviewed_candidates.jsonl")}
    require(data==json.loads(json.dumps(editorial.candidates(assessment,mapping))),"Candidate evidence changed")
    validation = editorial.validation(data,provenance)
    require(validation==read(primary/"input_validation.json"),"Validation mismatch")
    scores = editorial.diagnostic(data)[0]
    archived = read(primary/"diagnostics/diagnostic_metrics.json")
    require(all(archived[k]==v for k,v in scores.items()),"Diagnostic metrics mismatch")
    grid = groups(data)
    profiles = load_profiles()
    settings = read(ARCHIVES[0]/"decoding_configs.json")
    require(grid.keys()==profiles.keys()==settings.keys() and subsets(grid)==m["subsets"],"Profile coverage")
    for c,p in profiles.items():
        require(grid[c].keys()==examples.keys() and all(settings[c][k]==v for k,v in p["effective"].items()),
                f"Profile or source mismatch {c}")
        require((m["lineage"]["primary"]["model"],m["lineage"]["primary"]["revision"])==
                (p["model"],p["revision"]),"Model mismatch")
    return m,grid,examples,docs,profiles,validation


def document_scores(template,path,docs):
    original = import_reviews(template,docs,"document")
    require(all(r["state"]=="unreviewed" for r in original["records"].values()),"Expected blank template")
    supplied = path is not None and path.is_file()
    result = import_reviews(path,docs,"document") if supplied else original
    records = result["records"]
    count = sum(r["eligible"] for r in records.values())
    status = dict(variants=len(docs),stories=len({d["story_id"] for d in docs.values()}),reviewed=count,
                  coverage=count/len(docs),identity=result["identity"],independence=None,assistance=None,
                  submitted_sha256=result["file_sha256"] if supplied else None,
                  status="DOCUMENT-LEVEL HUMAN EVALUATION PENDING" if not count else
                         "partial coverage" if count<len(docs) else "assessed, provenance requires confirmation")
    cards = []
    for rid,d in docs.items():
        r = records[rid]
        cards.append(dict(review_id=rid,configurations=d["configurations"],state=r["state"],eligible=r["eligible"],
                          **{k:r["scores"].get(k) for k in dimensions("document")},
                          contextual_errors=r["errors"] if r["eligible"] else None,
                          automated_warnings=len(d["findings"]),rewrite=r["rewrite"] or None))
    return status,cards,metrics(records,docs)


def validate_docs(docs,grid,examples):
    seen = set()
    warnings = []
    scope = read(PACKAGE/"coordinator/diagnostic_scope.json")
    archived = {(r["source_id"],r["configuration"]):r["findings"] for r in scope["contextual"]}
    for rid,d in docs.items():
        pieces = d["segments"]
        require([p["source_id"] for p in pieces]==[i for i,x in examples.items() if x["story_id"]==d["story_id"]]
                and rendered(pieces,"english")==d["english"] and rendered(pieces,"swahili")==d["swahili"]
                and digest(d["english"])==d["source_revision"],"Story order or revision")
        require([f for p in pieces for f in p["findings"]]==d["findings"],"Document warning mismatch")
        for cfg in d["configurations"]:
            require(cfg in grid and cfg not in seen,"Document configuration")
            seen.add(cfg)
            for p in pieces:
                i = p["source_id"]
                candidate = grid[cfg][i]
                require(all(candidate[k]==p[k] for k in ("english","swahili","review_id","segment_id","source_revision"))
                        and p["findings"]==archived.get((i,cfg),[]),"Context mapping mismatch")
        earlier = {}
        for p in pieces:
            for f in p["findings"]:
                require(f["context_evidence"] in earlier and all(p[field][slice(*f[side+"_span"])]==f[side+"_evidence"]
                        for field,side in (("english","source"),("swahili","target"))),"Warning evidence")
                warnings.append(dict(document=rid,configurations=d["configurations"],previous=earlier[f["context_evidence"]],
                                     **f))
            earlier[p["swahili"]] = p["source_id"]
    require(seen==grid.keys(),"Missing document mapping")
    return warnings


def documents(out,path,docs,grid,examples):
    template = EVALUATIONS[0]/"reviewer/document_review.csv"
    require(checksum(template)==checksum(PACKAGE/"reviewer/document_review.csv"),"Template mismatch")
    status,cards,scores = document_scores(template,path,docs)
    warnings = validate_docs(docs,grid,examples)
    if status["submitted_sha256"]:
        copyfile(path,out/"document_input.csv")
        require(checksum(out/"document_input.csv")==status["submitted_sha256"],"Document snapshot changed")
    save(out/"document_evaluation_status.json",status)
    save(out/"contextual_diagnostic_metrics.json",scores)
    save(out/"document_mapping_validation.json",dict(configurations=len(grid),variants=len(docs),
         warnings=len(warnings),expanded_warnings=sum(len(r["configurations"]) for r in warnings),
         order_revision_spans_verified=True))
    table(out/"document_quality_summary.csv",cards)
    table(out/"contextual_error_analysis.csv",warnings)
    return status,{c:r for r in cards for c in r["configurations"]}
