"""Development-only evidence. Never select an editorial target by frequency."""
from collections import Counter, defaultdict
from news.post_edit import distances
from news.semantic import LEVELS
from scripts.review_scores import CODES, metrics, ratio
from scripts.semantic_archive import require

SHA = "593bb19b7e685436248997072f0ea55516f678265076725aa9b8b1de63724264"
METHOD = "ai_assisted_human_verified"


def provenance(assessment):
    require(assessment["file_sha256"]==SHA, "Review checksum mismatch")
    identity = assessment["identity"]
    require(identity.get("reviewer_id")=="sw_reviewer_01" and identity.get("annotation_version")
            and assessment.get("submitted")
            and all(r["reviewer_id"] and r["annotation_version"] for rows in assessment["submitted"].values()
                    for r in rows), "Missing or unexpected reviewer metadata")
    return dict(**identity, reviewer_role="project_developer", evaluation_method=METHOD, ai_assistance=True,
                personal_verification=True, independent_review=False, prior_exposure_to_model_results=True,
                dataset_split="development", independent_gold_reference=False, publication_approved=False,
                eligible_for_development_analysis=True, eligible_for_final_acceptance=False,
                reviewer_agreement=None, source_file_checksum=SHA)


def strongest(levels):
    return max(levels, key=LEVELS.index, default="none")


def candidates(assessment,mapping):
    data = {}
    for rid,item in mapping.items():
        record = assessment["records"][rid]
        rows = assessment["submitted"][rid]
        forms = list(dict.fromkeys(r["correct_swahili_translation"] for r in rows
                                   if r["correct_swahili_translation"].strip()))
        complete = all(r["correct_swahili_translation"].strip() for r in rows)
        edits = distances(item["swahili"],forms[0]) if complete and len(forms)==1 else None
        data[rid] = dict(**item,**record,review_id=rid,annotations=rows,corrections=forms,edits=edits,
                         decision=rows[0]["error_present"],severity=strongest(l for _,l in record["errors"]))
    return data


def variation(forms):
    joined = " ".join(forms)
    if "asubuhi" in joined:
        return ("Clock notation and briefing verb", "Listener may infer the wrong hour",
                "Confirm civil time and spoken convention before narration")
    if "matanki" in joined and "matangi" in joined:
        return ("Water-storage terminology","Possible inconsistency across the story",
                "Agree a consistent local term with a bilingual editor")
    if "siku" in joined:
        return ("Forecast window phrasing","Check duration versus time within the window",
                "Confirm intended forecast scope and idiom")
    return ("Alternate submissions","Meaning may differ","Compare in context")


def corrections(data,examples,meta):
    sources,queue = [],[]
    for i,x in examples.items():
        group = {k:r for k,r in data.items() if r["source_id"]==i}
        forms = list(dict.fromkeys(v for r in group.values() for v in r["corrections"]))
        conflicts = [k for k,r in group.items() if len(r["corrections"])>1]
        missing = [k for k,r in group.items() if not r["edits"] and k not in conflicts]
        state = ("conflicting_candidate_corrections" if conflicts else "pending_editorial_resolution" if missing
                 else "multiple_submitted_variants" if len(forms)>1 else "single_submitted_correction")
        item = dict(source_id=i,story_id=x["story_id"],segment_id=x["segment_id"],paragraph_id=x["paragraph_id"],
                    source_revision=x["sha256"],english=x["source"],review_ids=list(group),
                    candidate_configurations={k:r["configurations"] for k,r in group.items()},
                    candidate_corrections={k:r["corrections"] for k,r in group.items()},
                    preferred_swahili=None,alternative_swahili=forms,correction_status=state,
                    correction_revision="developer-postedit-v1",review_method=METHOD,
                    unresolved_variations=len(forms)>1,conflicts=conflicts,missing=missing,
                    editorial_notes={k:[a["comments"] for a in r["annotations"]] for k,r in group.items()},
                    **meta)
        sources.append(item)
        if conflicts or missing or len(forms)>1:
            difference,risk,action = variation(forms)
            queue.append(dict(source_id=i,english=x["source"],review_ids=list(group),alternatives=forms,
                              difference=difference,possible_consequence=risk,consideration=action,status=state))
    return sources,queue


def terminology(data):
    groups = defaultdict(list)
    for r in data.values():
        for a in r["annotations"]:
            if a["issue"]:
                groups[a["issue"]].append((r,a))
    output = []
    for code,items in sorted(groups.items()):
        ids = sorted({r["source_id"] for r,a in items})
        for i in ids:
            group = [(r,a) for r,a in items if r["source_id"]==i]
            def distinct(key):
                return list(dict.fromkeys(a[key] for r,a in group))
            cfg = sorted({c for r,a in group for c in r["configurations"]})
            output.append(dict(concept_id=code, source_id=i, sources_for_issue=len(ids),
                               english_source=group[0][0]["english"],review_ids=sorted({r["review_id"] for r,a in group}),
                               occurrences=len(group), candidates=len({r["review_id"] for r,a in group}),
                               configurations=cfg, english_evidence=distinct("source_evidence"),
                               machine_evidence=distinct("target_evidence"), editorial_forms=distinct("correct_swahili_translation"),
                               severity=distinct("human_severity"),status=distinct("error_present"),notes=distinct("affected_fact"),
                               method=METHOD,editorial_status="provisional development only"))
    return output


def diagnostic(data):
    result = metrics(data,data)
    high = {"any":0,"relevant":0,"relevant_high":0}
    n = 0
    details = []
    for i,r in data.items():
        if not r["eligible"]:
            continue
        human,auto = defaultdict(list),defaultdict(list)
        for code,l in r["errors"]:
            human[code].append(l)
        for f in r["findings"]:
            require(f["rule_id"]!="conflict" and f["context_evidence"] is None,"Context leakage")
            auto[CODES[f["category"]]].append(f["severity"])
        severe = {c for c in human if strongest(human[c]) in LEVELS[-2:]}
        if severe:
            n += 1
            high["any"] += bool(auto)
            high["relevant"] += bool(severe & auto.keys())
            high["relevant_high"] += any(strongest(auto[c]) in LEVELS[-2:] for c in severe & auto.keys())
        for c in sorted(human.keys() | auto.keys()):
            details.append(dict(review_id=i,source_id=r["source_id"],issue=c,
                                human=strongest(human.get(c,[])),automated=strongest(auto.get(c,[])),
                                category_result="FP" if c not in human else "FN" if c not in auto else "TP",
                                candidate_result="FP" if not human else "FN" if not auto else "TP"))
    result["high_candidates"] = {k:dict(detected=v,total=n,recall=ratio(v,n)) for k,v in high.items()}
    return result,details


def validation(data,meta):
    rows = [a for r in data.values() for a in r["annotations"]]
    last = max(rows,key=lambda a:a["csv_row"])
    resolved = [r for r in data.values() if r["eligible"]]
    return dict(**meta,schema="segment-editorial-v1",annotation_rows=len(rows),review_ids=len(data),sources=len({r["source_id"] for r in data.values()}),
                predictions=sum(len(r["configurations"]) for r in data.values()),
                populated=sum(bool(a["correct_swahili_translation"].strip()) for a in rows),
                formulations=len({a["correct_swahili_translation"] for a in rows if a["correct_swahili_translation"]}),
                decisions=Counter(r["decision"] for r in data.values()),resolved=len(resolved),
                scored=sum(len(r["scores"])==7 for r in data.values()),confirmed=sum(len(r["errors"]) for r in resolved),
                severity=Counter(r["severity"] for r in resolved), editing_times=sum(r["seconds"] is not None for r in data.values()),
                rewrites=Counter(r["rewrite"] for r in data.values()),last_row=last,
                correction_conflicts=[i for i,r in data.items() if len(r["corrections"])>1],
                missing_corrections=[a["csv_row"] for a in rows if not a["correct_swahili_translation"].strip()],
                proposal_differences=[a["csv_row"] for a in rows if a["proposed_correction"]
                                      and a["proposed_correction"]!=a["correct_swahili_translation"]])
