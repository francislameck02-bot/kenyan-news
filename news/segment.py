"""Offsets are Unicode indices in the decoded, unnormalized source."""
import re
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Span:
    paragraph_id: str
    segment_id: str
    start: int
    end: int
    parent_segment_id: str | None = None


_END = re.compile(r"""[.!?…]+[”’"')\]]*(?=\s|$)""")
_TITLE = re.compile(r"\b(?:Dr|Mr|Mrs|Ms|Prof|Hon|Rev|St|Gen|Sen)\.$", re.I)
_MONTH = re.compile(r"\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.$", re.I)


def _continues(left, right):
    if not right:
        return False
    if _TITLE.search(left) or (_MONTH.search(left) and right[0].isdigit()):
        return True
    if re.search(r"\b(?:[A-Za-z]\.){2,}$", left):
        return right[0].islower() or bool(re.match(r"(?:Embassy|Agency|Senate|President)\b", right))
    if re.search(r"(?<!\w)[A-Z]\.$", left):
        return True
    return left[-1] in '”’"\'' and right[0].islower()


def sentences(text):
    if not text.strip():
        raise ValueError("Empty document")
    paragraphs = re.split(r"((?:\r?\n[ \t]*){2,})", text)
    offset = number = 0
    for part in paragraphs:
        # Also recognize a headline directly above the first body line.
        lines = part.splitlines(keepends=True)
        if not number and len(lines) > 1 and lines[0].strip() and not re.search(
                r"""[.!?…][”’"')\]]*$""", lines[0].rstrip()):
            blocks = [lines[0], "".join(lines[1:])]
        else:
            blocks = [part]
        for block in blocks:
            if block.strip():
                number += 1
                pid = f"p{number:04}"
                start = index = 0
                for end in [m.end() for m in _END.finditer(block)] + [len(block)]:
                    chunk = block[start:end]
                    if not chunk.strip() or _continues(chunk, block[end:].lstrip()):
                        continue
                    index += 1
                    yield Span(pid, f"{pid}.s{index:04}", offset + start + len(chunk) - len(chunk.lstrip()),
                               offset + start + len(chunk.rstrip()))
                    start = end
            offset += len(block)


def fit(span, text, count, limit=512):
    """Prefer whole clauses. Reject the entire parent if a clause cannot fit."""
    original = count(text[span.start:span.end])
    if original <= limit:
        return original, [(span, original)]
    parts = []
    start = span.start
    for match in re.compile(r"[;:](?=\s)|,(?=\s+(?:and|but|while|although|because|yet)\b)").finditer(
            text, span.start, span.end):
        parts.append((start, match.end()))
        start = match.end()
        while start < span.end and text[start].isspace():
            start += 1
    if start < span.end:
        parts.append((start, span.end))
    children = []
    for i, (a, b) in enumerate(parts, 1):
        size = count(text[a:b])
        if size > limit:
            return original, []
        child = replace(span, start=a, end=b, parent_segment_id=span.segment_id,
                        segment_id=f"{span.segment_id}.c{i:04}")
        children.append((child, size))
    return original, children
