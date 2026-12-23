"""Matched descriptive comparisons, with archived performance only."""
from collections import Counter, defaultdict
from statistics import mean, median
import math

from news.post_edit import summarize
from scripts.review_scores import BASE, ratio
from scripts.semantic_archive import require

GREEDY = "greedy_baseline"


def groups(data):
    result = defaultdict(dict)
    for r in data.values():
        for c in r["configurations"]:
            require(r["source_id"] not in result[c],"Duplicate assignment")
            result[c][r["source_id"]] = r
    return result


def subsets(grid):
    common = set.intersection(*(set(g) for g in grid.values()))
    return dict(all=sorted(common),matched=sorted(i for i in common if all(g[i]["eligible"] for g in grid.values())),
                shared_target=sorted(i for i in common if all(g[i]["edits"] for g in grid.values())
                                     and len({g[i]["corrections"][0] for g in grid.values()})==1))


def quality(grid,sets):
    cards,ordinal,edits = [],[],[]
    for cfg,g in grid.items():
        for scope,ids in sets.items():
            rows = [g[i] for i in ids]
            for mode in ("raw","normalized","folded"):
                edits.append(dict(configuration=cfg,scope=scope,**summarize(rows,mode)))
            if scope=="shared_target":
                continue
            resolved = [r for r in rows if r["eligible"]]
            errors = [c for r in resolved for c,l in r["errors"]]
            any_error = sum(bool(r["errors"]) for r in resolved)
            rewrite = Counter(r["rewrite"] for r in resolved if r["rewrite"])
            times = [r["seconds"] for r in resolved if r["seconds"] is not None]
            stats = dict(configuration=cfg,scope=scope,requested=len(sets["all"]),available=len(g),
                         scored=sum(len(r["scores"])==len(BASE) for r in rows),resolved=len(resolved),
                         excluded={i:g[i]["decision"] for i in g if not g[i]["eligible"]},
                         errors=any_error,error_rate=ratio(any_error,len(resolved)),annotations=len(errors),
                         high=sum(any(l=="HIGH" for c,l in r["errors"]) for r in resolved),
                         critical=sum(r["severity"]=="CRITICAL" for r in resolved),categories=dict(Counter(errors)),
                         rewrite= rewrite["yes"],rewrite_n=rewrite.total(),rewrite_rate=ratio(rewrite["yes"],rewrite.total()),
                         timed=len(times),mean_seconds=mean(times) if times else None,median_seconds=median(times) if times else None)
            for key in BASE:
                values = [r["scores"][key] for r in rows if key in r["scores"]]
                stats[key] = mean(values) if values else None
                stats[key+"_median"] = median(values) if values else None
                ordinal.append(dict(configuration=cfg,scope=scope,dimension=key,n=len(values),
                                    **{"score_"+str(i):values.count(i) for i in range(1,6)}))
            cards.append(stats)
    return cards,ordinal,edits


def paired(grid,ids):
    pairs,changes = [],[]
    for cfg,g in grid.items():
        if cfg==GREEDY:
            continue
        deltas = defaultdict(list)
        for i in ids:
            a,b = grid[GREEDY][i],g[i]
            def serious(r):
                return {c for c,l in r["errors"] if l in ("HIGH","CRITICAL")}
            diff = {k:b["scores"][k]-a["scores"][k] for k in BASE}
            for k,v in diff.items():
                deltas[k].append(v)
            changes.append(dict(configuration=cfg,source_id=i,greedy_id=a["review_id"],candidate_id=b["review_id"],
                                identical=a["swahili"]==b["swahili"],before=a["severity"],after=b["severity"],
                                new_serious=sorted(serious(b)-serious(a)),resolved_serious=sorted(serious(a)-serious(b)),
                                rewrite_before=a["rewrite"],rewrite_after=b["rewrite"],**diff))
        for k,d in deltas.items():
            pairs.append(dict(configuration=cfg,dimension=k,n=len(d),improved=sum(v>0 for v in d),
                              tied=d.count(0),regressed=sum(v<0 for v in d),mean_delta=mean(d),median_delta=median(d)))
    return pairs,changes


def timing(rows,sets,run):
    results = []
    grid = defaultdict(dict)
    for r in rows:
        require(isinstance(r.get("latency_s"),(int,float)) and math.isfinite(r["latency_s"])
                and r["latency_s"]>0, "Invalid timing")
        require(r["example_id"] not in grid[r["configuration"]], "Duplicate timing")
        grid[r["configuration"]][r["example_id"]] = r
    for scope in ("all","matched"):
        ids = sets[scope]
        require(ids and GREEDY in grid and set(ids)<=grid[GREEDY].keys(),"Missing baseline timings")
        baseline = sum(grid[GREEDY][i]["latency_s"] for i in ids)
        for c,g in grid.items():
            require(all(i in g for i in ids),"Missing timing")
            selected = [g[i] for i in ids]
            times = sorted(r["latency_s"] for r in selected)
            tokens = sum(r["generated_tokens"] for r in selected)
            total = sum(times)
            results.append(dict(run=run,configuration=c,scope=scope,completed=len(times),mean_s=mean(times),
                                median_s=median(times),p95_s=times[math.ceil(.95*len(times))-1],total_s=total,
                                generated_tokens=tokens,tokens_per_s=tokens/total,delta_s=total-baseline,
                                extra_mean_s=(total-baseline)/len(ids),relative=total/baseline,
                                peak_rss=max(r["peak_rss"] for r in selected),
                                min_available=min(r["min_available"] for r in selected),
                                sessions=dict(Counter(r["session_id"] for r in selected))))
    return results


def combined(cards,edits,times):
    index = {(r["configuration"],r["scope"]):r for r in cards}
    raw = {(r["configuration"],r["scope"]):r for r in edits if r["mode"]=="raw"}
    return [t | index[key] | dict(word_macro=raw[key]["word_macro"],char_macro=raw[key]["char_macro"])
            for t in times if (key:=(t["configuration"],t["scope"])) in index]
