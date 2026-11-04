"""Inventory supplied CSS/script material for the evaluated Mind2Web snapshots.
This establishes what counterfactual inputs are available; it does not turn
capture-box/restoration discrepancies into causal CSS or script effects.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import pages

ROOT = Path(__file__).resolve().parents[1]


def resources(html):
    root = pages.parse(html)
    styles = root.xpath("//style")
    scripts = root.xpath("//script")
    links = [e for e in root.xpath("//link") if "stylesheet" in e.get("rel", "").lower().split()]
    return {"style_elements":len(styles),
            "nonempty_style_elements":sum(bool((e.text or "").strip()) for e in styles),
            "stylesheet_links":len(links), "stylesheet_links_with_href":sum(bool(e.get("href")) for e in links),
            "inline_style_attributes":len(root.xpath("//*[@style]")),
            "script_elements":len(scripts), "scripts_with_src":sum(bool(e.get("src")) for e in scripts),
            "nonempty_inline_scripts":sum(bool((e.text or "").strip()) for e in scripts if not e.get("src"))}


def main():
    out = ROOT/"results/snapshot_resource_inventory.json"
    if out.exists():
        raise FileExistsError("Preserve prior inventory")
    index = [json.loads(l) for l in (ROOT/"data/m2w_index.jsonl").read_text().splitlines()]
    expected = {r["page"][:-5] for r in index}
    rows, hashes = {}, {}
    for name in ("train_0.json", "train_10.json"):
        path = ROOT/"data/mind2web"/name
        with path.open("rb") as source:
            hashes[name] = hashlib.file_digest(source,"sha256").hexdigest()
        with path.open() as source:
            tasks = json.load(source)
        for task in tasks:
            for i, action in enumerate(task["actions"]):
                sid = task["annotation_id"]+"_%02d" % i
                if sid not in expected:
                    continue
                if sid in rows:
                    raise RuntimeError("Duplicate indexed raw snapshot")
                raw = action["raw_html"]
                rows[sid] = {"sid":sid, "file":name, "raw_html_sha256":hashlib.sha256(raw.encode()).hexdigest(),
                             "in_evaluated_cohort":(ROOT/f"data/m2w_views/{sid}.json.gz").exists(),
                             "resources":resources(raw)}
        del tasks
    if set(rows) != expected:
        raise RuntimeError("Missing indexed raw snapshots")
    totals, pages_with = Counter(), Counter()
    for row in rows.values():
        totals.update(row["resources"])
        pages_with.update({k:int(v>0) for k,v in row["resources"].items()})
    report = {"scope":"All indexed raw snapshots, including two excluded absent-gold steps",
              "n":len(rows), "evaluated_n":sum(r["in_evaluated_cohort"] for r in rows.values()),
              "source_files_sha256":hashes, "total_counts":dict(totals), "snapshots_with":dict(pages_with),
              "interpretation":"Presence/absence of resource material in the supplied DOM snapshot only. URLs do not imply archived bytes. No external resources fetched; no causal attribution.",
              "rows":list(rows.values())}
    with out.open("x") as dest:
        json.dump(report,dest,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2))


if __name__ == "__main__":
    main()
