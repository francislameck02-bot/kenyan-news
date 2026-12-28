import io
import json
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from news.cli import main
from news.providers.nllb import Draft, LANGUAGES
from news.translate import translate_document


class FakeProvider:
    def __init__(self, source, target, local_only):
        self.source, self.target = LANGUAGES[source], LANGUAGES[target]
        self.model_id, self.revision = "fake", "offline"
        self.model = None
        self.generation = {}
        self.timings = {}

    def load_tokenizer(self):
        pass

    def load(self):
        if self.model is None:
            self.model = object()

    def count_tokens(self, text):
        return len(text.split())

    def translate(self, text):
        return Draft(f"{self.target}: {text}", self.count_tokens(text), 5, .1, False)


class MultilingualCLI(unittest.TestCase):
    def batch(self, targets, options=(), fail=None, text="One bridge.\n\nAnother bridge."):
        with TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            source = Path(folder) / "input.txt"
            output = Path(folder) / "drafts.jsonl"
            source.write_bytes(text.encode())
            calls = Counter()
            models = []
            inputs = {}

            def measure(text, provider, progress, *, languages):
                calls[languages] += 1
                if languages == fail:
                    from news.translate import InitializationError
                    raise InitializationError("internal")
                inputs[languages] = text
                result = translate_document(text, provider, progress=progress, languages=languages)
                models.append(provider.model)
                return result

            with (patch("news.multilingual.NllbProvider", FakeProvider),
                  patch("news.multilingual.measure", side_effect=measure)):
                status = main(["translate", "--offline", "--input", str(source),
                               "--output", str(output), "--targets", *targets, *options])
            records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            return status, records, calls, models, inputs

    def test_all_routes_share_pivot_and_model_and_record_provenance(self):
        status, records, calls, models, inputs = self.batch(
            ["kam", "dug", "swh", "som", "luo"], ["--kamba-route", "both"])
        self.assertEqual(status, 0)
        self.assertEqual(calls, {("eng", "swh"): 1, ("eng", "kam"): 1, ("swh", "kam"): 1,
                                 ("eng", "som"): 1, ("eng", "luo"): 1})
        self.assertEqual(len({id(model) for model in models}), 1)
        legs = {tuple(r["translation_route"]): r for r in records if r["record_type"] == "leg"}
        pivot = legs["eng", "swh"]
        kam = legs["swh", "kam"]
        self.assertEqual(kam["source_revision"], pivot["draft_revision"])
        self.assertEqual(kam["pivot_run_id"], pivot["run_id"])
        self.assertEqual(inputs["swh", "kam"], pivot["draft_text"])
        self.assertIn("\n\n", kam["draft_text"])
        targets = {tuple(r["translation_route"]): r for r in records if r["record_type"] == "target"}
        self.assertEqual(len(targets), 6)
        self.assertEqual(targets["eng", "swh", "dug"]["status"], "needs_human_translation")
        self.assertEqual(targets["eng", "swh", "dug"]["pivot_run_id"], pivot["run_id"])
        self.assertEqual(targets["eng", "swh", "kam"]["run_id"], kam["run_id"])

    def test_pivot_failure_does_not_erase_direct_routes(self):
        status, records, calls, _, _ = self.batch(
            ["kam", "som", "dug"], ["--kamba-route", "both"], fail=("eng", "swh"))
        self.assertEqual(status, 4)
        self.assertNotIn(("swh", "kam"), calls)
        targets = {tuple(r["translation_route"]): r["status"]
                   for r in records if r["record_type"] == "target"}
        self.assertEqual(targets, {("eng", "kam"): "complete", ("eng", "swh", "kam"): "blocked",
                                   ("eng", "som"): "complete", ("eng", "swh", "dug"): "needs_human_translation"})

    def test_kamba_only_uses_default_pivot(self):
        status, records, calls, _, _ = self.batch(["kam"])
        self.assertEqual(status, 0)
        self.assertEqual(calls, {("eng", "swh"): 1, ("swh", "kam"): 1})
        self.assertEqual([r["target_language"] for r in records if r["record_type"] == "target"],
                         ["kam"])

    def test_duruma_only_has_no_model_calls(self):
        status, records, calls, _, _ = self.batch(["dug"])
        self.assertEqual(status, 0)
        self.assertEqual(calls, {})
        self.assertEqual(records[-1]["status"], "needs_human_translation")
        self.assertIsNone(records[-1]["pivot_run_id"])
