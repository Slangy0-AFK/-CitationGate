"""Tests for the source-independence check."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from independence import SourceGraph


class TestIndependence(unittest.TestCase):
    def test_two_separate_roots_independent(self):
        g = SourceGraph()
        g.add_source("paper-a", supports=["claim-1"])
        g.add_source("paper-b", supports=["claim-1"])
        r = g.independence_report("claim-1")
        self.assertEqual(r["verdict"], "INDEPENDENT")
        self.assertEqual(r["independent_count"], 2)
        self.assertEqual(r["root_origins"], ["paper-a", "paper-b"])
        self.assertFalse(r["common_mode_risk"])

    def test_three_sources_one_origin_common_mode(self):
        g = SourceGraph()
        g.add_source("origin", supports=[])
        g.add_source("s1", supports=["claim-x"])
        g.add_source("s2", supports=["claim-x"])
        g.add_source("s3", supports=["claim-x"])
        g.add_derivation("s1", "origin")
        g.add_derivation("s2", "s1")  # chain: s2 -> s1 -> origin
        g.add_derivation("s3", "origin")
        r = g.independence_report("claim-x")
        self.assertEqual(r["verdict"], "COMMON_MODE")
        self.assertEqual(r["independent_count"], 1)
        self.assertEqual(r["root_origins"], ["origin"])
        self.assertTrue(r["common_mode_risk"])

    def test_no_backers_no_evidence(self):
        g = SourceGraph()
        g.add_source("lonely", supports=["other-claim"])
        r = g.independence_report("claim-nobody-backs")
        self.assertEqual(r["verdict"], "NO_EVIDENCE")
        self.assertEqual(r["backers"], [])
        self.assertEqual(r["independent_count"], 0)
        self.assertFalse(r["common_mode_risk"])

    def test_derivation_cycle_resolves(self):
        g = SourceGraph()
        g.add_source("a", supports=["claim-cyc"])
        g.add_source("b", supports=["claim-cyc"])
        g.add_derivation("a", "b")
        g.add_derivation("b", "a")  # cycle a <-> b
        # Must not hang; both resolve to a single root.
        self.assertEqual(len(g.roots("a")), 1)
        r = g.independence_report("claim-cyc")
        self.assertEqual(r["independent_count"], 1)
        self.assertEqual(r["verdict"], "COMMON_MODE")

    def test_mixed_two_roots_four_backers(self):
        g = SourceGraph()
        g.add_source("root-1", supports=["claim-m"])
        g.add_source("copy-1", supports=["claim-m"])
        g.add_derivation("copy-1", "root-1")
        g.add_source("root-2", supports=["claim-m"])
        g.add_source("copy-2", supports=["claim-m"])
        g.add_derivation("copy-2", "root-2")
        r = g.independence_report("claim-m")
        self.assertEqual(r["independent_count"], 2)
        self.assertEqual(r["verdict"], "INDEPENDENT")
        self.assertEqual(r["root_origins"], ["root-1", "root-2"])
        self.assertEqual(len(r["backers"]), 4)

    def test_hallucinated_citation_scenario(self):
        # 5 papers all citing 1 preprint: one real witness, not five.
        g = SourceGraph()
        g.add_source("preprint-0", supports=[])
        for i in range(1, 6):
            pid = f"paper-{i}"
            g.add_source(pid, supports=["claim-h"])
            g.add_derivation(pid, "preprint-0")
        r = g.independence_report("claim-h")
        self.assertEqual(r["verdict"], "COMMON_MODE")
        self.assertEqual(r["independent_count"], 1)
        self.assertEqual(r["root_origins"], ["preprint-0"])
        self.assertTrue(r["common_mode_risk"])
        self.assertEqual(len(r["backers"]), 5)

    def test_audit_all_covers_every_claim(self):
        g = SourceGraph()
        g.add_source("a", supports=["c1", "c2"])
        g.add_source("b", supports=["c1"])
        report = g.audit_all()
        self.assertEqual(sorted(report), ["c1", "c2"])
        self.assertEqual(report["c1"]["verdict"], "INDEPENDENT")
        self.assertEqual(report["c2"]["verdict"], "COMMON_MODE")


if __name__ == "__main__":
    unittest.main()
