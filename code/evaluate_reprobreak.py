"""Locator baselines on validated, deduplicated initial-state ReproBreak targets.
Descriptive one-commit-pair evidence only. Both exact-element and the manuscript's
action-equivalence oracle are reported. Selection uses no new-page oracle.
"""
from collections import defaultdict
import gzip
import hashlib
import json

from axtree import AXEngine
from capture_reprobreak import OUT, ROOT
import enhanced_similo as S
import pages
import views


def main():
    valid_path = ROOT / "results/reprobreak_initial_validation.json"
    valid = json.loads(valid_path.read_text())
    groups = defaultdict(list)
    for target in valid["targets"]:
        groups[target["route"]].append(target)
    engine = AXEngine(viewport={"width":1200,"height":1020})
    results = []
    feature_dir = ROOT / "data/external/reprobreak_features"
    feature_dir.mkdir(exist_ok=True)
    provenance = S.provenance()
    try:
        for route, targets in sorted(groups.items()):
            with gzip.open(OUT / (route.lstrip("/")+".json.gz"),"rt") as f:
                record = json.load(f)
            roots, features = {}, {}
            for version in ("old","new"):
                html = gzip.open(OUT / record["versions"][version]["file"],"rt").read()
                roots[version] = pages.parse(html)
                page = engine.ctx.new_page()
                try:
                    page.set_content(html,wait_until="domcontentloaded")
                    features[version] = S.extract(page)
                finally:
                    page.close()
                dest = feature_dir / f"{route.lstrip('/')}_{version}.json.gz"
                with gzip.open(dest,"wt") as f:
                    json.dump({"html_sha256":hashlib.sha256(html.encode()).hexdigest(),
                               "revision":S.REVISION,"port_version":S.PORT_VERSION,"features":features[version]},f)
            new_ax = views.ax_candidates(record["versions"]["new"]["frozen_ax"])
            old_ax = views.ax_candidates(record["versions"]["old"]["frozen_ax"])
            old_by = {e["mark"]:e for e in features["old"]}
            for t in targets:
                row = {"route":route,"old_mark":t["old_mark"],"new_mark":t["new_mark"],
                       "source_case_ids":t["source_case_ids"],"frontier":t["pointed_ax_equal"],
                       "n_old_candidates":len(features["old"]),"n_new_candidates":len(features["new"]),"models":{}}
                results.append(row)
                def add(name, mark):
                    row["models"][name] = {"mark":mark,"exact_hit":mark == t["new_mark"],
                                          "action_hit":views.hit(roots["new"],mark,[t["new_mark"]])}
                # Released old CSS selector is independently verified broken by the validation stage.
                add("released_css",None)
                loc = views.record_locators(roots["old"],pages.by_mid(roots["old"])[t["old_mark"]])
                for method in ("xpath","idxpath","attr"):
                    add(method,views.replay(roots["new"],loc,method))
                old_hits = {e["mark"] for e in old_ax if views.hit(roots["old"],e["mark"],[t["old_mark"]])}
                add("ax_rolename",views.rolename_replay(old_ax,old_hits,new_ax))
                if t["old_mark"] not in old_by:
                    row["enhanced_similo_exclusion"] = "old target absent from released extractor pool"
                    continue
                ranks = S.rankings(old_by[t["old_mark"]],features["old"],features["new"])
                for name, order in ranks.items():
                    add("legacy_"+name,features["new"][order[0]]["mark"] if order else None)
                print(route,t["old_mark"],"scored",flush=True)
    finally:
        engine.close()
    names = sorted({name for r in results for name in r["models"]})
    def aggregate(rows):
        return {name:{"n":sum(name in r["models"] for r in rows),
                      "exact_hits":sum(r["models"].get(name,{}).get("exact_hit",False) for r in rows),
                      "action_hits":sum(r["models"].get(name,{}).get("action_hit",False) for r in rows)} for name in names}
    before = aggregate(results)
    after = aggregate([r for r in results if not r["frontier"]])
    summary = {"protocol":"reprobreak-initial-baselines-v1","validation_sha256":hashlib.sha256(valid_path.read_bytes()).hexdigest(),
               "source":provenance,"n_unique_targets":len(results),"n_commit_pairs":1,
               "before_frontier_filter":before,"after_frontier_filter":after,
               "remaining_targets":sum(not r["frontier"] for r in results),
               "ranking_after_filter":"undefined: no remaining eligible targets" if all(r["frontier"] for r in results) else "see counts",
               "limitations":["Initial state only; not full stateful Cypress replay", "Single selected commit pair; no across-commit inference",
                              "Source-based Python port, not a run of the original Scala binary", "Exact-element and action-equivalence outcomes must not be conflated"],
               "rows":results}
    (ROOT / "results/reprobreak_initial_baselines.json").write_text(json.dumps(summary,indent=2)+"\n")
    values = {"releaseTargets":len(results),"releaseCases":valid["eligible_mined_cases"],
              "releasePairCases":valid["case_count"],"releaseAllCases":valid["full_benchmark_cases"],
              "releaseRoutes":len(groups),"releaseFiltered":sum(r["frontier"] for r in results),
              "releaseVonHits":before["legacy_von"]["exact_hits"],
              "releaseHybridHits":before["legacy_hybrid"]["exact_hits"]}
    (ROOT.parent / "manuscript/release-numbers.tex").write_text("% Generated by evaluate_reprobreak.py\n"+
        "".join("\\newcommand{\\%s}{%d}\n" % (k,v) for k,v in values.items()))
    print(json.dumps({k:v for k,v in summary.items() if k not in ("rows","source")},indent=2))


if __name__ == "__main__":
    main()
