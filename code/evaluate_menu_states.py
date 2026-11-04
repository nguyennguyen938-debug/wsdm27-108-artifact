"""Locator comparison on two validated terminal actions from release-pair 2.
Keep separate from the first pair's initial-state mined-anchor targets.
"""
import difflib
import gzip
import hashlib
import json

from axtree import AXEngine
import enhanced_similo as S
import pages
import views
from probe_reprobreak_menu_states import ROOT, OUT, RESULT, sha


def aggregate(rows):
    names = sorted({name for r in rows for name in r["models"]})
    return {name:{"n":sum(name in r["models"] for r in rows),
                  "exact_hits":sum(bool(r["models"].get(name,{}).get("exact_hit")) for r in rows),
                  "action_hits":sum(bool(r["models"].get(name,{}).get("action_hit")) for r in rows)} for name in names}


def main():
    result = ROOT/"results/reprobreak_menu_baselines_v2.json"
    if result.exists():
        raise FileExistsError("Preserve prior evaluation")
    source = json.loads(RESULT.read_text())
    if not source["complete"] or not all(r["eligible"] for r in source["comparisons"]):
        raise RuntimeError("Probe validation incomplete")
    engine = AXEngine(viewport={"width":1200,"height":1020})
    rows, diagnoses = [], []
    try:
        for comparison in source["comparisons"]:
            case = comparison["case_id"]
            captures = {v:source["captures"][f"{case}_{v}"] for v in ("old","new")}
            roots, features = {}, {}
            for version, capture in captures.items():
                html = gzip.open(OUT/capture["file"],"rt").read()
                if hashlib.sha256(html.encode()).hexdigest() != capture["html_sha256"]:
                    raise RuntimeError("Captured page changed")
                roots[version] = pages.parse(html)
                page = engine.ctx.new_page()
                try:
                    page.set_content(html,wait_until="domcontentloaded")
                    target = page.locator(capture["endpoint"])
                    if target.count()!=1 or target.get_attribute("data-mid")!=capture["mark"] or not target.is_visible():
                        raise RuntimeError("Frozen target replay failed")
                    features[version] = S.extract(page)
                finally:
                    page.close()
            row = {"case_id":case, "frontier":comparison["pointed_ax_equal"], "models":{}}
            old_mark, gold = captures["old"]["mark"], captures["new"]["mark"]
            def add(name, mark):
                row["models"][name] = {"mark":mark,"exact_hit":mark==gold,
                    "action_hit":views.hit(roots["new"],mark,[gold])}
            add("released_action_chain",None)
            locator = views.record_locators(roots["old"],pages.by_mid(roots["old"])[old_mark])
            for method in ("xpath","idxpath","attr"):
                add(method,views.replay(roots["new"],locator,method))
            old_ax,new_ax = (views.ax_candidates(captures[v]["frozen_ax"]) for v in ("old","new"))
            old_hits = {c["mark"] for c in old_ax if views.hit(roots["old"],c["mark"],[old_mark])}
            add("ax_rolename",views.rolename_replay(old_ax,old_hits,new_ax))
            old_by = {c["mark"]:c for c in features["old"]}
            if old_mark not in old_by:
                row["similo_exclusion"] = "old target absent from released extractor pool"
            else:
                for name,order in S.rankings(old_by[old_mark],features["old"],features["new"]).items():
                    add("legacy_"+name,features["new"][order[0]]["mark"] if order else None)
            rows.append(row)
            normalize = lambda n:{k:n[k] for k in ("role","name","depth","states","value")}
            before,after = ([normalize(n) for n in captures[v]["frozen_ax"]] for v in ("old","new"))
            match = difflib.SequenceMatcher(a=[json.dumps(n,sort_keys=True) for n in before],
                b=[json.dumps(n,sort_keys=True) for n in after],autojunk=False)
            diagnoses.append({"case_id":case,"old_ax_nodes":len(before),"new_ax_nodes":len(after),
                "changed_blocks":[{"op":op,"old":before[a:b],"new":after[c:d]} for op,a,b,c,d in match.get_opcodes() if op!="equal"]})
    finally:
        engine.close()
    before = aggregate(rows); after = aggregate([r for r in rows if not r["frontier"]])
    output = {"protocol":"stateful-menu-locator-probe-v1", "probe_source_sha256":sha(RESULT),
        "source_port":S.provenance(),"n":len(rows),"n_release_pairs":1,
        "filtered":sum(r["frontier"] for r in rows),"before_filter":before,"after_filter":after,
        "ranking_after_filter":"unchanged within this two-target panel; all targets retained" if before==after else "see counts",
        "scope":"Two terminal actions from two sequential source-prefix probes on /basic; not all 33 cases, not new independent sites; keep separate from initial-state anchor panel",
        "rows":rows,"ax_changes":diagnoses}
    with result.open("x") as out:
        json.dump(output,out,indent=2)
    macros = {"menuProbeN":len(rows),"menuProbeFiltered":output["filtered"],
              "menuProbeVon":before["legacy_von"]["exact_hits"],"menuProbeHybrid":before["legacy_hybrid"]["exact_hits"]}
    (ROOT.parent/"manuscript/menu-probe-numbers.tex").write_text("% Generated by evaluate_menu_states.py\n"+
        "".join("\\newcommand{\\%s}{%d}\n" % (k,v) for k,v in macros.items()))
    print(json.dumps({k:v for k,v in output.items() if k not in ("rows","source_port","ax_changes")},indent=2))


if __name__ == "__main__":
    main()
