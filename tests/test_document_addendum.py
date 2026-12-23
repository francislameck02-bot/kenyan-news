"""Fictional assessment fixtures. Real archive integration uses the unaltered submission."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.review_scores import FIXED, dimensions, import_reviews, template
from scripts.run_document_review import (SUBMISSION, diagnostic, document_break_even, document_cards,
                                         snapshot, variants, checksum)


class DocumentAddendum(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.mapping = {"x":dict(english='Title\n\n"Hello," said Zoë.',swahili="Kichwa\n\n“Habari,” alisema Zoë.",
                                 configurations=["one","two"],story_id="story",
                                 findings=[dict(category="consistency")])}
        self.blank = template("document","x",self.mapping["x"])
        self.cols = list(self.blank)
        self.cols.insert(len(FIXED),"correct_swahili_translation")
        self.full = self.blank | dict.fromkeys(dimensions("document"),"3") | dict(
            reviewer_id="fixture", annotation_version="test",error_present="yes",issue="coherence",
            affected_fact="speaker",human_severity="HIGH",rewrite="yes",
            proposed_correction='First, "proposal"',correct_swahili_translation='A\n\n"B", é.')

    def load(self,rows,cols=None,kind="document"):
        path = self.root/"fixture.csv"
        with path.open("w",encoding="utf-8-sig",newline="") as f:
            writer = csv.DictWriter(f,cols or self.cols,extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        return import_reviews(path,self.mapping,kind)

    def test_four_schemas(self):
        for kind in ("document","segment"):
            cols = list(template(kind,"x",self.mapping["x"]))
            original = self.load([self.full],cols,kind)
            self.assertNotIn("submitted",original)
            cols.insert(4,"correct_swahili_translation")
            extended = self.load([self.full],cols,kind)
            self.assertEqual(extended["records"],original["records"])
            self.assertEqual(extended["schema"],kind+"-editorial-v1")

    def test_roundtrip(self):
        row = self.load([self.full])["submitted"]["x"][0]
        self.assertEqual(row,dict(csv_row=2,**self.full))
        self.assertNotEqual(row["proposed_correction"],row["correct_swahili_translation"])

    def test_headers_and_text(self):
        for fields in (self.cols+["issue"],self.cols+["unrecognized"],self.cols[::-1],self.cols[:-1]):
            with self.assertRaises(ValueError):
                self.load([self.full],fields)
        for key in ("english","swahili"):
            with self.assertRaises(ValueError):
                self.load([self.full|{key:self.full[key].replace("\n\n","\n")}])

    def test_correction_disagreement(self):
        second = self.full|dict(affected_fact="referent",correct_swahili_translation="B")
        third = self.full|dict(affected_fact="timing")
        imported = self.load([self.full,second,third])
        versions,ids = variants(imported["submitted"])
        self.assertEqual(len(ids["x"]),2)
        self.assertEqual([v["rows"] for v in versions],[[2,4],[3]])
        self.assertTrue(all(v["preferred"] is None for v in versions))
        self.assertTrue(imported["records"]["x"]["eligible"])
        self.assertEqual(len(imported["records"]["x"]["errors"]),3)

    def test_invalid(self):
        for change in (dict(adequacy="4"),dict(rewrite="no"),dict(issue="bogus"),
                       dict(human_severity="invalid"),dict(adequacy="0"),dict(reviewer_id="other")):
            with self.assertRaises(ValueError):
                self.load([self.full,self.full|dict(affected_fact="other")|change])
        with self.assertRaises(ValueError):
            self.load([self.full,self.full])

    def test_unreviewed_and_uncertain(self):
        for row in (self.blank,self.full|dict(error_present="uncertain"),self.full|dict(adequacy="")):
            records = self.load([row])["records"]
            self.assertFalse(records["x"]["eligible"])
            self.assertNotIn("candidate",diagnostic(records,self.mapping))
            self.assertIsNone(document_cards(records,self.mapping)[0]["contextual_issues"])

    def test_positive_only(self):
        records = self.load([self.full])["records"]
        card, = document_cards(records,self.mapping)
        self.assertEqual(card["configurations"],["one","two"])
        self.assertIsNone(card["editing_seconds"])
        measures = diagnostic(records,self.mapping)
        self.assertEqual(measures["candidate"]["tp"],1)
        self.assertIsNone(measures["candidate"]["specificity"])
        self.assertIsNone(measures["occurrence_recall"])
        self.assertEqual(measures["category"]["units"],1)
        self.mapping["x"]["findings"]=[]
        self.assertEqual(diagnostic(records,self.mapping)["candidate"]["fn"],1)

    def test_no_document_advantage(self):
        for delta in (-5,0,30):
            result = document_break_even("yes","yes",delta)
            self.assertEqual(result["avoided_document_rewrites"],0)
            self.assertIsNone(result["seconds_per_avoided_document"])
        self.assertIsNone(document_break_even("yes","",5)["avoided_document_rewrites"])

    def test_immutable_snapshot(self):
        source,target = self.root/"input",self.root/"copy"
        source.write_bytes(b"test\r\n")
        with self.assertRaises(ValueError):
            snapshot(source,target,"wrong")
        snapshot(source,target,checksum(source))
        with self.assertRaises(FileExistsError):
            snapshot(source,target,checksum(source))
        self.assertEqual(source.read_bytes(),target.read_bytes())

    @unittest.skipUnless(SUBMISSION.is_file(),"Private submission unavailable")
    def test_guarded_reproducibility(self):
        subprocess.run([sys.executable,"-c","""
import sys,tempfile
from pathlib import Path
def guard(event,args):
    if event.startswith('socket.'):
        raise AssertionError(event)
sys.addaudithook(guard)
from news.providers.nllb import NllbProvider
def reject_model(*args, **kwargs):
    raise AssertionError("NLLB initialization during offline evaluation")
NllbProvider.__init__ = NllbProvider.load = NllbProvider.load_tokenizer = reject_model
from scripts.run_document_review import run, SUBMISSION, SHA, checksum, canonical
with tempfile.TemporaryDirectory() as root:
    a,b=[run(Path(root)) for _ in range(2)]
    name='reproducibility_manifest.json'
    assert a!=b and canonical(a,name)==canonical(b,name)
    assert checksum(SUBMISSION)==SHA
assert not {'torch','transformers','huggingface_hub'} & sys.modules.keys()
"""],check=True)
