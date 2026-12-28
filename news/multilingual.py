"""Sequential M2 draft routing with per-route results and pivot provenance."""

from hashlib import sha256
from time import perf_counter
from uuid import uuid4

from .document_run import measure
from .providers.nllb import NllbProvider
from .routes import plan
from .translate import InitializationError

DIRECT = {target: ("eng", target) for target in ("swh", "som", "luo", "kam")}
PIVOT = ("eng", "swh", "kam")
HUMAN = ("eng", "swh", "dug")


def requested_routes(targets, config, kamba_route):
    if kamba_route and "kam" not in targets:
        raise ValueError("--kamba-route requires kam among the targets")
    choices = {"direct": [DIRECT["kam"]], "pivot": [PIVOT],
               "both": [DIRECT["kam"], PIVOT]}
    routes = []
    for target in dict.fromkeys(targets):
        steps = plan([target], config)["steps"]
        configured = ("eng", *(step["target"] for step in steps))
        allowed = [HUMAN] if target == "dug" else [DIRECT.get(target)]
        if target == "kam":
            allowed.append(PIVOT)
        if configured not in allowed:
            raise ValueError(f"Unsupported M2 route for {target}: {' -> '.join(configured)}")
        routes.extend(choices[kamba_route] if target == "kam" and kamba_route else [configured])
    return routes


def translate_batch(text, routes, *, offline):
    """Yield a batch record, each model leg with its segments, and each requested result."""
    batch_id = uuid4().hex
    revision = sha256(text.encode("utf-8")).hexdigest()
    header = dict(batch_id=batch_id, english_revision=revision)
    yield dict(header, record_type="batch", schema="multilingual-drafts-v1",
               source_text=text, requested_routes=routes)

    legs = {}
    model = None

    def run_leg(source_text, pair, upstream=None):
        nonlocal model
        provider = NllbProvider(source=pair[0], target=pair[1], local_only=offline)
        provider.model = model
        run_id = uuid4().hex
        started = perf_counter()
        record = dict(header, record_type="leg", run_id=run_id, source_language=pair[0],
                      target_language=pair[1], translation_route=pair,
                      source_revision=sha256(source_text.encode("utf-8")).hexdigest(),
                      model_id=provider.model_id, model_revision=provider.revision,
                      tokenizer_revision=provider.revision, generation=provider.generation,
                      pivot_run_id=upstream["run_id"] if upstream else None,
                      pivot_revision=upstream["draft_revision"] if upstream else None)
        rows = []
        try:
            rows, draft, metrics, review = measure(source_text, provider, None, languages=pair)
        except (InitializationError, ImportError):
            record.update(status="failed", reason="initialization_failed",
                          detail="Check translation dependencies, checkpoint cache and available RAM.")
        else:
            model = provider.model
            record.update(status=metrics["status"], draft_text=draft,
                          run_id=metrics["run_id"], metrics=metrics, review=review,
                          draft_revision=sha256(draft.encode("utf-8")).hexdigest())
        record["elapsed_s"] = perf_counter() - started
        legs[pair] = record
        yield record
        for row in rows:
            yield dict(header, record_type="segment", **row,
                       pivot_run_id=record["pivot_run_id"], pivot_revision=record["pivot_revision"])

    for route in routes:
        if route == HUMAN:
            continue
        first = route[:2]
        if first not in legs:
            yield from run_leg(text, first)
        if route == PIVOT and legs[first]["status"] == "complete":
            pivot = legs[first]
            yield from run_leg(pivot["draft_text"], route[1:], upstream=pivot)

    for route in routes:
        result = dict(header, record_type="target", target_language=route[-1],
                      translation_route=route)
        if route == HUMAN:
            pivot = legs.get(DIRECT["swh"])
            result.update(status="needs_human_translation",
                          reason="Duruma has no native NLLB target. Use a human translator and check against English.",
                          pivot_run_id=pivot["run_id"] if pivot and pivot["status"] == "complete" else None)
        elif route == PIVOT and route[1:] not in legs:
            result.update(status="blocked", reason="swahili_pivot_unavailable",
                          pivot_run_id=legs[route[:2]]["run_id"])
        else:
            leg = legs[route[-2:]]
            result.update(status=leg["status"], run_id=leg["run_id"],
                          draft_revision=leg.get("draft_revision"), reason=leg.get("reason"),
                          review_status="awaiting_review" if leg["status"] == "complete" else None)
        yield result
