"""Sequential document translation, independent of file formats."""
from dataclasses import asdict
from hashlib import sha256
from statistics import mean, median
from time import perf_counter
from uuid import uuid4

from .checks import Thresholds, audit, review
from .providers.nllb import LANGUAGES
from .segment import fit, sentences


class InitializationError(RuntimeError):
    pass


def translate_document(text, provider, document_id=None, thresholds=Thresholds(), progress=None,
                       *, languages=("eng", "swh")):
    start = perf_counter()
    spans = list(sentences(text))
    segmentation = perf_counter() - start
    source_language, target_language = languages
    if (any(language not in LANGUAGES for language in languages)
            or (provider.source, provider.target) != tuple(LANGUAGES[language] for language in languages)):
        raise ValueError("Provider language direction does not match requested direction")
    revision = sha256(text.encode("utf-8")).hexdigest()
    common = dict(run_id=uuid4().hex, document_id=document_id or revision,
                  source_revision=revision, source_language=source_language, target_language=target_language,
                  translation_route=list(languages), model_id=provider.model_id,
                  model_revision=provider.revision)
    if getattr(provider, "decoding_profile", None):
        common.update(decoding_profile=provider.decoding_profile, tokenizer_revision=provider.revision)
    try:
        provider.load_tokenizer()
        tick = perf_counter()
        jobs = []
        for span in spans:
            original, parts = fit(span, text, provider.count_tokens)
            for part, size in parts or [(span, original)]:
                jobs.append((part, size, original))
        segmentation += perf_counter() - tick
        if any(size <= 512 for _, size, _ in jobs):
            provider.load()
    except Exception as exc:
        raise InitializationError("Check optional dependencies, cache and available RAM") from exc

    rows = []
    cursor = 0
    for i, (span, size, original) in enumerate(jobs, 1):
        if progress:
            progress(i, len(jobs))
        source = text[span.start:span.end]
        flags = ["subdivision"] if span.parent_segment_id else []
        row = dict(common, **asdict(span), source_text=source, separator_before=text[cursor:span.start],
                   separator_after=text[span.end:] if i == len(jobs) else "",
                   original_token_count=original, source_token_count=size, generated_token_count=0,
                   inference_latency_seconds=None, translated_text=None, status="failed",
                   review_flags=flags, error_information=None)
        cursor = span.end
        if size > 512:
            row["error_information"] = "No safe subdivision within 512 tokens"
            flags.append("oversized")
        else:
            tick = perf_counter()
            try:
                draft = provider.translate(source)
            except Exception as exc:
                row["inference_latency_seconds"] = perf_counter() - tick
                row["error_information"] = type(exc).__name__
                if str(exc) == "Empty translation":
                    flags.append("empty_output")
            else:
                row.update(translated_text=draft.text, generated_token_count=draft.generated_tokens,
                           inference_latency_seconds=draft.latency_s)
                flags.extend(review(source, draft.text, thresholds,
                                    check_percentages=languages == ("eng", "swh")))
                if draft.truncated:
                    flags.append("generation_limit_or_missing_eos")
                    row["error_information"] = "Incomplete generation"
                elif "empty_output" not in flags:
                    row["status"] = "complete"
                else:
                    row["error_information"] = "Empty translation"
        if row["status"] != "complete":
            flags.append("missing_translation")
        rows.append(row)

    issues = audit([span.segment_id for span, _, _ in jobs], rows)
    failed = sum(row["status"] != "complete" for row in rows)
    complete = not failed and not issues
    output = "".join(row["separator_before"] + (
        row["translated_text"] if row["status"] == "complete" else f'[MISSING {row["segment_id"]}]'
    ) + row["separator_after"] for row in rows)
    if not complete:
        output = "[INCOMPLETE]\n" + output
    durations = [row["inference_latency_seconds"] for row in rows
                 if row["inference_latency_seconds"] is not None]
    generated = sum(row["generated_token_count"] for row in rows)
    flagged = [dict(segment_id=row["segment_id"], flags=row["review_flags"])
               for row in rows if row["review_flags"]]
    metrics = dict(common, status="complete" if complete else "incomplete",
                   paragraphs=len({s.paragraph_id for s in spans}), sentences=len(spans),
                   segmentation_s=segmentation, inference_s=sum(durations),
                   mean_s=mean(durations) if durations else None,
                   median_s=median(durations) if durations else None,
                   source_tokens=sum(row["source_token_count"] for row in rows),
                   generated_tokens=generated, tokens_per_s=generated / sum(durations) if sum(durations) else None,
                   successful=len(rows)-failed, failed=failed, flagged=len(flagged),
                   generation=provider.generation, thresholds=asdict(thresholds),
                   **provider.timings, service_s=perf_counter()-start)
    return rows, output, metrics, dict(run_id=common["run_id"], issues=issues, segments=flagged)
