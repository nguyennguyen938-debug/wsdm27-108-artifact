import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import package_artifact as ship


class ShippingTests(unittest.TestCase):
    def fixture(self, root):
        for p in ship.ALLOW:
            dest = root / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            if p in ship.pub.PUBLIC_RESULTS:      # numeric result files must parse and pass the field policy
                body = {".json": "{}", ".jsonl": '{"sid": "099a9da4-c8db-4900-ada2-76600f3655a4_00", "hit": true}\n'}
                dest.write_text(body.get(dest.suffix, "% fixture\n"))
            else:
                dest.write_text("fixture " + p)
        for p in ["data/real/similo_pages/page.html", "data/real_views/derived.json",
                  "results/real_compiled.jsonl", "results/server_llm_cache_ship.sqlite",
                  "results/renamed_cache.sqlite", "results/m2w_compiled.jsonl", "results/m2w_llm_ground_q7.jsonl",
                  "results_public/unlisted_rows.jsonl", "code/new_unknown.py", "new_snapshot.html"]:
            dest = root / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text("MUST_NOT_SHIP")

    def test_excludes_unknown_captures_and_derivatives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            manifest = ship.build(root, root / "staging.zip")
            with zipfile.ZipFile(root / "staging.zip") as z:
                self.assertEqual(set(z.namelist()), set(ship.ALLOW) | {"SHIP-MANIFEST.json"})
                for row in manifest["files"]:
                    b = z.read(row["path"])
                    self.assertNotIn(b"MUST_NOT_SHIP", b)
                    self.assertEqual(hashlib.sha256(b).hexdigest(), row["sha256"])
                self.assertFalse(json.loads(z.read("SHIP-MANIFEST.json"))["contains_page_snapshots"])

    def test_symlink_in_allowlist_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            p = root / ship.ALLOW[0]
            p.unlink()
            try:
                p.symlink_to(root / "new_snapshot.html")
            except OSError:
                self.skipTest("this account cannot create symlinks (Windows without developer mode)")
            with self.assertRaises(ValueError):
                ship.payload(root)

    def test_result_file_with_page_text_field_rejected(self):
        bad_rows = ['{"sid": "099a9da4-c8db-4900-ada2-76600f3655a4_00", "op": "BASE", "text": "Add to cart"}\n',
                    '{"sid": "099a9da4-c8db-4900-ada2-76600f3655a4_00", "note_to_self": "Add the red kettle to the cart"}\n',
                    '{"sid": "099a9da4-c8db-4900-ada2-76600f3655a4_00", "g": {"ax": {"mark": "Add to cart"}}}\n']
        for body in bad_rows:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.fixture(root)
                (root / "results_public/m2w_flags.jsonl").write_text(body)
                with self.assertRaises(ValueError):
                    ship.payload(root)

    def test_result_file_with_local_path_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            (root / "results/revision/a1_tables.md").write_text("built in C:\\Users\\someone\\Downloads\n")
            with self.assertRaises(ValueError):
                ship.payload(root)

    def test_result_files_are_exact_paths(self):
        self.assertEqual(len(set(ship.ALLOW)), len(ship.ALLOW))
        for rel in ship.ALLOW:
            if rel.startswith(("results/", "results_public/")):
                self.assertIn(rel, ship.pub.PUBLIC_RESULTS)
                self.assertNotIn("*", rel)
                self.assertFalse(rel.endswith((".sqlite", ".gz")), rel)

    def test_existing_bundle_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            output = root / "keep.zip"
            output.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                ship.build(root, output)
            self.assertEqual(output.read_bytes(), b"original")


if __name__ == "__main__":
    unittest.main()
