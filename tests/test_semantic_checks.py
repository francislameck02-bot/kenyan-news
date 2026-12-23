"""Developer-authored development contrasts, never reference translations."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from news.semantic import Candidate, Engine
from scripts.semantic_archive import read


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def check(self, a, b, **kwargs):
        return self.engine.check(Candidate(a,b), **kwargs)["findings"]

    def test_authored_dev(self):
        expected = dict(read(Path("tests/semantic_expected_v1.json")))
        cases = read(Path("tests/semantic_dev_v1.json"))
        self.assertEqual(len(expected), len(cases))
        for i, a, b in cases:
            with self.subTest(case=i):
                hits = [x["rule_id"] for x in self.check(a,b)]
                if expected[i] == "-":
                    self.assertFalse(hits)
                else:
                    self.assertIn(expected[i], hits)

    def test_resources(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"rules.json"
            with self.assertRaises(FileNotFoundError):
                Engine(p)
            data = read(Path("configs/semantic_checks/swh_dev_v1.json"))
            for patch in ({}, {"id":"x","severity":"BAD"}, {"id":"x","target":"["},
                          {"id":"x","source":""}, {"id":"empty"}):
                data["rules"].append(data["rules"][0] | patch)
                p.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    Engine(p)
                data["rules"].pop()

    def test_offsets_and_repeat(self):
        a,b = "😀 WATER—TANKS!", "e\u0301 ＭＡＳＡＮＤＵＫＵ."
        hit, = self.check(a,b)
        self.assertEqual(hit, self.check(a,b)[0])
        self.assertEqual(a[slice(*hit["source_span"])], "WATER—TANKS")
        self.assertEqual(b[slice(*hit["target_span"])], "ＭＡＳＡＮＤＵＫＵ")
        self.assertFalse(self.check("counterinflationary", "uvuvi"))
        self.assertFalse(self.check("Inflation", "MFUMUKO, wa bei."))

    def test_multiple_and_duplicate(self):
        hits = self.check("KRA KRA", "Watoto")
        self.assertEqual(len(hits), 3)
        self.assertEqual(len(self.check("KWALE", "")), 2)
        row, patterns = self.engine.rules["government"]
        self.engine.rules["overlap"] = row, patterns
        self.assertEqual(len(self.check("Government", "Watu")), 1)
        self.assertIsNone(self.check("Lamu", "Nairobi")[0]["target_span"])

    def test_context(self):
        doc = {}
        self.check("County", "Kaunti", earlier=doc)
        self.assertIn("conflict", [x["rule_id"] for x in self.check("County","Wilaya",earlier=doc)])
        hit, = self.check("We left", "Watoto", context="Children played")
        self.assertEqual(hit["context_evidence"], "Children played")
        self.assertEqual(self.check("Students left","Watoto")[0]["severity"], "LOW")

    def test_more_quantities(self):
        for a,b in [("KSh 2.5 million","KES 2,500,000"), ("4.8%","asilimia 4.8"),
                    ("10.30 a.m.","10:30 a.m."), ("5 March 2026","Machi 5, 2026")]:
            self.assertFalse(self.check(a,b))
        for a,b in [("3 kg","3 km"), ("5","5 5"), ("10.30 a.m.","saa nne na nusu asubuhi"),
                    ("KES 6","USD 6"), ("4.8 percent","4.8")]:
            self.assertTrue(self.check(a,b))

    def test_no_network_or_model(self):
        subprocess.run([sys.executable, "-c", """
import sys
def audit(name,args):
    if name.startswith('socket.'):
        raise AssertionError(name)
sys.addaudithook(audit)
from scripts.run_semantic_diagnostics import Engine, Candidate
Engine().check(Candidate("County", "Wilaya"))
assert not {'torch','transformers','news.providers.nllb'} & sys.modules.keys()
"""], check=True)
