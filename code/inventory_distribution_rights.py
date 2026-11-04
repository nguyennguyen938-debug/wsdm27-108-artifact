"""Local-only, fail-closed inventory of snapshot/derivative disposition.

This records exclusions and unresolved permissions, not a legal clearance.
Do not follow symlinks. Active files whose metadata changes during hashing are
marked unstable. Source checkouts/dependency caches are recorded as excluded
subtrees, not misrepresented as individually license-audited components.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

from package_artifact import ALLOW, POLICY

ROOT = Path(__file__).resolve().parents[1]
SOURCE_TREES = {
    "data/external/angular-slickgrid-source", "data/external/angular-slickgrid-old",
    "data/external/angular-slickgrid-new", "data/external/enhanced-similo",
    "data/external/yarn-cache-old", "data/external/yarn-cache-new",
    "data/external/angular-slickgrid-release2-old", "data/external/angular-slickgrid-release2-new",
    "data/external/yarn-cache-release2-old", "data/external/yarn-cache-release2-new",
}


def family(rel):
    if rel.startswith("data/real/similo_benchmark/"):
        return "similo_source_no_recorded_license"
    if rel.startswith(("data/real/", "data/real_views/", "data/real_views_oldport/")):
        return "archive_capture_or_descendant_excluded"
    if rel.startswith(("data/mind2web/", "data/m2w_pages/", "data/m2w_views/", "data/m2w_")):
        return "mind2web_dataset_license_not_individual_content_clearance"
    if rel.startswith("data/external/reprobreak/"):
        return "reprobreak_mit_release_component_rights_unresolved"
    if rel.startswith("data/external/reprobreak_"):
        return "rendered_release_or_derivative_embedded_rights_unresolved"
    if rel.startswith("results/"):
        return "result_or_model_derivative_content_not_cleared"
    return "unclassified_default_excluded"


def file_record(path, rel):
    record = {"path": rel, "family": family(rel), "disposition": "excluded",
              "individual_content_redistribution_cleared": False}
    if rel in ALLOW:
        raise RuntimeError(f"Snapshot/derivative scope overlaps shipping allowlist: {rel}")
    if path.is_symlink():
        return {**record, "kind": "symlink_not_followed", "sha256": None}
    before = path.stat()
    if not path.is_file():
        return {**record, "kind": "nonregular_not_read", "sha256": None}
    checksum = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024*1024), b""):
            checksum.update(chunk)
    after = path.stat()
    stable = (before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns)
    return {**record, "kind": "file", "bytes_before": before.st_size,
            "bytes_after": after.st_size, "mtime_ns_after": after.st_mtime_ns,
            "stable_during_hash": stable, "sha256": checksum.hexdigest() if stable else None}


def inventory(root):
    root = Path(root).resolve()
    records, excluded_subtrees = [], []
    for scope in ("data", "results"):
        for directory, dirs, files in os.walk(root/scope, followlinks=False):
            here = Path(directory)
            for name in list(dirs):
                path = here/name
                rel = path.relative_to(root).as_posix()
                if path.is_symlink():
                    records.append(file_record(path, rel)); dirs.remove(name)
                elif rel in SOURCE_TREES:
                    excluded_subtrees.append({"path": rel, "disposition": "excluded entire subtree",
                        "enumerated": False, "component_rights_clearance": "not established",
                        "reason": "External source/build/dependency tree; no exact allowlist path inside."})
                    if any(p == rel or p.startswith(rel+"/") for p in ALLOW):
                        raise RuntimeError("Source subtree has included path")
                    dirs.remove(name)
            for name in sorted(files):
                path = here/name
                records.append(file_record(path, path.relative_to(root).as_posix()))
    records.sort(key=lambda r: r["path"])
    return {"schema": 1, "checked_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Every file under data/results except explicitly listed excluded source/dependency subtrees; other paths default excluded by exact allowlist.",
        "not_a_permission_certificate": True,
        "rights_evidence": "RIGHTS.md and DATA.md; no new permission inferred from this inventory",
        "time_limit": "Point-in-time inventory; growing files flagged. Re-run before any distribution. Unknown future files remain excluded.",
        "shipping_policy": POLICY, "family_counts": dict(sorted(Counter(r["family"] for r in records).items())),
        "n_files_or_links": len(records), "n_unstable_hashes": sum(r.get("stable_during_hash") is False for r in records),
        "n_individually_cleared": 0, "excluded_source_subtrees": sorted(excluded_subtrees, key=lambda r:r["path"]),
        "files": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New local review JSON, outside data/results; never overwritten")
    args = parser.parse_args()
    if any(args.output.resolve().is_relative_to(ROOT/p) for p in ("data", "results")):
        raise RuntimeError("Keep inventory outside scanned trees")
    output = inventory(ROOT)
    with args.output.open("x") as target:
        json.dump(output, target, indent=2)
    print(json.dumps({k:v for k,v in output.items() if k != "files"}, indent=2))
