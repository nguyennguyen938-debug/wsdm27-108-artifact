"""Same old pages/targets: real release versus held-out frequency-fit DOM edits.
Five seeded synthetic pages per route, no independent-release inference.
"""
from collections import defaultdict
import gzip
import hashlib
import json
import numpy as np

from axtree import AXEngine
from capture_reprobreak import OUT, ROOT, locate
from calibrate_release_edits import DEST
import enhanced_similo as S
import pages
import views


def main():
    manifest_path=ROOT/"results/reprobreak_edit_calibration.json"
    manifest=json.loads(manifest_path.read_text())
    manifest_sha=hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    validation=json.loads((ROOT/"results/reprobreak_initial_validation.json").read_text())
    groups=defaultdict(list)
    for t in validation["targets"]:groups[t["route"]].append(t)
    output_path=ROOT/"results/reprobreak_calibrated_rows.jsonl"
    previous=[json.loads(l) for l in output_path.read_text().splitlines()] if output_path.exists() else []
    if any(r["manifest_sha256"]!=manifest_sha or r.get("port_version")!=S.PORT_VERSION for r in previous):
        raise RuntimeError("Changed calibration manifest")
    done={(r["route"],r["seed"]) for r in previous}
    engine=AXEngine(viewport={"width":1200,"height":1020})
    try:
        with output_path.open("a") as out:
            for entry in manifest["synthetic_files"]:
                route,seed=entry["route"],entry["seed"]
                if (route,seed) in done:continue
                record=json.load(gzip.open(OUT/(route.lstrip("/")+".json.gz"),"rt"))
                oldhtml=gzip.open(OUT/record["versions"]["old"]["file"],"rt").read()
                oldroot=pages.parse(oldhtml)
                features_path=ROOT/f"data/external/reprobreak_features/{route.lstrip('/')}_old.json.gz"
                feature_record=json.load(gzip.open(features_path,"rt"))
                if feature_record.get("port_version")!=S.PORT_VERSION:
                    raise RuntimeError("Feature/scorer port version mismatch")
                if feature_record["html_sha256"]!=hashlib.sha256(oldhtml.encode()).hexdigest():
                    raise RuntimeError("Old feature source mismatch")
                old=feature_record["features"];oldby={e["mark"]:e for e in old}
                html=gzip.open(DEST/entry["file"],"rt").read()
                if hashlib.sha256(html.encode()).hexdigest()!=entry["sha256"]:
                    raise RuntimeError("Synthetic page checksum mismatch")
                root=pages.parse(html)
                page=engine.ctx.new_page()
                try:
                    page.set_content(html,wait_until="domcontentloaded")
                    new=S.extract(page)
                    av=views.ax_view(engine.ax("",page=page))
                    oldav=record["versions"]["old"]["frozen_ax"]
                    frontier=views.ax_signature(av)==views.ax_signature(oldav)
                    rows=[]
                    for target in groups[route]:
                        gold=target["old_mark"]
                        r={"old_mark":gold,"frontier":frontier,"models":{}}
                        rows.append(r)
                        def add(name,mark):
                            r["models"][name]={"mark":mark,"exact_hit":mark==gold,
                                               "action_hit":views.hit(root,mark,[gold])}
                        hits=locate(page,target["old_selector"]).evaluate_all("es=>es.map(e=>e.getAttribute('data-mid'))")
                        add("released_css",hits[0] if len(hits)==1 else None)
                        loc=views.record_locators(oldroot,pages.by_mid(oldroot)[gold])
                        for method in ("xpath","idxpath","attr"):
                            add(method,views.replay(root,loc,method))
                        oldc=views.ax_candidates(oldav)
                        acceptable={e["mark"] for e in oldc if views.hit(oldroot,e["mark"],[gold])}
                        add("ax_rolename",views.rolename_replay(oldc,acceptable,views.ax_candidates(av)))
                        for name,order in S.rankings(oldby[gold],old,new).items():
                            add("legacy_"+name,new[order[0]]["mark"] if order else None)
                    result={"route":route,"seed":seed,"manifest_sha256":manifest_sha,
                            "port_version":S.PORT_VERSION,
                            "html_sha256":entry["sha256"],"n_edits":entry["n_edits"],"frontier":frontier,"targets":rows}
                    out.write(json.dumps(result)+"\n");out.flush()
                    print(route,seed,"targets",len(rows),"AX_equal",frontier,flush=True)
                finally:
                    page.close()
    finally:
        engine.close()
    rows=[json.loads(l) for l in output_path.read_text().splitlines()]
    expected={(e["route"],e["seed"]) for e in manifest["synthetic_files"]}
    if len(rows)!=len(expected) or {(r["route"],r["seed"]) for r in rows}!=expected:
        raise RuntimeError("Incomplete or duplicate synthetic evaluation")
    real=json.loads((ROOT/"results/reprobreak_initial_baselines.json").read_text())
    real_by={(r["route"],r["old_mark"]):r for r in real["rows"]}
    models=sorted(real["before_frontier_filter"])
    summary={"protocol":manifest["protocol"],"n_commit_pairs":1,"n_unique_targets":len(real_by),
             "port_version":S.PORT_VERSION,
             "seeds":manifest["seeds"],"n_synthetic_target_instances":sum(len(r["targets"]) for r in rows),
             "real_frontier_fraction":sum(r["frontier"] for r in real_by.values())/len(real_by),
             "models":{},"limitations":["Leave-one-route-out within one chosen release pair, not held-out releases",
                 "Attribute-only calibrated extension, not original ATTR scramble", "Stylesheet/text/structural edits are unmodeled; exclusions in manifest",
                 "Seed ranges describe Monte Carlo variation only, not confidence intervals"]}
    frontier_by_seed=[]
    for seed in manifest["seeds"]:
        cell=[(page["route"],r) for page in rows if page["seed"]==seed for r in page["targets"]]
        if {(route,r["old_mark"]) for route,r in cell}!=set(real_by):
            raise RuntimeError("Real/synthetic target mismatch")
        frontier_by_seed.append(sum(r["frontier"] for _,r in cell)/len(cell))
    summary["synthetic_frontier_by_seed"]=frontier_by_seed
    for name in models:
        real_accuracy=np.mean([r["models"][name]["exact_hit"] for r in real_by.values()])
        seed_scores=[np.mean([r["models"][name]["exact_hit"] for page in rows if page["seed"]==seed for r in page["targets"]])
                     for seed in manifest["seeds"]]
        summary["models"][name]={"real_exact_accuracy":float(real_accuracy),"synthetic_exact_accuracy_by_seed":[float(x) for x in seed_scores],
                                "mean_synthetic_minus_real":float(np.mean(seed_scores)-real_accuracy)}
    (ROOT/"results/reprobreak_calibrated_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()
