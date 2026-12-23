"""Descriptive comparisons only. No automatic profile promotion."""
from itertools import permutations
from statistics import mean, median

from .post_edit import summarize
from .semantic import LEVELS

CONTROL = "greedy_baseline"
DIMS = ("adequacy","factual_accuracy","fluency","terminology","news_register","completeness","additions")
QUALITY = dict(factual_accuracy=1,adequacy=1,fluency=1,terminology=1,completeness=1,
               news_register=1,additions=1,high_rate=-1,rewrite_rate=-1)


def summary(g, ids):
    if not ids or len(set(ids))!=len(ids) or any(i not in g for i in ids):
        raise ValueError("Empty, duplicated or missing source")
    rows = [g[i] for i in ids]
    resolved = [r for r in rows if r["eligible"]]
    n = len(resolved)
    high = sum(any(l=="HIGH" for _,l in r["errors"]) for r in resolved)
    rewrites = [r["rewrite"] for r in resolved if r["rewrite"]]
    out = dict(n=len(ids), resolved=n, excluded=[i for i in ids if not g[i]["eligible"]],
               errors=sum(bool(r["errors"]) for r in resolved), high=high, high_rate=high/n if n else None,
               critical=sum(r["severity"]=="CRITICAL" for r in resolved),
               issues=sum(len(r["errors"]) for r in resolved), rewrites=rewrites.count("yes") if len(rewrites)==n else None,
               rewrite_rate=rewrites.count("yes")/n if n and len(rewrites)==n else None)
    for k in DIMS:
        values = [r["scores"][k] for r in rows]
        out[k],out[k+"_median"] = mean(values),median(values)
    for mode in ("raw","normalized","folded"):
        out.update({mode+"_"+k:v for k,v in summarize(rows,mode).items() if k not in ("mode","rewrite_rate","rewrite_n")})
    return out


def compare(grid, ids, label):
    cards = {k:summary(g,ids) for k,g in grid.items()}
    base = cards[CONTROL]
    for name,r in cards.items():
        for k in ("factual_accuracy","adequacy","high_rate","rewrite_rate","raw_word_macro","raw_char_macro"):
            r[k+"_delta"] = round(r[k]-base[k],12) if None not in (r[k],base[k]) else None
        r.update(configuration=name,scope=label)
    return list(cards.values())


def sensitivity(grid, ids):
    if len(ids)<2 or any(not g[i]["eligible"] for g in grid.values() for i in ids):
        raise ValueError("Need at least two matched resolved sources")
    full = compare(grid,ids,"matched")
    loo = [row for omit in ids for row in compare(grid,[i for i in ids if i!=omit],omit)]
    for r in loo:
        ref = next(b for b in full if b["configuration"]==r["configuration"])
        r["changed_directions"] = [k for k,v in ref.items() if k.endswith("_delta")
                                   and v is not None and r[k] is not None
                                   and ((v>0)-(v<0))!=((r[k]>0)-(r[k]<0))]
    stats = []
    for base in full:
        name = base["configuration"]
        group = [r for r in loo if r["configuration"]==name]
        for key in ("factual_accuracy_delta","adequacy_delta","high_rate_delta","rewrite_rate_delta","raw_word_macro_delta"):
            values = [r[key] for r in group]
            if None in values:
                continue
            impact = max(abs(v-base[key]) for v in values)
            stats.append(dict(configuration=name,metric=key,full=base[key],minimum=min(values),maximum=max(values),
                         median=median(values),positive=sum(v>0 for v in values),ties=values.count(0),
                         negative=sum(v<0 for v in values),greatest_influence=[r["scope"] for r in group
                         if abs(abs(r[key]-base[key])-impact)<1e-10]))
    return loo,stats


def transition(a,b):
    def level(r):
        if not r["eligible"]:
            return "UNCERTAIN" if r["decision"]=="uncertain" else "UNREVIEWED"
        if r["errors"] and r["severity"] not in LEVELS:
            return "UNKNOWN"
        return r["severity"].upper()
    x,y = level(a),level(b)
    states = ("NONE",*LEVELS)
    known = x in states and y in states
    def codes(r):
        return {c for c,l in r["errors"] if l in ("HIGH","CRITICAL")}
    left,right = codes(a),codes(b)
    return dict(before=x,after=y,change=("unresolved" if not known else "unchanged" if x==y else
                "improved" if states.index(y)<states.index(x) else "regressed"),
                introduced=sorted(right-left) if known else None,resolved=sorted(left-right) if known else None,
                persistent=sorted(left&right) if known else None, before_errors=a["errors"],after_errors=b["errors"],
                rewrite_before=a["rewrite"],rewrite_after=b["rewrite"],
                factual_delta=b["scores"]["factual_accuracy"]-a["scores"]["factual_accuracy"],
                adequacy_delta=b["scores"]["adequacy"]-a["scores"]["adequacy"],
                word_delta=b["edits"]["raw"]["word"]["ratio"]-a["edits"]["raw"]["word"]["ratio"])


def break_even(extra,n,base,other):
    avoided = base-other if None not in (base,other) else None
    return dict(extra_seconds=extra,avoided=avoided,per_sample=max(0,extra),
                per_source=max(0,extra)/n if n else None,
                per_avoided=extra/avoided if avoided and avoided>0 else None,
                interpretation="faster observed" if extra<0 else "missing evidence" if avoided is None
                else "hypothetical threshold" if avoided>0 else "no rewrite advantage")


def dominates(a,b,directions,tolerance=0):
    if any(a.get(k) is None or b.get(k) is None for k in directions):
        return None
    gains = [((a[k]-b[k])*sign,tolerance if k=="mean_s" else 0) for k,sign in directions.items()]
    return all(d>=-eps for d,eps in gains) and any(d>eps for d,eps in gains)


def frontier(rows):
    comparisons,results = [],[]
    for run in ("primary","replication"):
        cards = {r["configuration"]:r for r in rows if r["run"]==run}
        for view,cost in (("quality",{}),("latency",{"mean_s":-1}),("editing",{"raw_word_macro":-1}),
                          ("combined",{"mean_s":-1,"raw_word_macro":-1})):
            for eps in ([0,0.5] if "mean_s" in cost else [0]):
                spec = QUALITY | cost
                meta = dict(run=run,view=view,tolerance_s=eps)
                eligible = [c for c,r in cards.items() if all(r.get(k) is not None for k in spec)]
                dominated = set()
                for a,b in permutations(eligible,2):
                    wins = dominates(cards[a],cards[b],spec,eps)
                    comparisons.append(dict(**meta,a=a,b=b,dominates=wins))
                    if wins:
                        dominated.add(b)
                results.append(dict(**meta,frontier=sorted(set(eligible)-dominated),
                                    excluded=sorted(set(cards)-set(eligible)),objectives=spec))
    return results,comparisons


def equivalent(grid,ids):
    groups = {}
    for name,g in grid.items():
        signature = tuple(g[i]["swahili"] for i in ids)
        groups.setdefault(signature,[]).append(name)
    return [sorted(v) for v in groups.values()]
