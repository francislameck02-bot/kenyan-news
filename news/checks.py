"""Review signals only. No edits or automatic factual judgments."""
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Thresholds:
    min_ratio: float = 0.4
    max_ratio: float = 2.5
    copy_words: int = 4
    ngram: int = 2
    repetitions: int = 3


def numbers(text):
    # Compare clock components without treating English dotted time as a decimal.
    text = re.sub(r"\b(\d{1,2})\.(\d{2})(?=\s*[ap]\.?m\.?)", r"\1:\2", text, flags=re.I)
    values, percentages = Counter(), Counter()
    for m in re.finditer(r"\d{1,3}(?:[,\u00a0 ]\d{3})+(?:\.\d+)?|\d+(?:[.,]\d+)?", text):
        raw = m.group().replace(" ", "").replace("\u00a0", "")
        value = Decimal(raw.replace(",", "") if re.search(r",\d{3}", raw)
                        else raw.replace(",", "."))
        values[value] += 1
        if (re.match(r"\s*(?:%|percent\b|per cent\b|asilimia\b)", text[m.end():], re.I)
                or re.search(r"\basilimia\s*$", text[:m.start()], re.I)):
            percentages[value] += 1
    return values, percentages


def review(source, target, thresholds=Thresholds(), *, check_percentages=True):
    if not target or not target.strip():
        return ["empty_output"]
    flags = []
    words = re.findall(r"\w+", target.casefold())
    if len(words) >= thresholds.copy_words and words == re.findall(r"\w+", source.casefold()):
        flags.append("source_copy")
    if any(words[i:i+n] == words[i+n:i+2*n] for n in range(2, 6)
           for i in range(len(words) - 2*n + 1)):
        flags.append("repeated_phrase")
    n = thresholds.ngram
    grams = Counter(tuple(words[i:i+n]) for i in range(len(words) - n + 1))
    if max(grams.values(), default=0) >= thresholds.repetitions:
        flags.append("repeated_ngram")
    before, percent = numbers(source)
    after, translated_percent = numbers(target)
    if before - after:
        flags.append("number_missing")
    if after - before:
        flags.append("number_added")
    if check_percentages and percent != translated_percent:
        flags.append("percentage_changed")
    if not thresholds.min_ratio <= len(target) / max(1, len(source)) <= thresholds.max_ratio:
        flags.append("length_ratio")
    return flags


def audit(expected, rows):
    ids = Counter(row["segment_id"] for row in rows)
    issues = {key: "duplicate_id" for key, count in ids.items() if count > 1}
    for key in expected:
        if not ids[key]:
            issues[key] = "missing_segment"
    return issues
