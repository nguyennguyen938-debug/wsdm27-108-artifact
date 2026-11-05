from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"code"))
from inventory_distribution_rights import inventory


class RightsInventoryTests(unittest.TestCase):
    def test_all_unknown_files_excluded_and_source_subtrees_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("data/m2w_pages/p.html", "results/cache_ship.sqlite", "data/new_family/p.html",
                        "data/external/angular-slickgrid-old/node_modules/p.html"):
                path = root/rel; path.parent.mkdir(parents=True, exist_ok=True); path.write_text("local fixture")
            try:
                (root/"data/link").symlink_to(root/"results", target_is_directory=True)
            except OSError:
                self.skipTest("this account cannot create symlinks (Windows without developer mode)")
            report = inventory(root)
            self.assertEqual(report["n_files_or_links"], 4)
            self.assertEqual(report["n_individually_cleared"], 0)
            self.assertEqual(len(report["excluded_source_subtrees"]), 1)
            self.assertTrue(all(r["disposition"] == "excluded" for r in report["files"]))
            self.assertEqual(next(r for r in report["files"] if r["path"] == "data/link")["kind"], "symlink_not_followed")
            self.assertTrue(all(r["sha256"] for r in report["files"] if r["kind"] == "file"))


if __name__ == "__main__":
    unittest.main()
