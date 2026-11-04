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
            dest.write_text("fixture " + p)
        for p in ["data/real/similo_pages/page.html", "data/real_views/derived.json",
                  "results/real_compiled.jsonl", "results/server_llm_cache_ship.sqlite",
                  "results/renamed_cache.sqlite", "code/new_unknown.py", "new_snapshot.html"]:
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
            p.symlink_to(root / "new_snapshot.html")
            with self.assertRaises(ValueError):
                ship.payload(root)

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
