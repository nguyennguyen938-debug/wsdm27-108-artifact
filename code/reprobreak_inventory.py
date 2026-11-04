"""Inventory the released benchmark in read-only mode, before selecting cases.

Locator-change rows are NOT automatically ground-truth element correspondences.
Both release states must be rendered, old/new locators checked, and target identity
validated before any row enters the paired grounding experiment.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT / "data/external/reprobreak"
    db = folder / "ReproBreak.db"
    conn = sqlite3.connect("file:" + str(db) + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    integrity = conn.execute("PRAGMA quick_check").fetchone()[0]
    if integrity != "ok":
        raise ValueError(integrity)
    query = '''SELECT l.*, g.previous_sha, g.commit_date, b.reproduce_files_id
        FROM locator_change l JOIN locator_break b ON b.locator_change_id=l.id
        JOIN git_commit g ON g.sha=l.commit_sha AND g.repository_name=l.repository_name
        ORDER BY l.repository_name, l.commit_sha, l.id'''
    rows = [dict(r) for r in conn.execute(query)]
    per_repo = Counter(r["repository_name"] for r in rows)
    per_release = Counter((r["repository_name"], r["previous_sha"], r["commit_sha"]) for r in rows)
    summary = {"database_sha256": json.loads((folder / "acquisition.json").read_text())["database"]["sha256"],
               "sqlite_quick_check": integrity,
               "locator_changes": conn.execute("SELECT COUNT(*) FROM locator_change").fetchone()[0],
               "released_break_rows": len(rows), "unique_break_ids": len({r["id"] for r in rows}),
               "repositories": dict(sorted(per_repo.items())), "release_pairs": len(per_release),
               "pairs": [{"repository": repo, "old": old, "new": new, "n": n}
                         for (repo, old, new), n in sorted(per_release.items())],
               "warning": "No browser reproduction or target correspondence validated by this inventory."}
    (folder / "break_cases.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (ROOT / "results/reprobreak_inventory.json").write_text(json.dumps(summary, indent=2) + "\n")
    conn.close()
    print(json.dumps({k: v for k, v in summary.items() if k != "pairs"}, indent=2))


if __name__ == "__main__":
    main()
