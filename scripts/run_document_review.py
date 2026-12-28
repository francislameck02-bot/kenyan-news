"""M1.4C.3A. Offline addendum for the checksum-pinned document submission."""
import argparse
import csv
import json
import stat
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from news.baseline_selection import CONTROL, break_even, compare, frontier
from news.semantic import LEVELS
from scripts.baseline_evidence import EVALUATIONS, canonical, evidence, validate_docs
from scripts.review_package import ARCHIVES, digest, lines, save
from scripts.review_scores import CODES, counts, dimensions, import_reviews
from scripts.run_review_evaluation import PACKAGE, jsonl, table
from scripts.semantic_archive import checksum, read, require

BASELINE = Path("runs/m14c3-de407ad237ec429a970e29685ff7b47f")
SUBMISSION = Path("data/reviews/m14c2/document_review_submitted_v1.csv")
SHA = "39ce20bdfe469913973db715a1d82a5f81fbadb46edd325d0d99e43c3c8d37d8"


def snapshot(source, target, expected):
    content = source.read_bytes()
    require(sha256(content).hexdigest()==expected, "Unexpected submission checksum")
    with target.open("xb") as stream:
        stream.write(content)
    require(checksum(target)==expected, "Snapshot checksum mismatch")
    target.chmod(stat.S_IREAD)


def variants(submitted):
    versions = {}
    by_id = defaultdict(set)
    for rid,rows in submitted.items():
        for row in rows:
            text = row["correct_swahili_translation"]
            require(text.strip(), "Missing corrected document")
            key = digest(text)
            version = versions.setdefault(key,dict(sha256=key,correct_swahili_translation=text,
                                                 rows=[],review_ids=[],preferred=None))
            version["rows"].append(row["csv_row"])
            if rid not in version["review_ids"]:
                version["review_ids"].append(rid)
            by_id[rid].add(key)
    for v in versions.values():
        v["rows"].sort()
    return sorted(versions.values(),key=lambda v:v["rows"][0]),{k:sorted(v) for k,v in by_id.items()}


def diagnostic(records,docs):
    ids = {i for i,r in records.items() if r["eligible"]}
    if not ids:
        return dict(reviewed=0,status="pending")
    human = {(i,c) for i in ids for c,_ in records[i]["errors"]}
    predicted = {(i,CODES[f["category"]]) for i in ids for f in docs[i]["findings"]}
    codes = sorted({c for _,c in human|predicted})
    return dict(reviewed=len(ids),unit="unique full draft",supported_codes=codes,
                candidate=counts({i for i,_ in predicted},{i for i,_ in human},ids),
                category=counts(predicted,human,{(i,c) for i in ids for c in codes}),
                occurrence_precision=None,occurrence_recall=None,
                limitation="Broad category agreement only. No one-to-one occurrence alignment.")


# Analyst cross-references for the pinned submission only. Keep the original issue field.
def topic(fact):
    text = fact.casefold()
    if "water tanks" in text:
        return "tank reference",["D08","D12"],"equipment","Object identity lost between funding and inspection"
    if "antecedent" in text:
        return "unsupported antecedent",["D14"],"extra","Demonstrative presupposes a previously introduced group"
    if "headline" in text:
        return "headline number",["D06","D07"],None,"Singular/plural shift across headline and lead"
    if "administrative labels" in text:
        return "county labels",["D07","D13"],"jurisdiction","Inconsistent labels across two counties"
    if "kwale county" in text:
        return "institution continuity",["D07","D08","D13","D15"],"jurisdiction","Publishing authority may be ambiguous"
    raise ValueError(f"Unclassified submission fact {fact}")


def audit_rows(submitted,docs,grid,warnings):
    rows = []
    for rid,annotations in submitted.items():
        doc = docs[rid]
        cfg = doc["configurations"]
        segments = {s["source_id"]:s for s in doc["segments"]}
        related = [w for w in warnings if w["document"]==rid]
        for a in annotations:
            label,refs,code,effect = topic(a["affected_fact"])
            overlap = {i:segments[i]["review_id"] for i in refs
                       if any(c==code for c,_ in grid[cfg[0]][i]["errors"])}
            # Only the county transition rule fires in this archive. An associated
            # warning does not establish detection of the entire referential chain.
            signals = [w["previous"]+" to "+w["source_example_id"] for w in related
                       if code=="jurisdiction" and w["source_example_id"] in refs]
            fields = {k:a[k] for k in ("csv_row","review_id","issue","human_severity","affected_fact",
                        "source_evidence","target_evidence","comments","proposed_correction")}
            rows.append(dict(**fields,configurations=cfg,derived_topic=label,
                             segments={i:segments[i]["segment_id"] for i in refs},
                             possible_local_overlap=overlap,contextual_effect=effect,
                             related_transition_only=signals,correction_sha256=digest(a["correct_swahili_translation"])))
    return sorted(rows,key=lambda r:r["csv_row"])


def resolution(versions,by_id):
    disputed = [k for k,v in by_id.items() if len(v)>1]
    for kind,category,parts,action in (
        ("date","punctuation",("15 Januari, 2026","15 Januari 2026"),"Choose a house style. Same calendar date."),
        ("briefing","style",("aliwapa walimu maelezo","alitoa maelezo kwa walimu"),"Check oral clarity and recipient."),
        ("time","factual ambiguity and speech",("saa nne na nusu asubuhi (10:30 a.m.)","saa 4:30 asubuhi"),
         "Verify civil 10:30 and spoken convention separately. Keep D10 unresolved."),
        ("selection","grammar and referent",("Bado hatujamchagua","Bado hatujachagua"),
         "Review object agreement for the intended supplier. Both retain pending selection.")):
        choices = {v["sha256"]:next(x for x in parts if x in v["correct_swahili_translation"]) for v in versions}
        yield dict(topic=kind,classification=category,choices=choices,review_ids=disputed,
                   consideration=action,status="unresolved",preferred=None)


def document_cards(records,docs):
    cards = []
    for rid,r in records.items():
        d = docs[rid]
        levels = Counter(l for _,l in r["errors"])
        cards.append(dict(review_id=rid,story_id=d["story_id"],configurations=d["configurations"],
                     **{k:r["scores"].get(k) for k in dimensions("document")},
                     contextual_issues=len(r["errors"]) if r["eligible"] else None,
                     **{k:levels[k] if r["eligible"] else None for k in LEVELS},
                     rewrite=r["rewrite"] or None,editing_seconds=r["seconds"],eligible=r["eligible"]))
    return cards


def document_break_even(base,other,extra):
    avoided = None if not base or not other else int(base=="yes")-int(other=="yes")
    return dict(avoided_document_rewrites=avoided,document_extra_s=extra,
                seconds_per_avoided_document=extra/avoided if avoided and avoided>0 else None)


def comparisons_for_run(grid,matched,docs,cards,profiles):
    doc_ids = [s["source_id"] for s in next(iter(docs.values()))["segments"]]
    story = [i for i in doc_ids if i in matched]
    require(story,"No resolved story segments")
    by_cfg = {c:r for r in cards for c in r["configurations"]}
    require(by_cfg.keys()==grid.keys(),"Missing document assignment")
    comparisons,resources,thresholds = [],[],[]
    full = compare(grid,matched,"matched")
    subset = {r["configuration"]:r for r in compare(grid,story,"story")}
    with (BASELINE/"quality/consolidated_scorecard.csv").open(encoding="utf-8-sig",newline="") as f:
        timing = {(r["run"],r["configuration"]):r for r in csv.DictReader(f) if r["scope"]=="matched"}
    combined = []
    for role,folder in zip(("primary","replication"),ARCHIVES):
        raw = lines(folder/"predictions.jsonl")
        def elapsed(cfg,ids):
            return sum(r["latency_s"] for r in raw if r["configuration"]==cfg and r["example_id"] in ids)
        for s in full:
            c = s["configuration"]
            d = by_cfg[c]
            row = timing[role,c]
            require(d["review_id"]==row["document_id"] and all(float(row[k])==s[k] for k in
                    ("adequacy","factual_accuracy","high","rewrites","raw_word_macro","raw_char_macro")),
                    "Historical comparison mismatch")
            combined.append(s|dict(run=role,mean_s=float(row["mean_s"])))
            if role=="primary":
                for segment in (s,subset[c]):
                    comparisons.append(dict(configuration=c,document_id=d["review_id"],scope=segment["scope"],
                        segment_n=segment["n"],story_exclusions=sorted(set(doc_ids)-set(story)),
                        segment_rewrites=segment["rewrites"],document_rewrite=d["rewrite"],
                        **{"segment_"+k:segment[k] for k in dimensions("segment")},
                        **{"document_"+k:d[k] for k in dimensions("document")}))
            total = elapsed(c,doc_ids)
            resources.append(dict(run=role,configuration=c,profile_fingerprint=profiles[c]["fingerprint"],
                segment_n=s["n"],segment_factual=s["factual_accuracy"],segment_high=s["high"],
                segment_mean_s=row["mean_s"],segment_word_ratio=s["raw_word_macro"],
                story_n=len(doc_ids),story_sum_inference_s=total,**d))
            b = next(x for x in full if x["configuration"]==CONTROL)
            if c!=CONTROL:
                segment = break_even(float(row["delta_s"]),s["n"],b["rewrites"],s["rewrites"])
                thresholds.append(dict(run=role,configuration=c,**{"segment_"+k:v for k,v in segment.items()},
                    **document_break_even(by_cfg[CONTROL]["rewrite"],d["rewrite"],total-elapsed(CONTROL,doc_ids))))
    with (BASELINE/"decision/pareto_frontier.csv").open(encoding="utf-8-sig",newline="") as f:
        previous = [json.loads(r["frontier"]) for r in csv.DictReader(f)]
    require(previous==[r["frontier"] for r in frontier(combined)[0]],"Pareto mismatch")
    return comparisons,resources,thresholds


def run(root=Path("runs"),source=SUBMISSION):
    require(checksum(source)==SHA,"Document review checksum mismatch")
    historic = canonical(BASELINE,"selection_manifest.json")
    m,grid,examples,docs,profiles,_ = evidence()
    require(historic["evaluation"]==m and historic["profiles"]==profiles and
            historic["evaluation_sha256"]==checksum(EVALUATIONS[0]/"evaluation_manifest.json"),"Lineage mismatch")
    warnings = validate_docs(docs,grid,examples)
    a = import_reviews(source,docs,"document")
    require(a.get("schema")=="document-editorial-v1" and a["file_sha256"]==SHA,"Invalid document submission")
    records,submitted = a["records"],a["submitted"]
    require(a["identity"]==dict(reviewer_id="sw_reviewer_01",annotation_version="v1")
            and all(r["eligible"] and r["rewrite"] for r in records.values()),"Incomplete or unexpected reviewer")
    versions,by_id = variants(submitted)
    cards = document_cards(records,docs)
    audit = audit_rows(submitted,docs,grid,warnings)
    metrics = diagnostic(records,docs)
    metrics.update(warning_count=len(warnings),warnings=warnings,
                   reviewer_topics=Counter(r["derived_topic"] for r in audit),
                   interpretation="County transitions only. No warning specifically tests cross-sentence "
                   "tank identity, missing antecedents or headline number agreement.")
    comparisons,resources,thresholds = comparisons_for_run(grid,m["subsets"]["matched"],docs,cards,profiles)
    provenance = dict(**a["identity"],reviewer_role="project_developer",dataset_split="development",
        prior_exposure_to_model_results=True,ai_assistance=None,personal_verification=None,
        independent_review=False,independent_gold_reference=False,publication_approved=False,
        eligible_for_final_acceptance=False,agreement=None)
    validation = dict(rows=len(audit),variants=len(docs),distinct_raw=len({d["swahili"] for d in docs.values()}),
        stories=len({d["english"] for d in docs.values()}),configuration_assignments=len(grid),
        scored=sum(r["eligible"] for r in records.values()),positive=sum(bool(r["errors"]) for r in records.values()),
        rewrite=sum(r["rewrite"]=="yes" for r in records.values()),timed=sum(r["seconds"] is not None for r in records.values()),
        severity={l:sum(x["human_severity"]==l for x in audit) for l in LEVELS},
        categories=Counter(x["issue"] for x in audit),topics=Counter(x["derived_topic"] for x in audit),
        corrections=len(versions),correction_rows=[v["rows"] for v in versions],
        within_id_variants=[i for i,v in by_id.items() if len(v)>1])
    out = root/("m14c3a-"+uuid4().hex)
    out.mkdir()
    snapshot(source,out/SUBMISSION.name,SHA)
    save(out/"document_input_manifest.json",dict(source=source.as_posix(),sha256=SHA,package=PACKAGE.name,
         segment_evaluation=EVALUATIONS[0].name,baseline=BASELINE.name,
         baseline_manifest_sha256=checksum(BASELINE/"selection_manifest.json"),historical_lineage=historic))
    save(out/"document_review_provenance.json",provenance)
    save(out/"input_validation.json",validation)
    save(out/"extended_schema_validation.json",dict(schema=a["schema"],columns=len(next(iter(submitted.values()))[0])-1,
         exact_text_except_crlf=True,source_revisions_verified=True,document_mapping_verified=True))
    save(out/"document_configuration_mapping.json",{i:dict(**d,editorial_versions=by_id[i]) for i,d in docs.items()})
    table(out/"document_quality_summary.csv",cards)
    table(out/"contextual_error_analysis.csv",audit)
    save(out/"contextual_diagnostic_metrics.json",metrics)
    jsonl(out/"editorial_document_variants.jsonl",versions)
    table(out/"document_editorial_resolution.csv",list(resolution(versions,by_id)))
    table(out/"segment_document_comparison.csv",comparisons)
    table(out/"updated_quality_resource_comparison.csv",resources)
    table(out/"updated_break_even_analysis.csv",thresholds)
    save(out/"updated_baseline_decision.json",dict(method="Analyst decision for this development submission",
        default=CONTROL,control=CONTROL,segment_candidate="beam_5",document_comparator="beam_3",
        document_winner=None,document_approval=False,seconds_per_avoided_document_rewrite=None,
        reason="Beam 3 and 5 tie on all document scores. "
        "All variants require rewriting. No document rewrite advantage. Independent evaluation pending."))
    (out/"remaining_research_gaps.md").write_text("One story, no measured editing time or independent assessment. "
        "Resolve editorial variants and test reference continuity on additional stories. "
        "See reports/milestone_01_04c3a_document_review.md.",encoding="utf8")
    save(out/"reproducibility_manifest.json",dict(run_id=out.name,version="M14C3A-v1",python=sys.version,
         files={p.name:checksum(p) for p in out.iterdir()}))
    return out


if __name__=="__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(run().as_posix())
