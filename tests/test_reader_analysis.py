import copy
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"code"))
from analyze_reader_retrieval import PROTOCOL, index_unique, ratio_ci, validate_predictions, validate_provenance


class ReaderAnalysisTests(unittest.TestCase):
    def test_provenance_bound_to_preparation_runner_and_model(self):
        manifest = dict(inputs={"source": "h"}, view_file_sha256={"s": "v"}, reader=["model", "revision"])
        prep = dict(protocol=PROTOCOL, inputs=manifest["inputs"],
                    view_file_sha256=manifest["view_file_sha256"], code_sha256="runner")
        prov = dict(protocol=PROTOCOL, model="model", revision="revision", code_sha256="runner",
                    manifest_sha256="manifest", model_files_sha256={"weights": "w"})
        validate_provenance(manifest, prep, prov, "manifest", "runner", {"weights": "w"})
        for field, value in (("code_sha256", "changed"), ("revision", "other"),
                             ("manifest_sha256", "other"), ("model_files_sha256", {"weights": "changed"}),
                             ("protocol", "other")):
            with self.subTest(field=field):
                changed = copy.deepcopy(prov); changed[field] = value
                with self.assertRaises(RuntimeError):
                    validate_provenance(manifest, prep, changed, "manifest", "runner", {"weights": "w"})
        for field in ("inputs", "view_file_sha256", "code_sha256"):
            with self.subTest(preparation_field=field):
                changed = copy.deepcopy(prep); changed[field] = "changed"
                with self.assertRaises(RuntimeError):
                    validate_provenance(manifest, changed, prov, "manifest", "runner", {"weights": "w"})

    def test_ratio_uses_correct_count_denominator(self):
        self.assertEqual(ratio_ci([("a", 1, 1), ("b", 1, 9)])[0], .2)
        self.assertEqual(ratio_ci([("a", 0, 0)]), [None, None, None])

    def test_duplicate_and_incomplete_rejected(self):
        with self.assertRaises(RuntimeError):
            index_unique([{"key": "x"}, {"key": "x"}])
        with self.assertRaises(RuntimeError):
            validate_predictions({"x": {}}, [], "hash")

    def test_oracle_recomputed_after_selection(self):
        job = dict(key="x", sid="s", op="BASE", view="ax", retriever="minilm",
                   task_id="t", frontier=True, prompt_sha256="p", gold_in_topk=True, n_cands=2,
                   shortlist=[dict(mark="1", unit="u1", hit=False), dict(mark="2", unit="u2", hit=True)])
        row = {k: v for k, v in job.items() if k != "shortlist"}
        row.update(manifest_sha256="hash", choice_index=0, choice_mass=.5, n_tokens=50,
                   mark="1", unit="u1", hit=False)
        self.assertFalse(validate_predictions({"x": job}, [row], "hash")["x"]["hit"])
        wrong = copy.deepcopy(row); wrong["hit"] = True
        with self.assertRaises(RuntimeError):
            validate_predictions({"x": job}, [wrong], "hash")


if __name__ == "__main__":
    unittest.main()
