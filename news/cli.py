import argparse
import json
import sys
from time import perf_counter
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

from .routes import plan


def run_translation(text, args, started):
    from .providers.nllb import NllbProvider
    from .translate import InitializationError
    from .document_run import measure
    from .decoding_profiles import profile

    selected = profile(args.decoding_profile)

    path = args.output or Path("runs") / uuid4().hex / "story.jsonl"
    if path.suffix.lower() != ".jsonl":
        raise ValueError("Output must end in .jsonl")
    paths = [path, path.with_suffix(".swh.txt"), path.with_suffix(".metrics.json"),
             path.with_suffix(".review.json")]
    path.parent.mkdir(parents=True, exist_ok=True)
    if any(p.exists() for p in paths):
        raise ValueError("Output already exists. Choose a new output name.")
    created = []
    try:
        with ExitStack() as stack:
            for p in paths:
                created.append((p, stack.enter_context(p.open("x", encoding="utf-8", newline=""))))
            provider = NllbProvider(local_only=args.offline)
            if args.decoding_profile:
                provider.generation.update(selected["generation"])
            provider.decoding_profile = selected
            def progress(i, total):
                print(f"Segment {i}/{total}", file=sys.stderr)
            rows, output, metrics, review = measure(text, provider, progress)
            def encode(value):
                return json.dumps(value, ensure_ascii=False, allow_nan=False)
            for row in rows:
                created[0][1].write(encode(row) + "\n")
            created[1][1].write(output)
            created[3][1].write(encode(review))
            metrics["total_s"] = perf_counter() - started
            created[2][1].write(encode(metrics))
    except BaseException as exc:
        for p, _ in created:
            p.unlink(missing_ok=True)
        if isinstance(exc, (InitializationError, ImportError)):
            print("Initialization failed. Check translation dependencies, cache and RAM.", file=sys.stderr)
            return 5
        raise
    print(f'{metrics["status"]}: {path} ({metrics["flagged"]} flagged)')
    return 0 if metrics["status"] == "complete" else 4


def run_multilingual(text, args):
    from .multilingual import requested_routes, translate_batch

    routes = requested_routes(args.targets, args.config, args.kamba_route)
    path = args.output or Path("runs") / uuid4().hex / "story.jsonl"
    if path.suffix.lower() != ".jsonl":
        raise ValueError("Output must end in .jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = []
    with path.open("x", encoding="utf-8", newline="") as output:
        try:
            for record in translate_batch(text, routes, offline=args.offline):
                output.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
                if record["record_type"] == "target":
                    route = " -> ".join(record["translation_route"])
                    print(f'{route}: {record["status"]}')
                    if record["status"] not in {"complete", "needs_human_translation"}:
                        pending.append(route)
        except BaseException:
            output.close()
            path.unlink()
            raise
    print(f"Results: {path}")
    return 4 if pending else 0


def main(argv=None):
    started = perf_counter()
    parser = argparse.ArgumentParser(description="Plan routes or translate English news")
    parser.add_argument("command", choices=["plan", "translate"])
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--targets", nargs="+", required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/routes.json"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--decoding-profile", help="Named English to Swahili profile (translate only)")
    parser.add_argument("--kamba-route", choices=["direct", "pivot", "both"],
                        help="Kamba route override for translation")
    args = parser.parse_args(argv)
    try:
        script = args.input.read_bytes().decode("utf-8-sig")
        if not script.strip():
            raise ValueError("English script is empty")
        if args.command == "translate":
            if set(args.targets) != {"swh"}:
                if args.decoding_profile is not None:
                    raise ValueError("--decoding-profile applies to Swahili-only translation")
                return run_multilingual(script, args)
            if args.kamba_route:
                raise ValueError("--kamba-route requires kam among the targets")
            if plan(args.targets, args.config)["steps"] != [
                    {"source": "eng", "target": "swh", "mode": "model_candidate"}]:
                print("Translation requires a direct eng to swh route.", file=sys.stderr)
                return 3
            return run_translation(script, args, started)
        if args.decoding_profile is not None:
            raise ValueError("Decoding profiles apply only to translate")
        if args.kamba_route:
            raise ValueError("--kamba-route applies only to translate")
        result = plan(args.targets, args.config)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    sys.exit(main())
