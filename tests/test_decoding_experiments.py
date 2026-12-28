"""Offline decoding tests with synthetic rows and no model imports."""
import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from news.providers.nllb import NllbProvider
from scripts.decoding_results import aggregate, blind, diagnose, export
from scripts.run_decoding_experiments import (
    BASE, candidate, digest, predict, read, resume, save, schedule, unique, validate,
)


class DecodingTests(unittest.TestCase):
    def setUp(self):
        self.configs = read(Path("configs/decoding_experiments.json"))
        self.examples = read(Path("configs/decoding_dev_v1.json"))
        self.row = dict(source="source 13", text="word word word word", example_id="D01",
                        configuration=BASE, status="complete", source_tokens=3, generated_tokens=6,
                        fingerprint="test", truncated=False, latency_s=2., peak_rss=200,
                        min_available=300, differs_from_A=False)

    def test_manifest_and_schedule(self):
        validate(self.configs)
        self.assertEqual(len(self.examples), 15)
        self.assertTrue(all(digest(s["source"]) == s["sha256"] for s in self.examples))
        pairs = [(s["example_id"], key) for s, key in schedule(self.examples, self.configs)]
        self.assertEqual(len(set(pairs)), 90)
        self.assertTrue(all(n == BASE for _, n in pairs[:15]))
        for position in range(5):
            names = [n for _, n in pairs[15+position::5]]
            self.assertEqual(set(names), set(self.configs)-{BASE})
            self.assertTrue(all(names.count(name) == 3 for name in names))

    def test_reject_invalid(self):
        for key, value in [("num_beams", 0), ("num_beams", True), ("num_beams", 2.5),
                           ("no_repeat_ngram_size", -1), ("repetition_penalty", 0),
                           ("repetition_penalty", float("nan")), ("max_new_tokens", 8)]:
            invalid = dict(self.configs["beam_3"], **{key: value})
            with self.assertRaises(ValueError):
                validate({**self.configs, "other": invalid})
        with self.assertRaises(ValueError):
            validate({BASE: self.configs["beam_3"]})
        with self.assertRaises(ValueError):
            json.loads('{"a": 1,"a": 2}', object_pairs_hook=unique)

    def test_isolation(self):
        provider = NllbProvider()
        provider.model = object()
        a = candidate(provider, self.configs["beam_5"])
        b = candidate(provider, self.configs[BASE])
        self.assertIs(a.model, b.model)
        self.assertEqual(a.generation["num_beams"], 5)
        self.assertEqual(b.generation["num_beams"], 1)
        self.assertEqual(provider.generation, dict(max_new_tokens=256, num_beams=1, do_sample=False))

    def test_diagnostics(self):
        d = diagnose(self.row)
        self.assertEqual(d["repeat_1"], .75)
        self.assertAlmostEqual(d["repeat_2"], 2/3)
        self.assertEqual(d["repeat_3"], .5)
        self.assertEqual(d["adjacent"], ["word word"])
        self.assertEqual(d["missing_numbers"], ["13"])
        self.assertEqual(d["length_ratio"], 2)
        self.assertTrue(diagnose(dict(self.row, text=""))["empty"])
        self.assertEqual(diagnose(dict(self.row, text="13"))["missing_numbers"], [])

    def test_aggregate(self):
        rows = [dict(self.row, **diagnose(self.row), latency_s=i) for i in (1, 3, 5)]
        stats = aggregate(rows)
        self.assertEqual((stats["p95_s"], stats["median_s"], stats["tokens_per_s"]), (5, 3, 2))
        self.assertEqual(stats["numerical"], 3)

    def test_resume(self):
        expected = {"D01": (self.row["text"], 3, 6)}
        order = list(schedule(self.examples, self.configs))
        self.assertEqual(resume([self.row], order, "test", expected), order[1:])
        for rows in ([self.row, self.row], [dict(self.row, fingerprint="wrong")],
                     [dict(self.row, text="changed")]):
            with self.assertRaises(ValueError):
                resume(rows, order, "test", expected)

    def test_record(self):
        provider = Mock()
        provider.translate.return_value = Mock()
        draft = provider.translate.return_value
        draft.text, draft.truncated, draft.source_tokens, draft.generated_tokens = "mock", False, 3, 6
        monitor = Mock()
        monitor.sample.side_effect = lambda: monitor.current.update(peak_rss=123, min_available=456)
        row = predict(provider, self.examples[0], monitor)
        self.assertTrue({"status", "latency_s", "text", "source_tokens", "generated_tokens",
                         "peak_rss", "min_available", "truncated", "error"} <= row.keys())

    def test_blind(self):
        rows = [self.row, dict(self.row, configuration="beam_3"), dict(self.row, example_id="D02")]
        sheet, keys = blind(rows)
        self.assertEqual(len(sheet), 2)
        self.assertEqual(len(keys), 2)
        for r in sheet:
            self.assertNotIn("configuration", r)
            self.assertFalse(any(list(r.values())[4:]))
            if r["source_example_id"] == "D01":
                self.assertEqual(keys[r["review_id"]]["configurations"], [BASE, "beam_3"])

    def test_exports(self):
        with TemporaryDirectory() as d:
            folder = Path(d)
            save(folder/"experiment_manifest.json", dict(sequence=[["D01", BASE]], examples=self.examples[:1]))
            save(folder/"decoding_configs.json", {BASE: {}})
            (folder/"predictions.jsonl").write_text(json.dumps(self.row), encoding="utf-8")
            export(folder)
            sheet = folder/"blind_human_review.csv"
            with sheet.open(encoding="utf-8-sig") as f:
                row = next(csv.DictReader(f))
            self.assertIn(row["review_id"], read(folder/"review_mapping.json"))
            original = sheet.read_bytes()
            export(folder)
            self.assertEqual(sheet.read_bytes(), original)
