import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import export_public_results as pub

SID = "099a9da4-c8db-4900-ada2-76600f3655a4_00"


class FieldPolicyTests(unittest.TestCase):
    def test_banned_field_names_rejected_at_any_depth(self):
        for key in ["rep", "text", "name", "label", "query", "intent", "prompt", "reply", "new_label", "shortlist",
                    "sentence", "html", "title", "task"]:
            with self.subTest(key=key):
                self.assertTrue(pub.violations({"g": [{"a": {key: "Add to cart"}}]}))
                self.assertTrue(pub.violations({key.upper(): ["Add to cart"]}))

    def test_free_text_under_unknown_field_rejected(self):
        self.assertTrue(pub.violations({"foo": "Add the red kettle to the cart"}))
        self.assertTrue(pub.violations({"foo": "x" * 81}))
        self.assertTrue(pub.violations({"mark": "Add"}))                 # id fields hold ids only
        self.assertTrue(pub.violations({"intent": "Book a flight to Rome"}))

    def test_numbers_ids_hashes_and_tags_accepted(self):
        row = {"sid": SID, "task_id": SID[:36], "op": "ATTR", "hit": True, "p_yes": 0.25, "unit": "__unmarked__",
               "mark": "12", "sha256": "0" * 64, "model": "Qwen/Qwen2.5-7B-Instruct-AWQ", "intent": "lf2",
               "note": "A caveat the authors wrote.", "ci": "11.1 [7.7, 15.3]", "x": None}
        self.assertEqual(pub.violations(row), [])

    def test_banned_name_as_a_counter_is_not_text(self):
        self.assertEqual(pub.violations({"changed_attributes": {"title": 114}}), [])
        self.assertEqual(pub.violations({"single_family_reversions": {"title": {"restores_full_ax": True, "nodes": 3}}}), [])
        self.assertTrue(pub.violations({"changed_attributes": {"title": "Home"}}))

    def test_identity_and_paths_rejected(self):
        for blob in [("C:" + chr(92) + "Users" + chr(92) + "someone").encode(), b"/Users/someone/x", b"mail me at a.b@example.com"]:
            with self.subTest(blob=blob):
                self.assertTrue(pub.scan_bytes("a.md", blob))
        self.assertTrue(pub.scan_bytes("a.json", b'{"t": "2026-10-06T09:24:16+0700"}'))    # a local UTC offset
        self.assertEqual(pub.scan_bytes("a.json", b'{"t": "2026-10-06T02:24:16Z"}'), [])
        self.assertEqual(pub.scan_bytes("a.md", b"| slice | n steps |\n| full | 546 |\n"), [])

    def test_jsonl_rows_are_checked_line_by_line(self):
        good = json.dumps({"sid": SID, "hit": True}) + "\n"
        bad = json.dumps({"sid": SID, "reply": "Click Search"}) + "\n"
        self.assertEqual(pub.scan_bytes("a.jsonl", (good * 3).encode()), [])
        self.assertTrue(pub.scan_bytes("a.jsonl", (good + bad).encode()))


class ShippedFileTests(unittest.TestCase):
    """Run in the package and in the working copy: every public result file that is present passes."""

    def present(self):
        return [n for n in pub.PUBLIC_RESULTS if (ROOT / n).is_file()]

    def test_every_present_public_file_passes_the_policy(self):
        for name in self.present():
            with self.subTest(name=name):
                self.assertEqual(pub.scan_file(ROOT / name), [])

    def test_generated_rows_carry_only_listed_fields(self):
        for name in pub.GENERATED:
            path = ROOT / name
            base = Path(name).name
            if not path.is_file() or base not in pub.ROW_KEYS:
                continue
            with self.subTest(name=name):
                for line in path.read_text(encoding="utf-8").splitlines():
                    row = json.loads(line)
                    self.assertLessEqual(set(row), pub.ROW_KEYS[base])
                    if "_outcomes_llm_" in base:
                        for cell in row["g"].values():
                            self.assertLessEqual(set(cell), pub.CELL_KEYS)
                            for att in cell.get("attempts", []):
                                self.assertLessEqual(set(att), pub.ATTEMPT_KEYS)

    @unittest.skipUnless((ROOT / "results_public/m2w_steps.jsonl").is_file() and (ROOT / "results/m2w_summary_q7.json").is_file(),
                         "needs the public step files and the shipped summary")
    def test_recomputed_point_estimates_equal_the_shipped_summary(self):
        import recompute_public as rp
        tab, fr, n_steps, n_tasks = rp.table1_stats("m2w_outcomes_embpick.jsonl", "m2w_outcomes_llm_q7.jsonl", B=3)
        summary = json.loads((ROOT / "results/m2w_summary_q7.json").read_text(encoding="utf-8"))
        self.assertEqual((n_steps, n_tasks), (summary["n_steps"], summary["n_tasks"]))
        for g, _, _ in rp.ROWS:
            self.assertEqual(tab[g]["BASE"]["acc"][0], summary["grounders"][g]["BASE"]["acc"][0], g)
            self.assertEqual(fr[g]["break_rate"], summary["frontier_accuracy"][g]["break_rate"], g)
            self.assertEqual(fr[g]["net_change"], summary["frontier_accuracy"][g]["net_change"], g)


if __name__ == "__main__":
    unittest.main()
