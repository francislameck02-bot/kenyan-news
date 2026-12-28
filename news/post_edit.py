"""Surface edits against developer submissions, separate from translation inference."""
import re
import unicodedata
from statistics import mean, median


def normalize(text):
    marks = str.maketrans("“”‘’", "\"\"''")
    return " ".join(unicodedata.normalize("NFC", text).translate(marks).split())


def words(text):
    return re.findall(r"\d+(?:[.,:]\d+)+|\w+|[^\w\s]", text)


def align(raw, target):
    """Unit-cost Levenshtein, diagonal first, then deletion, then insertion."""
    n, m = len(raw), len(target)
    costs = [list(range(m+1))]
    for i, x in enumerate(raw, 1):
        row = [i]
        prev = costs[-1]
        for j, y in enumerate(target, 1):
            row.append(min(prev[j-1]+(x != y), prev[j]+1, row[-1]+1))
        costs.append(row)
    ops = dict(insertions=0, deletions=0, substitutions=0, unchanged=0)
    i,j = n,m
    while i or j:
        if i and j and costs[i][j] == costs[i-1][j-1]+(raw[i-1] != target[j-1]):
            ops["unchanged" if raw[i-1]==target[j-1] else "substitutions"] += 1
            i -= 1
            j -= 1
        elif i and costs[i][j]==costs[i-1][j]+1:
            ops["deletions"] += 1
            i -= 1
        else:
            ops["insertions"] += 1
            j -= 1
    return dict(**ops, distance=costs[n][m], length=m, ratio=costs[n][m]/m if m else None)


def distances(raw, target):
    result = {}
    for mode,format_text in (("raw",str),("normalized",normalize),
                             ("folded",lambda s:normalize(s).casefold())):
        x,y = format_text(raw),format_text(target)
        result[mode] = dict(exact=x==y, char=align(x,y), word=align(words(x),words(y)))
    return result


def summarize(rows, mode):
    edits = [r["edits"][mode] for r in rows if r.get("edits")]
    n = len(edits)
    exact = sum(r["exact"] for r in edits)
    rewrites = [r["rewrite"] for r in rows if r.get("edits") and r["rewrite"]]
    out = dict(mode=mode, included=n, excluded=len(rows)-n, exact=exact,
               exact_rate=exact/n if n else None, rewrite_n=len(rewrites),
               rewrite_rate=rewrites.count("yes")/len(rewrites) if rewrites else None)
    for unit in ("char","word"):
        values = [r[unit] for r in edits]
        d = [v["distance"] for v in values]
        ratios = [v["ratio"] for v in values if v["ratio"] is not None]
        size = sum(v["length"] for v in values)
        out.update({unit+"_"+k:sum(v[k] for v in values)
                    for k in ("insertions","deletions","substitutions","unchanged","length")})
        out.update({unit+"_mean":mean(d) if d else None, unit+"_median":median(d) if d else None,
                    unit+"_macro":mean(ratios) if ratios else None,
                    unit+"_corpus":sum(d)/size if size else None})
    return out
