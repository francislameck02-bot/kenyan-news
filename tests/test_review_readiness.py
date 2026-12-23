"""Synthetic reviews only. Archived evidence integration runs when available."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from news.semantic import Candidate, Engine
from scripts.review_package import ARCHIVES, build_maps, lines, merge, partition, write_csv
from scripts.review_scores import (BASE, agreement, compare, import_reviews, metrics, quality, template)
from scripts.semantic_archive import read


class SyntheticReviews(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.mapping = {i:dict(english="Example "+i,swahili="Mfano "+i,
                        source_id="s",configurations=[i],findings=[]) for i in ("a","b")}
        self.blank = [template("segment",i,m) for i,m in self.mapping.items()]
        self.rows = [r | dict.fromkeys(BASE,"4") | dict(reviewer_id="fixture",annotation_version="v1",
                     error_present="no") for r in self.blank]

    def parse(self, rows, final=False):
        file = self.root/(str(len(list(self.root.iterdir())))+".csv")
        write_csv(file,rows)
        return import_reviews(file,self.mapping,"segment",final)["records"]

    def test_bad_values(self):
        for k,values in dict(adequacy=["zero","2.5","3.0","6","0","-1"],review_id=["unknown"],
                             package_version=["other"],english=["edited"],swahili=["changed"],
                             reviewer_id=["mixed"],annotation_version=["v2"],editing_seconds=["nan","-1"],
                             error_present=["false"],human_severity=["HIGH"]).items():
            for v in values:
                with self.subTest(k=k,v=v),self.assertRaises(ValueError):
                    self.parse([self.rows[0] | {k:v},self.rows[1]])

    def test_missing(self):
        with self.assertRaises(ValueError):
            self.parse(self.rows[:1])
        with self.assertRaises(ValueError):
            self.parse([{k:v for k,v in r.items() if k!="fluency"} for r in self.rows])

    def test_states(self):
        for patch,state in [({"fluency":""},"error-annotated"),({"error_present":""},"linguistically scored"),
                            ({"reviewer_id":""},"partially reviewed"),({"error_present":"uncertain"},"linguistically scored")]:
            data = self.parse([self.rows[0]|patch,self.rows[1]])
            self.assertEqual(data["a"]["state"],state)
            self.assertEqual(metrics(data,self.mapping)["coverage"],.5)
        self.assertEqual(self.parse(self.rows,True)["a"]["state"],"adjudicated")
        self.assertNotIn("candidate",metrics(self.parse(self.blank),self.mapping))

    def test_duplicates(self):
        row = self.rows[0] | dict(error_present="yes",issue="event",affected_fact="one",human_severity="LOW")
        for other in (row,self.rows[0],row|dict(human_severity="HIGH"),row|dict(affected_fact="two",fluency="3")):
            with self.assertRaises(ValueError):
                self.parse([row,other,self.rows[1]])
        data = self.parse([row,row|dict(affected_fact="two"),self.rows[1]])
        self.assertEqual(len(data["a"]["errors"]),2)

    def test_critical(self):
        data = self.parse(self.rows)
        self.assertIsNone(metrics(data,self.mapping)["critical"]["any"]["recall"])
        data["a"]["errors"] = [("event","CRITICAL")]
        for level,expected in [("LOW",[1,0,0]),("HIGH",[1,1,0]),("CRITICAL",[1,1,1])]:
            self.mapping["a"]["findings"] = [dict(category="action",severity=level),
                                               dict(category="entity",severity="CRITICAL")]
            report = metrics(data,self.mapping)
            self.assertEqual([x["tp"] for x in report["critical"].values()],expected)
            self.assertEqual(report["category"]["fp"],1)
        self.mapping["a"]["findings"].pop(0)
        self.assertEqual(metrics(data,self.mapping)["critical"]["any"]["fn"],1)

    def test_paired(self):
        self.mapping["a"]["configurations"].append("c")
        data = self.parse(self.rows)
        data["b"]["scores"]["fluency"] = 2
        out = quality(data,self.mapping,"segment")
        self.assertEqual(out["unique_reviewed"],2)
        self.assertEqual(out["cards"]["a"],out["cards"]["c"])
        self.assertEqual(out["paired"]["a to b"]["fluency"]["s"],"regressed")
        self.assertEqual(out["paired"]["b to c"]["fluency"]["s"],"improved")
        self.assertEqual(out["paired"]["a to c"]["fluency"]["s"],"unchanged")

    def test_agreement(self):
        self.assertEqual(agreement([(1,1),(0,0)])["kappa"],1)
        self.assertEqual(agreement([(1,0),(0,1)])["kappa"],-1)
        self.assertIsNone(agreement([(1,1)])["kappa"])
        self.assertIsNone(agreement([])["raw"])
        self.assertAlmostEqual(agreement([(1,1),(5,3)],True)["kappa"],.5)
        a,b = self.parse(self.rows),self.parse(self.rows)
        b["a"]["eligible"] = False
        self.assertEqual(compare(a,b,"segment")["overlap"],1)


class Context(unittest.TestCase):
    def test_source_gate(self):
        item = Candidate("Tanks arrived.","Masanduku yalifika.")
        row = dict(source=item.source,text=item.target,run_id="",example_id="",configuration="",
                   findings=json.loads(json.dumps(Engine().check(item,"Water")["findings"])))
        local,extra = partition(Engine(),row)
        self.assertFalse(local)
        self.assertEqual(extra[0]["rule_id"],"tanks")

    def test_d13_history(self):
        examples = read(Path("configs/decoding_dev_v1.json"))
        source = next(x["source"] for x in examples if x["example_id"]=="D13")
        engine = Engine()
        result = []
        for previous in ("Kaunti","Wilaya"):
            history = {}
            engine.check(Candidate("County",previous),earlier=history)
            item = Candidate(source,"Walimu kutoka Wilaya ya Kilifi watatembelea shule hizo mwezi Machi.")
            result.append([f["rule_id"] for f in engine.check(item,earlier=history)["findings"]])
        self.assertEqual(result,[["county","conflict"],["county"]])

    def test_invariance(self):
        mapping = {}
        merge(mapping,"x",dict(findings=[]),"a")
        with self.assertRaises(ValueError):
            merge(mapping,"x",dict(findings=["difference"]),"b")

    def test_document_merge(self):
        examples = {k:dict(story_id="s",paragraph_id=k,source=k,sha256="test",segment_id=k)
                    for k in ("Title","Body")}
        rows = [dict(example_id=k,configuration=c,source=k,text=k,review_id=k,run_id="r",findings=[])
                for k in examples for c in "ab"]
        segments,docs,_ = build_maps(rows,examples,{(k,k):k for k in examples},Engine())
        doc, = docs.values()
        self.assertEqual(doc["english"],"Title\n\nBody")
        self.assertEqual(doc["configurations"],["a","b"])
        self.assertEqual(len(segments),2)
        with self.assertRaises(ValueError):
            build_maps(rows[:-1],examples,{(k,k):k for k in examples},Engine())

    @unittest.skipUnless(all(p.is_dir() for p in ARCHIVES),"Private archives unavailable")
    def test_archived_d13(self):
        rows = [r for r in lines(ARCHIVES[2]/"candidate_diagnostics.jsonl") if r["example_id"]=="D13"]
        self.assertEqual(len({r["text"] for r in rows}),1)
        self.assertEqual({r["configuration"] for r in rows if partition(Engine(),r)[1]},
                         {"beam_3","beam_3_repetition_1_1"})

    @unittest.skipUnless(all(p.is_dir() for p in ARCHIVES),"Private archives unavailable")
    def test_blind_reproducible_offline(self):
        subprocess.run([sys.executable,"-c","""
import sys, tempfile
def audit(name,args):
    if name.startswith("socket."):
        raise AssertionError(name)
sys.addaudithook(audit)
from scripts import review_package as pkg
from pathlib import Path
with tempfile.TemporaryDirectory() as temp:
    a,b = pkg.build(root=Path(temp)),pkg.build(root=Path(temp))
    assert a!=b and pkg.read(a/"manifest.json")==pkg.read(b/"manifest.json")
    for file in (a/"reviewer").iterdir():
        text = file.read_text(encoding="utf-8-sig")
        assert not any(x in text for x in ("diagnostic_id","rule_id","configuration","beam_","greedy_baseline"))
assert not {"torch","transformers","news.providers.nllb"} & sys.modules.keys()
"""],check=True)
