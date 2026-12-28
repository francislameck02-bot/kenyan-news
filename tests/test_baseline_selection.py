"""M1.4C.3 synthetic edge cases and read-only checks on optional private archives."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from news import baseline_selection as bs
from news.decoding_profiles import load_profiles, profile
from news.post_edit import distances
from news.cli import main
from scripts.baseline_evidence import canonical, document_scores, EVALUATIONS, evidence
from scripts.compare_regressions import compare
from scripts.review_package import digest, save, write_csv
from scripts.review_scores import dimensions, template


def sample(score=3,level="none",code="event"):
    return dict(scores=dict.fromkeys(bs.DIMS,score),eligible=True,errors=[] if level=="none" else [(code,level)],
                severity=level,decision="no" if level=="none" else "yes",rewrite="no",
                edits=distances("A","B"),swahili="A")


class Selection(unittest.TestCase):
    def test_sensitivity(self):
        grid = {bs.CONTROL:{i:sample() for i in "abc"},"x":{i:sample(s) for i,s in zip("abc",[4,3,2])}}
        rows,stats = bs.sensitivity(grid,"abc")
        r = next(x for x in stats if x["configuration"]=="x" and x["metric"]=="adequacy_delta")
        self.assertEqual((r["positive"],r["ties"],r["negative"]),(1,1,1))
        self.assertEqual(r["maximum"],.5)
        self.assertTrue(all(x["n"]==2 for x in rows))
        self.assertEqual(len(bs.equivalent(grid,"abc")),1)
        grid["x"]["a"]["eligible"]=False
        with self.assertRaises(ValueError):
            bs.sensitivity(grid,"abc")
        with self.assertRaises(ValueError):
            bs.summary(grid["x"],[])

    def test_severity(self):
        high = sample(level="HIGH")
        self.assertEqual(bs.transition(sample(),high)["change"],"regressed")
        self.assertEqual(bs.transition(high,sample(level="LOW"))["resolved"],["event"])
        changed = bs.transition(high,sample(level="HIGH",code="extra"))
        self.assertEqual(changed["introduced"],["extra"])
        self.assertFalse(changed["persistent"])
        for item in (high|dict(eligible=False,decision="uncertain"),high|dict(severity=None)):
            self.assertEqual(bs.transition(item,high)["change"],"unresolved")

    def test_break_even(self):
        self.assertEqual(bs.break_even(20,5,3,1)["per_avoided"],10)
        self.assertEqual(bs.break_even(-2,5,2,2)["per_source"],0)
        for r in (None,2,3):
            self.assertIsNone(bs.break_even(4,5,2,r)["per_avoided"])
        self.assertIsNone(bs.break_even(1,0,0,0)["per_source"])

    def test_pareto(self):
        a,b = dict(q=3,mean_s=1),dict(q=3,mean_s=1.2)
        spec = dict(q=1,mean_s=-1)
        self.assertTrue(bs.dominates(a,b,spec))
        self.assertFalse(bs.dominates(a,b,spec,.5))
        self.assertFalse(bs.dominates(a,a,spec))
        self.assertFalse(bs.dominates(a,b|dict(q=4),spec))
        self.assertIsNone(bs.dominates({},b,spec))
        cards = [dict.fromkeys(bs.QUALITY,1)|dict(run=run,configuration=c,mean_s=t,raw_word_macro=.2)
                 for run,times in (("primary",[1,2]),("replication",[2,1])) for c,t in zip("ab",times)]
        front,_ = bs.frontier(cards)
        self.assertEqual([r["frontier"] for r in front if r["view"]=="combined" and not r["tolerance_s"]],
                         [["a"],["b"]])


class Files(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_profiles(self):
        self.assertEqual(profile()["name"],"greedy_baseline")
        p = profile("beam_5")
        p["generation"]["num_beams"]=1
        self.assertEqual(profile("beam_5")["generation"]["num_beams"],5)
        self.assertEqual(len({r["fingerprint"] for r in load_profiles().values()}),6)
        with self.assertRaises(ValueError):
            profile("bad")
        with self.assertRaises(ValueError):
            load_profiles(model="wrong")
        with self.assertRaises(FileNotFoundError):
            load_profiles(self.root/"missing")

    def test_invalid_generation(self):
        path = self.root/"profile.json"
        meta = json.loads(Path("configs/decoding_profiles.json").read_text())
        definitions = json.loads(Path("configs/decoding_experiments.json").read_text())
        save(path,meta)
        for patch_ in ({"num_beams":True},{"repetition_penalty":0},{"no_repeat_ngram_size":-1},
                       {"num_beams":3},{"do_sample":True}):
            save(self.root/meta["definitions"],definitions|{"beam_5":definitions["beam_5"]|patch_})
            with self.assertRaises(ValueError):
                load_profiles(path)
        for common in ({},{"max_new_tokens":512,"do_sample":False},{"max_new_tokens":256,"do_sample":True}):
            save(path,meta|dict(common=common))
            with self.assertRaises(ValueError):
                load_profiles(path)

    def test_cli_without_model(self):
        def fake(text,provider,progress):
            self.assertEqual(provider.generation["num_beams"],5)
            return [],"",dict(status="complete",flagged=0,profile=provider.decoding_profile),{}
        with patch("news.document_run.measure",side_effect=fake):
            self.assertEqual(main(["translate","--input","examples/story.txt","--targets","swh",
                             "--output",str(self.root/"out.jsonl"),"--decoding-profile","beam_5"]),0)

    def test_document(self):
        docs = {"d":dict(story_id="s",english="A\n\nB",swahili="X\n\nY",configurations=["a","b"],findings=[])}
        blank = template("document","d",docs["d"])
        path = self.root/"template.csv"
        with self.assertRaises(FileNotFoundError):
            document_scores(path,None,docs)
        write_csv(path,[blank])
        for arg in (path,None,self.root/"missing"):
            status,cards,result = document_scores(path,arg,docs)
            self.assertEqual(status["reviewed"],0)
            self.assertIsNone(cards[0]["adequacy"])
            self.assertNotIn("candidate",result)
        full = blank|dict.fromkeys(dimensions("document"),"4")|dict(reviewer_id="test",annotation_version="1",error_present="no")
        for i,rows in enumerate(([full],[full|dict(fluency="")],[full,full],[full|dict(english="A B")],
                                 [full,full|dict(error_present="yes")])):
            f = self.root/f"{i}.csv"
            write_csv(f,rows)
            if i<2:
                status,cards,_ = document_scores(path,f,docs)
                self.assertEqual(status["reviewed"],1-i)
                self.assertIsNone(status["independence"])
            else:
                with self.assertRaises(ValueError):
                    document_scores(path,f,docs)

    def test_manifest(self):
        save(self.root/"m",dict(run_id=self.root.name,files={"m":"bad"}))
        with self.assertRaises(ValueError):
            canonical(self.root,"m")
        with self.assertRaises(ValueError):
            evidence([self.root]*3)

    def test_regression(self):
        r = dict(example_id="x",source="County",source_revision=digest("County"),text="Kaunti",
                 status="complete",model="x",model_revision="r",tokenizer_revision="r",
                 configuration="test",fingerprint="f",truncated=False,eligible=True,serious=[],rewrite="no")
        def run(rows,human=None):
            return compare({"x":r},rows,human)[0]
        self.assertTrue(run([r])["exact"])
        for change in (dict(text=""),dict(truncated=True),dict(source_revision="other"),dict(model_revision="b")):
            self.assertFalse(run([r|change])["exact"])
        self.assertEqual(run([])["status"],"missing")
        self.assertEqual(run([r,r])["status"],"duplicate")
        new = r|dict(text="Wilaya")
        self.assertIn("county",run([new])["new_risks"])
        self.assertIsNone(run([new])["human_regression"])
        self.assertTrue(run([new],{"x":new|dict(serious=["jurisdiction"],rewrite="yes")})["human_regression"]["new_rewrite"])

    @unittest.skipUnless(all(p.exists() for p in EVALUATIONS),"Private inputs unavailable")
    def test_offline(self):
        subprocess.run([sys.executable,"-c","""
import sys,tempfile
from pathlib import Path
def guard(event,args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(guard)
from scripts.run_baseline_selection import run
from scripts.baseline_evidence import canonical
with tempfile.TemporaryDirectory() as root:
    a,b=[run(root=Path(root)) for _ in range(2)]
    assert a!=b and canonical(a,"selection_manifest.json")==canonical(b,"selection_manifest.json")
assert not {"torch","transformers"} & sys.modules.keys()
"""],check=True)
