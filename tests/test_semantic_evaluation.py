"""Synthetic arithmetic only. No real annotations."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.evaluate_semantic_diagnostics import evaluate, load
from scripts.run_semantic_diagnostics import FIELDS, export
from scripts.semantic_archive import archive


def label(i, present="yes", category="entity", level="HIGH"):
    return dict.fromkeys(FIELDS,"") | dict(review_id=i, reviewer_id="fixture", annotation_version="v1",
            error_present=present, error_category=category, human_severity=level)


class EvaluationTests(unittest.TestCase):
    predictions = {"a": {("entity","CRITICAL")}, "b": {("quantity","HIGH")}, "c": set(), "d": set()}

    def test_arithmetic(self):
        rows = [label("a",level="CRITICAL"), label("b","no","",""), label("c"), label("d","no","","")]
        report = evaluate(self.predictions, rows + rows)
        self.assertEqual(report["candidate"], dict(tp=1,fp=1,fn=1,tn=1,precision=.5,recall=.5,
                                                  f1=.5,false_negative_rate=.5))
        self.assertEqual(report["critical"]["recall"], 1)
        self.assertEqual(report["by_category"]["entity"]["fn"], 1)
        self.assertEqual(report["coverage"], 1)

    def test_wrong_category_and_multiple_errors(self):
        result = evaluate(self.predictions, [label("a",category="action",level="CRITICAL"),
                                            label("a",category="aspect")])
        self.assertEqual(result["category"]["fn"], 2)
        self.assertEqual(result["critical"]["recall"], 0)
        self.assertEqual(result["candidate"]["tp"], 1)

    def test_unknown(self):
        for rows in ([], [label("a","")], [label("a",level="")], [label("a"),label("a",category="")]):
            self.assertEqual(evaluate(self.predictions, rows)["unreviewed"], 4)
        result = evaluate(self.predictions,[label("c","no","","")])
        for k in ("precision","recall","f1","false_negative_rate"):
            self.assertIsNone(result["candidate"][k])

    def test_invalid(self):
        for rows in ([label("a"),label("a","no","","")], [label("a"),label("a",level="LOW")],
                     [label("missing")], [label("a",category="bogus")], [label("a","maybe")]):
            with self.assertRaises(ValueError):
                evaluate(self.predictions, rows)

    def test_export_and_import(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            rows = [dict(source="Test", text="Jaribio", example_id="x", configuration=k, flags=[],
                         findings=[], review_id="r", coverage={}, candidate_severity=None) for k in "ab"]
            export(folder, rows, {("x","Jaribio"):"r"}, {})
            path = folder/"annotation_template.csv"
            self.assertEqual(load(folder,path)["reviewed"], 0)
            with self.assertRaises(ValueError):
                load(folder,folder/"diagnostic_review.csv")
            (folder/"candidate_diagnostics.jsonl").write_text(json.dumps(rows[0]))
            with self.assertRaises(ValueError):
                load(folder,path)

    def test_missing_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                archive(Path(temp))
