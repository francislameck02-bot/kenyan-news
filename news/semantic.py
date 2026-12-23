"""Offline review evidence. All spans address the original Unicode strings."""
import json
import re
import unicodedata
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from news.semantic_numbers import compare

LEVELS = ("INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL")
BUILTINS = {"range", "actor", "value", "clock", "entity", "negation", "empty", "conflict"}
FIELDS = {"source", "target", "context", "exclude", "suspicious", "ambiguous"}
CATEGORIES = {"quantity", "entity", "negation", "integrity", "consistency", "terminology",
              "administration", "institution", "action", "attribution", "modality", "aspect",
              "direction", "infrastructure", "addition", "other"}


def bounded(pattern):
    return re.compile(r"(?<!\w)(?:" + pattern + r")(?!\w)", re.I)


class Text:
    def __init__(self, raw):
        self.raw = raw
        self.offsets = []
        parts = []
        for m in re.finditer(r".[\u0300-\u036f]*", raw, re.S):
            part = unicodedata.normalize("NFKC", m.group()).casefold()
            parts.append(re.sub(r"[^\w]", " ", part))
            self.offsets.extend([m.span()] * len(part))
        self.normal = "".join(parts)

    def find(self, pattern):
        match = pattern.search(self.normal) if pattern else None
        if match:
            return self.offsets[match.start()][0], self.offsets[match.end()-1][1]


@dataclass(frozen=True)
class Candidate:
    source: str
    target: str
    example: str = ""
    configuration: str = ""
    run: str = ""


class Engine:
    def __init__(self, path=Path("configs/semantic_checks/swh_dev_v1.json")):
        data = json.loads(Path(path).read_text(encoding="utf8"))
        self.version = data.get("version")
        if not (self.version and data.get("provenance") and data.get("status") == "provisional"
                and data.get("places") and data.get("rules")):
            raise ValueError("Incomplete development resource")
        self.places = bounded("|".join(map(re.escape, data["places"])))
        self.acronyms = bounded("|".join(map(re.escape, data["acronyms"])))
        self.rules = {}
        for row in data["rules"]:
            key = row.get("id")
            if (not isinstance(key, str) or not key or key in self.rules or key in BUILTINS or not row.get("source")
                    or not row.get("target") or row.get("category") not in CATEGORIES
                    or row.get("severity") not in LEVELS or set(row)-FIELDS-{"id","category","severity"}):
                raise ValueError(f"Invalid or duplicate rule {key}")
            compiled = {}
            for name in FIELDS.intersection(row):
                if not isinstance(row[name], str) or not row[name].strip():
                    raise ValueError("Invalid pattern")
                try:
                    pattern = bounded(row[name].replace(" ", r"\s+"))
                except re.error as exc:
                    raise ValueError(f"Malformed rule {key}") from exc
                if pattern.search(""):
                    raise ValueError("Empty pattern")
                compiled[name] = pattern
            self.rules[key] = row, compiled

    def check(self, item: Candidate, context: str = "", earlier: dict | None = None) -> dict:
        src, tgt = Text(item.source), Text(item.target)
        findings, coverage, seen = [], {}, set()

        def emit(rule, category, severity, a, b, reason, surrounding=None):
            identity = category, a, b
            if identity in seen:
                return
            seen.add(identity)
            def evidence(raw, span):
                if span is None:
                    return None
                if not 0 <= span[0] < span[1] <= len(raw):
                    raise ValueError("Invalid span")
                return raw[slice(*span)]
            signature = json.dumps([vars(item), self.version, rule, identity])
            findings.append(dict(diagnostic_id=sha256(signature.encode()).hexdigest(),
                source_run_id=item.run, source_example_id=item.example, configuration=item.configuration,
                source_revision=sha256(item.source.encode()).hexdigest(), source_language="eng",
                target_language="swh", rule_id=rule, rule_version=self.version,
                terminology_resource_version=self.version, category=category, severity=severity,
                source_span=a, target_span=b, source_evidence=evidence(item.source, a),
                target_evidence=evidence(item.target, b), context_evidence=surrounding,
                explanation=reason, suggested_review_action=f"Compare {rule} with the source in context",
                rule_confidence="lexical match" if b else "limited absence evidence",
                requires_human_review=True))

        if not item.target.strip():
            emit("empty", "integrity", "CRITICAL", None, None, "Empty output")
        for key, (row, patterns) in self.rules.items():
            def locate(field, text=tgt):
                return text.find(patterns.get(field))
            a, good = locate("source", src), locate("target")
            category = row["category"]
            if category == "addition":
                if good and not a:
                    support = locate("ambiguous", src)
                    nearby = context if locate("source", Text(context)) else None
                    emit(key, category, "LOW" if support else row["severity"], support, good,
                         "Ambiguous inference" if support else "No recognized segment support", nearby)
                continue
            if not a or locate("exclude", src) or ("context" in patterns and
                    not locate("context", src) and not locate("context", Text(context))):
                continue
            bad, unclear = locate("suspicious"), locate("ambiguous")
            copied = locate("source")
            state = ("Suspicious alternative" if bad else "Ambiguous wording" if unclear else
                     "Recognized" if good else "Untranslated trigger" if copied else "Missing expected cue")
            coverage[key] = state
            if state != "Recognized":
                emit(key, category, "MEDIUM" if unclear and not bad else row["severity"],
                     a, bad or unclear or copied, state)
            if earlier is not None and (bad or good):
                if key in earlier and earlier[key][0] != bool(bad):
                    emit("conflict", "consistency", "LOW", a, bad or good,
                         f"Document varies on {key}", earlier[key][1])
                earlier[key] = bool(bad), item.target

        for pattern in (self.places, self.acronyms,
                        re.compile(r"\b(?:Dr|Mr|Ms|Prof)\.?\s+([A-Z]\w+\s+[A-Z]\w+)")):
            for match in pattern.finditer(item.source):
                name = match.group(match.lastindex or 0)
                if name not in ("KES", "KSH", "USD") and not tgt.find(bounded(re.escape(name))):
                    emit("entity", "entity", "HIGH", match.span(match.lastindex or 0), None,
                         "Recognized name or acronym absent")

        for verb, stem in (("select", "chagu|teu"), ("approv", "idhinish|kubal"),
                           ("cancel", "fut|ghair"), ("reject", "kata"), ("allocat", "teng")):
            action = src.find(bounded(verb + "[a-z]*"))
            if not action:
                continue
            negative = src.find(bounded(r"not\s+(?:yet\s+)?" + verb + "[a-z]*"))
            neg = tgt.find(bounded(r"(?:ha|si|huja)[a-z]*(?:" + stem + ")[a-z]*"))
            if bool(negative) != bool(neg):
                emit("negation", "negation", "HIGH", negative or action,
                     neg or tgt.find(bounded("[a-z]*(?:" + stem + ")[a-z]*")), "Check polarity and scope")
        quantities = compare(item.source, item.target, self.places, emit)
        return dict(findings=findings, coverage=coverage, quantities=quantities,
                    candidate_severity=max((f["severity"] for f in findings), key=LEVELS.index, default=None),
                    diagnostic_status="Review flags" if findings else "No detected risks under the implemented checks")
