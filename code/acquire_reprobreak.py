"""Fetch the authors' immutable Zenodo release; never contact Wayback.

Only the released database and license are acquired, not its execution scripts.
HTTP refusals stop immediately. Existing completed downloads are checksum-verified.
"""
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data" / "external" / "reprobreak"
RECORD = "https://zenodo.org/api/records/21171968"
EXPECTED = {"ReproBreak-db.zip": "f6a50d8a3b3cfe82086bf7289c8f2464",
            "LICENSE": "f22195f66f4d1550fd67d6a0c5cad4e3"}
DATABASE_SHA256 = "3769f2296dd67c20ce138d5323cb10b90dc6088eb41f3f03bc6b1988b3f1aa91"


def digest(path, algorithm):
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(RECORD, timeout=60) as r:
        record = json.load(r)
    files = {f["key"]: f for f in record["files"]}
    provenance = {"record": RECORD, "doi": "10.5281/zenodo.21171968",
                  "license_declared_by_release": record["metadata"].get("license"),
                  "purpose": "real locator-change benchmark; not a snapshot-rights clearance",
                  "files": []}
    for name, expected in EXPECTED.items():
        source = files[name]
        assert source["checksum"] == "md5:" + expected, "Pinned release changed"
        target = DEST / name
        if not target.exists():
            temporary = DEST / (name + ".partial")
            if temporary.exists():
                raise RuntimeError(f"Incomplete prior download retained: {temporary}")
            print("Downloading", name, source["size"], flush=True)
            with urllib.request.urlopen(source["links"]["self"], timeout=120) as r, temporary.open("xb") as f:
                for block in iter(lambda: r.read(1024 * 1024), b""):
                    f.write(block)
            if digest(temporary, "md5") != expected:
                raise ValueError(f"Checksum mismatch: {temporary}")
            temporary.rename(target)
        if digest(target, "md5") != expected:
            raise ValueError(f"Existing file differs from release: {target}")
        provenance["files"].append({"name": name, "url": source["links"]["self"],
                                    "bytes": target.stat().st_size, "sha256": digest(target, "sha256"),
                                    "release_md5": expected})
    with zipfile.ZipFile(DEST / "ReproBreak-db.zip") as z:
        members = [x for x in z.infolist() if not x.is_dir() and Path(x.filename).name == "ReproBreak.db"]
        if len(members) != 1:
            raise ValueError("Expected exactly one database")
        target = DEST / "ReproBreak.db"
        if not target.exists():
            temporary = DEST / "ReproBreak.db.partial"
            with z.open(members[0]) as src, temporary.open("xb") as out:
                for block in iter(lambda: src.read(1024 * 1024), b""):
                    out.write(block)
            if digest(temporary, "sha256") != DATABASE_SHA256:
                raise ValueError("Extracted database differs from pinned release")
            temporary.rename(target)
        if digest(target, "sha256") != DATABASE_SHA256:
            raise ValueError("Existing database differs from pinned release")
        provenance["database"] = {"archive_member": members[0].filename,
                                  "bytes": target.stat().st_size, "sha256": digest(target, "sha256")}
    (DEST / "acquisition.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(json.dumps(provenance, indent=2), flush=True)


if __name__ == "__main__":
    main()
