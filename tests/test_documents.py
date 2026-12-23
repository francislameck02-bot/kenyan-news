import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from news.checks import Thresholds, audit, review
from news.cli import main
from news.providers.nllb import Draft
from news.segment import sentences
from news.translate import InitializationError, translate_document


class Fake:
    source, target = "eng_Latn", "swh_Latn"
    model_id, revision = "double", "offline"
    generation = {}
    timings = {}
    loads = 0

    def load_tokenizer(self):
        pass

    def load(self):
        self.loads += 1

    def count_tokens(self, text):
        return len(text.split()) + 2

    def translate(self, text):
        if text == "Fail.":
            raise RuntimeError("private")
        return Draft("" if text == "Empty." else "✓" + text, self.count_tokens(text),
                     4, .25, text == "Cut.")


class Documents(unittest.TestCase):
    def test_boundaries(self):
        expected = ["Dr. Jane Maina met Mr. Otieno.", "Prof. Kamau saw Hon. Amina Hassan.",
                    "The U.S. Embassy offered KSh 2.5 billion on Jan. 15, 2026.",
                    "At 10.30 a.m. prices fell from 5.2 percent to 4.8%.",
                    "They left at 3 p.m.", "She visited the U.S.", "“Why?”",
                    "“No,” he said.", "They left."]
        text = " ".join(expected)
        self.assertEqual([text[s.start:s.end] for s in sentences(text)], expected)

    def test_roundtrip(self):
        text = "  Heading\r\nFirst.  Second!\r\n \r\n“Voilà.”\n\nLast  \n"
        fake = Fake()
        rows, output, metrics, _ = translate_document(text, fake)
        self.assertEqual(fake.loads, 1)
        self.assertEqual(metrics["paragraphs"], 4)
        self.assertEqual(output.replace("✓", ""), text)
        self.assertEqual("".join(r["separator_before"] + r["source_text"] + r["separator_after"]
                                 for r in rows), text)
        again = translate_document(text, Fake())[0]
        self.assertEqual([r["segment_id"] for r in rows], [r["segment_id"] for r in again])
        self.assertNotEqual(rows[0]["run_id"], again[0]["run_id"])

    def test_split(self):
        clause = "word " * 300
        text = clause + "KSh 2.5 billion; " + clause + "Jan. 15, 2026."
        rows, output, *_ = translate_document(text, Fake())
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertIn("subdivision", row["review_flags"])
            self.assertGreater(row["original_token_count"], 512)
            self.assertLessEqual(row["source_token_count"], 512)
            self.assertEqual(row["parent_segment_id"], "p0001.s0001")
        self.assertEqual(output.replace("✓", ""), text)

    def test_unsplittable(self):
        fake = Fake()
        rows, output, *_ = translate_document("name " * 511, fake)
        self.assertEqual(fake.loads, 0)
        self.assertIn("oversized", rows[0]["review_flags"])
        self.assertIn("INCOMPLETE", output)

    def test_partial(self):
        rows, output, metrics, _ = translate_document("Fail. Empty. Cut. Last.", Fake())
        self.assertEqual(metrics["failed"], 3)
        self.assertEqual(rows[2]["translated_text"], "✓Cut.")
        self.assertNotIn("Fail.", output)
        self.assertTrue(output.endswith("✓Last."))
        self.assertIn("INCOMPLETE", output)
        self.assertNotIn("private", str(rows))

    def test_empty(self):
        for text in ("", " \n"):
            with self.assertRaises(ValueError):
                translate_document(text, Fake())

    def test_checks(self):
        self.assertEqual(audit(["a", "b"], [{"segment_id": "a"}]*2),
                         {"a": "duplicate_id", "b": "missing_segment"})
        self.assertEqual(review("KSh 250 million", "shilingi milioni 250"), [])
        self.assertEqual(review("4.8 percent", "asilimia 4,8"), [])
        self.assertEqual(review("1,000", "1000"), [])
        self.assertEqual(review("10.30 a.m.", "10:30 asubuhi"), [])
        self.assertIn("source_copy", review("one two three four", "One two three four"))
        self.assertIn("length_ratio", review("x", "xx", Thresholds(max_ratio=1)))
        flags = review("5.2%", "4.8% tena sasa tena sasa tena sasa")
        self.assertTrue({"repeated_ngram", "repeated_phrase", "number_added",
                         "number_missing", "percentage_changed"} <= set(flags))


class Command(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.path = folder / "input.txt"
        self.output = folder / "out.jsonl"
        self.args = ["translate", "--input", str(self.path), "--output", str(self.output),
                     "--offline", "--targets", "swh"]
        self.enterContext(redirect_stderr(StringIO()))
        self.enterContext(redirect_stdout(StringIO()))

    def invalid(self):
        with self.assertRaises(SystemExit) as result:
            main(self.args)
        self.assertEqual(result.exception.code, 2)

    def test_invalid_files(self):
        self.invalid()
        for data in (b"", b"\xff", b"  "):
            self.path.write_bytes(data)
            self.invalid()
        self.path.write_text("Hello")
        self.args[4] = str(self.path / "bad.jsonl")
        self.invalid()

    def test_codes(self):
        self.path.write_text("Hello")
        self.assertEqual(main(self.args[:-1] + ["som"]), 3)
        with patch("news.document_run.measure", side_effect=InitializationError()):
            self.assertEqual(main(self.args), 5)
        self.assertFalse(self.output.exists())

    def test_artifacts(self):
        self.path.write_bytes("Title\r\n\r\nCafé. Fail.".encode("utf-8-sig"))
        with patch("news.document_run.measure", side_effect=lambda t, *_: translate_document(t, Fake())):
            self.assertEqual(main(self.args), 4)
            original = self.output.read_bytes()
            rows = [json.loads(line) for line in original.splitlines()]
            self.assertEqual([r["source_text"] for r in rows], ["Title", "Café.", "Fail."])
            self.assertEqual(rows[1]["separator_before"], "\r\n\r\n")
            for suffix in (".review.json", ".metrics.json"):
                json.loads(self.output.with_suffix(suffix).read_bytes())
            self.invalid()
            self.assertEqual(original, self.output.read_bytes())
