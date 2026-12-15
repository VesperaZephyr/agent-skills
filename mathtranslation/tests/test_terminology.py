import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from terminology import Glossary


class TerminologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = Glossary()

    def test_complete_snapshot(self):
        summary = self.db.validate()
        self.assertEqual(summary["rows"], 3062)
        self.assertEqual(summary["policy"], {"confirmed": 3141, "exception": 93})
        self.assertEqual(summary["sources"], {"EN/ZH":1938, "EN":937, "ZH":35, "—":152})
        self.assertEqual(summary["comparison"], {"same":2613, "variant":212, "review":44, "supplement":193})

    def test_project_precedence(self):
        for term, old, new in [("proper morphism", "紧合态射", "真态射"),
                               ("ringed space", "环化空间", "戴环空间")]:
            result = self.db.lookup(term)
            self.assertEqual(result["policy"][0]["zh"], old)
            self.assertEqual(result["senses"][0]["zh"], new)
            self.assertEqual(result["senses"][0]["comparison"], "variant")
        self.assertEqual(self.db.lookup("horn")["senses"][0]["comparison"], "review")

    def test_merged_ids(self):
        cases = {"TS-0357":"TS-0356", "TS-0583":"TS-0878",
                 "TS-0700":"TS-1054", "TS-2156":"TS-2096"}
        for old, new in cases.items():
            self.assertEqual(self.db.lookup(old)["senses"][0]["id"], new)

    def test_contexts(self):
        for term in ["Cartan matrix", "character", "representation", "weight"]:
            rows = self.db.lookup(term)["senses"]
            self.assertEqual(len({r["disambig"] for r in rows if "disambig" in r}), 2)
        self.assertEqual({r["id"] for r in self.db.lookup("weight")["senses"]},
                         {"TS-1371", "TS-1372", "TS-1592"})
        self.assertEqual(len({r["subcategory"] for r in self.db.lookup("adjoint")["senses"]}), 2)

    def test_extras(self):
        self.assertIn("特征值", [r["zh"] for r in self.db.lookup("本征值")["senses"]])
        row = self.db.lookup("NEW-005")["senses"][0]
        self.assertEqual((row["zh"],row["comparison"]), ("线丛","supplement"))
        self.assertTrue(row["en_sources"] and row["zh_sources"])
        self.assertEqual(self.db.lookup("紧合态射")["senses"][0]["id"], "TS-0707")
        self.assertFalse(self.db.lookup("not-a-mathematical-term-00000")["senses"])
