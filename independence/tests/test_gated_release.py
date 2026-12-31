"""Tests for the gated release decision (grounding + independence)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gated_release import release_decision
from independence import SourceGraph

CHUNKS = ["Backups are retained for 30 days and verified weekly."]
GROUNDED_ANSWER = "Backups are retained for 30 days and verified weekly."
INVENTED_ANSWER = "Backups are kept forever on tapes stored in a mountain vault."


def independent_graph():
    g = SourceGraph()
    g.add_source("paper-a", supports=["claim-1"])
    g.add_source("paper-b", supports=["claim-1"])
    return g


def common_mode_graph():
    g = SourceGraph()
    g.add_source("origin", supports=[])
    for sid in ("s1", "s2", "s3"):
        g.add_source(sid, supports=["claim-1"])
        g.add_derivation(sid, "origin")
    return g


class TestGatedRelease(unittest.TestCase):
    def test_grounded_and_independent_releases(self):
        d = release_decision(GROUNDED_ANSWER, CHUNKS, "claim-1",
                             independent_graph())
        self.assertTrue(d["grounded"])
        self.assertEqual(d["independence"]["verdict"], "INDEPENDENT")
        self.assertTrue(d["release"])
        self.assertEqual(d["reason"], "grounded and independent")

    def test_grounded_but_common_mode_held(self):
        d = release_decision(GROUNDED_ANSWER, CHUNKS, "claim-1",
                             common_mode_graph())
        self.assertTrue(d["grounded"])
        self.assertEqual(d["independence"]["verdict"], "COMMON_MODE")
        self.assertFalse(d["release"])
        self.assertIn("common-mode", d["reason"])

    def test_invented_answer_held_not_grounded(self):
        d = release_decision(INVENTED_ANSWER, CHUNKS, "claim-1",
                             independent_graph())
        self.assertFalse(d["grounded"])
        self.assertFalse(d["release"])
        self.assertEqual(d["reason"], "held: not grounded")


if __name__ == "__main__":
    unittest.main()
