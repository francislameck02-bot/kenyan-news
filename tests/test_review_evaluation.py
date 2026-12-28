"""Synthetic developer-review cases. The optional archive check reads only supplied evidence."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from news.post_edit import align, distances, normalize, summarize, words
from scripts import editorial_analysis as ed
from scripts import review_comparison as comp
from scripts.review_scores import BASE, import_reviews, template
from scripts.run_review_evaluation import PACKAGE, REVIEWS, verify_grid


class SurfaceTests(unittest.TestCase):
    def test_operations(self):
        for x,y,d in [("","",0),("","z",1),("z","",1),("test","test",0),("a","b",1),("kitten","sitting",3)]:
            a = align(x,y)
            self.assertEqual(a["distance"],d)
            self.assertEqual(a["insertions"]+a["deletions"]+a["substitutions"],d)
            self.assertEqual(a["unchanged"]+a["substitutions"]+a["insertions"],len(y))
        self.assertIsNone(align("a","")["ratio"])
        self.assertEqual(align("aaaa","a")["ratio"],3)
        self.assertEqual(align("ab","ba")["substitutions"],2)

    def test_formats(self):
        result = distances('“Cafe\u0301”   KSh','"Café" KSh')
        self.assertFalse(result["raw"]["exact"])
        self.assertTrue(result["normalized"]["exact"])
        self.assertTrue(distances("A","a")["folded"]["exact"])
        self.assertEqual(words(normalize("KSh 2,500.50, 5.2% 10:30!")),["KSh","2,500.50",",","5.2","%","10:30","!"])

    def test_macro(self):
        rows = [dict(edits=distances(x,y),rewrite="no") for x,y in (("a","z"),("a b c","a b c"))]
        summary = summarize(rows,"raw")
        self.assertEqual(summary["word_macro"],.5)
        self.assertEqual(summary["word_corpus"],.25)
        self.assertEqual(summary["exact_rate"],.5)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"synthetic.csv"
        self.mapping = {"r":dict(english="A",swahili="B",source_id="s",findings=[],
                                 configurations=[comp.GREEDY,"second"])}
        self.old = template("segment","r",self.mapping["r"]) | dict.fromkeys(BASE,"4") | dict(
            reviewer_id="fixture",annotation_version="v1",error_present="yes",issue="event",
            human_severity="HIGH",affected_fact="action",rewrite="yes")
        self.columns = list(self.old)
        self.columns.insert(4,"correct_swahili_translation")
        self.row = self.old | dict(correct_swahili_translation="  “Kiswahili,” é.  ")

    def parse(self,rows,columns=None):
        columns = columns or self.columns
        with self.path.open("w",newline="",encoding="utf-8-sig") as stream:
            writer = csv.writer(stream)
            writer.writerow(columns)
            for row in rows:
                writer.writerow([row.get(k,"") for k in columns])
        return import_reviews(self.path,self.mapping,"segment")

    def test_schemas(self):
        self.assertNotIn("submitted",self.parse([self.old],list(self.old)))
        self.assertEqual(self.parse([self.row])["submitted"]["r"][0]["correct_swahili_translation"],
                         self.row["correct_swahili_translation"])
        for cols in (self.columns+["issue"],self.columns+["x"],self.columns[:-1],self.columns[::-1]):
            with self.assertRaises(ValueError):
                self.parse([self.row],cols)

    def test_validation(self):
        for key,value in dict(review_id="x",swahili="C",english="C",adequacy="1.5",human_severity="bad").items():
            with self.assertRaises(ValueError):
                self.parse([self.row|{key:value}])
        for rows in ([],[self.row,self.row],[self.row,self.row|dict(affected_fact="b",fluency="3")]):
            with self.assertRaises(ValueError):
                self.parse(rows)
        with self.assertRaises(ValueError):
            verify_grid(self.mapping,[],{},{})

    def test_provenance(self):
        a = self.parse([self.row])
        with self.assertRaises(ValueError):
            ed.provenance(a)
        a["file_sha256"] = ed.SHA
        with self.assertRaises(ValueError):
            ed.provenance(a)
        a["identity"]["reviewer_id"]="sw_reviewer_01"
        a["submitted"]["r"][0]["reviewer_id"]="sw_reviewer_01"
        meta = ed.provenance(a)
        self.assertTrue(meta["ai_assistance"])
        self.assertFalse(meta["independent_review"] or meta["publication_approved"])
        self.assertIsNone(meta["reviewer_agreement"])
        a["identity"].pop("annotation_version")
        with self.assertRaises(ValueError):
            ed.provenance(a)

    def test_variants(self):
        example = {"s":dict(story_id="story",segment_id="seg",paragraph_id=None,sha256="test",source="A")}
        second = self.row | dict(affected_fact="other")
        data = ed.candidates(self.parse([self.row,second]),self.mapping)
        self.assertEqual(len(data["r"]["corrections"]),1)
        self.assertEqual(len(data["r"]["errors"]),2)
        data["q"] = data["r"] | dict(corrections=["other"])
        sources,queue = ed.corrections(data,example,{})
        self.assertEqual(len(queue),1)
        self.assertIsNone(sources[0]["preferred_swahili"])
        data = ed.candidates(self.parse([self.row,second|dict(correct_swahili_translation="other")]),self.mapping)
        self.assertIsNone(data["r"]["edits"])
        self.assertEqual(ed.corrections(data,example,{})[0][0]["conflicts"],["r"])

    def test_matching(self):
        data = ed.candidates(self.parse([self.row]),self.mapping)
        data["r"]["findings"] = [dict(rule_id="tanks",category="infrastructure",severity="HIGH",context_evidence=None)]
        report,_ = ed.diagnostic(data)
        self.assertEqual(report["candidate"]["tp"],1)
        self.assertEqual(report["category"]["fn"],1)
        self.assertEqual(report["high_candidates"]["relevant"]["detected"],0)
        self.assertIsNone(report["critical"]["any"]["recall"])
        data["r"]["findings"][0]["rule_id"]="conflict"
        with self.assertRaises(ValueError):
            ed.diagnostic(data)

    def test_quality(self):
        data = ed.candidates(self.parse([self.row]),self.mapping)
        grid = comp.groups(data)
        grid["second"]["t"] = grid[comp.GREEDY]["t"] = data["r"] | dict(eligible=False,decision="uncertain")
        sets = comp.subsets(grid)
        self.assertEqual(sets["matched"],["s"])
        cards,hist,_ = comp.quality(grid,sets)
        self.assertEqual(cards[0]["scored"],2)
        self.assertEqual(cards[0]["resolved"],1)
        self.assertEqual(cards[0]["rewrite_rate"],1)
        self.assertIsNone(cards[0]["mean_seconds"])
        self.assertEqual(hist[0]["score_4"],2)
        pairs,changes = comp.paired(grid,sets["matched"])
        self.assertEqual(pairs[0]["tied"],1)
        self.assertEqual(changes[0]["before"],changes[0]["after"])

    def test_timings(self):
        rows = [dict(configuration=comp.GREEDY,example_id=i,session_id=i,latency_s=t,generated_tokens=2,
                     peak_rss=3,min_available=4) for i,t in (("x",1),("y",5))]
        sets = dict(all=["x","y"],matched=["y"])
        full,matched = comp.timing(rows,sets,"test")
        self.assertEqual((full["mean_s"],matched["mean_s"]),(3,5))
        self.assertEqual(len(full["sessions"]),2)
        with self.assertRaises(ValueError):
            comp.timing(rows[:-1],sets,"test")

    @unittest.skipUnless(REVIEWS.exists() and PACKAGE.exists(),"Private development inputs unavailable")
    def test_offline_reproducible(self):
        subprocess.run([sys.executable,"-c","""
import sys,tempfile
from pathlib import Path
def audit(event,args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(audit)
from scripts.run_review_evaluation import run,read
with tempfile.TemporaryDirectory() as d:
    a,b = [read(run(Path(d))/"evaluation_manifest.json") for _ in range(2)]
    assert a.pop("run_id")!=b.pop("run_id")
    assert a==b
assert not {"torch","transformers","news.providers.nllb"} & sys.modules.keys()
"""],check=True)
