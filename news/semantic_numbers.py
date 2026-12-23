"""Typed, occurrence-preserving quantities for English and Swahili."""
import re
from dataclasses import dataclass, asdict
from decimal import Decimal
from itertools import zip_longest

from news.checks import numbers

MONTHS = ("jan(?:uary|uari)? feb(?:ruary|ruari)? mar(?:ch)?|machi apr(?:il|ili)? "
          "may|mei jun(?:e|i)? jul(?:y|ai)? aug(?:ust)?|agosti sep(?:tember|temba)? "
          "oct(?:ober)?|oktoba nov(?:ember|emba)? dec(?:ember)?|desemba").split()
MONTH = "(?:" + "|".join(MONTHS) + r")\.?"
SCALE = r"million|milioni|billion|bilioni|thousand|elfu"
CURRENCY = r"kshs?\.?|kes|sh\.|shilingi|usd|dollars?"
UNITS = {"kg": "kg|kilograms?|kilo", "km": "km|kilometres?|kilometers?|kilomita",
         "l": "litres?|liters?|lita", "m": "metres?|meters?|mita", "%": "%|percent|per cent"}
PATTERN = re.compile(
    rf"(?<!\w)(?:(?P<date>(?:{MONTH}\s+\d{{1,2}}|\d{{1,2}}\s+{MONTH})(?:,?\s+\d{{4}})?)(?!\w)"
    r"|(?P<time>(?:saa\s+)?\d{1,2}(?::\d{2}|\.\d{2}(?=\s*[ap]\.?m))"
    r"(?:\s*(?:[ap]\.?m\.?|asubuhi|jioni|usiku))?|saa\s+\w+\s+na\s+nusu(?:\s+\w+)?)"
    rf"|(?:(?P<prefix>{CURRENCY}|asilimia|kilo|lita|mita|kilomita)\s*)?(?:(?P<before>{SCALE})\s+)?"
    r"(?P<num>\d{1,3}(?:[, \u00a0]\d{3})+(?:\.\d+)?|\d+(?:[.,]\d+)?)"
    rf"(?:\s*(?P<after>{SCALE})\b)?(?:\s*(?P<unit>{'|'.join(UNITS.values())}|{CURRENCY})(?!\w))?)", re.I)


@dataclass(frozen=True)
class Quantity:
    raw: str
    span: tuple[int, int]
    kind: str
    value: str


def extract(text: str) -> list[Quantity]:
    result = []
    for m in PATTERN.finditer(text):
        raw = m.group().lower()
        if m["time"]:
            kind = "clock"
            value = re.sub(r"\s|\.", "", re.sub(r"(\d)\.(\d)", r"\1:\2", raw))
        elif m["date"]:
            kind = "date"
            month = next(i for i, pat in enumerate(MONTHS, 1) if re.search(rf"\b(?:{pat})\b", raw))
            value = str([month, *map(int, re.findall(r"\d+", raw))])
        else:
            unit = (m["unit"] or m["prefix"] or "").lower()
            kind = next((k for k, pat in UNITS.items() if re.fullmatch(pat, unit)), "number")
            if unit == "asilimia":
                kind = "%"
            if re.fullmatch(CURRENCY, unit):
                kind = "USD" if unit.startswith(("usd", "dollar")) else "KES"
            scale = (m["before"] or m["after"] or "").lower()
            power = 0 if not scale else {"b": 9, "m": 6}.get(scale[0], 3)
            amount = next(iter(numbers(m["num"])[0])) * Decimal(10) ** power
            value = format(amount.normalize(), "f")
        result.append(Quantity(m.group(), m.span(), kind, value))
    return result


def compare(source, target, places, emit):
    left, right = extract(source), extract(target)
    def keys(items):
        return [(x.kind, x.value) for x in items]

    def actor(text, item):
        names = list(places.finditer(text[:item.span[0]]))
        return names[-1].group().casefold() if names else None

    if len(left) == 2 and keys(left) == keys(right)[::-1] != keys(right):
        a, b = left
        x, y = right
        if re.search(r"\b(?:to|through|and)\b|[-–]", source[a.span[1]:b.span[0]], re.I):
            emit("range", "quantity", "HIGH", (a.span[0], b.span[1]), (x.span[0], y.span[1]),
                 "Possible reversal of endpoints")
        elif a.kind == b.kind == "KES" and len({actor(source, q) for q in left} - {None}) == 2 and (
                [actor(source, q) for q in left] == [actor(target, q) for q in right]):
            emit("actor", "quantity", "HIGH", a.span, x.span, "Possible swapped place allocations")
    remaining = right.copy()
    missing = []
    for item in left:
        match = next((q for q in remaining if (item.kind, item.value) == (q.kind, q.value)), None)
        if match:
            remaining.remove(match)
        else:
            missing.append(item)
    for a, b in zip_longest(missing, remaining):
        clock = a and b and a.kind == b.kind == "clock" and "saa" in b.raw.lower()
        reason = ("Check broadcast clock convention" if clock else "Added value" if not a else
                  "Missing value" if not b else "Unit or type changed" if a.kind != b.kind else
                  "Value or magnitude changed")
        emit("clock" if clock else "value", "quantity", "MEDIUM" if clock else "HIGH",
             a.span if a else None, b.span if b else None, reason)
    return [[asdict(x) for x in items] for items in (left, right)]
