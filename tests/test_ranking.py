from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from cross_encoder_rank import rank


class RankingTests(unittest.TestCase):
    def test_ties_stable_and_shortlist_document_order(self):
        c = [{"mark": str(i), "hit": i == 3} for i in range(4)]
        r = rank(c, [0, 2, 2, 4], k=3)
        self.assertEqual(r["top1_mark"], "3")
        self.assertEqual(r["shortlist_marks"], ["1", "2", "3"])
        self.assertTrue(r["gold_in_topk"])
        self.assertEqual(rank(c, [0, 2, 2, 1], k=1)["top1_mark"], "1")

    def test_empty_pool(self):
        r = rank([], [])
        self.assertFalse(r["gold_in_topk"])
        self.assertIsNone(r["top1_mark"])


if __name__ == "__main__":
    unittest.main()
