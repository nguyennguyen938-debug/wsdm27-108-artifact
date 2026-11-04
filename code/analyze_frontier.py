"""Frontier extras: uncached re-issue (serving noise) and the fixed-candidate-set ablation.
-> results/frontier_extras<TAG>.json"""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M
TAG = sys.argv[1] if len(sys.argv) > 1 else "_q7"

def main():
    out = {}
    u = M.load_jsonl(os.path.join(M.R, "frontier_uncached%s.jsonl" % TAG))
    out["uncached"] = {"n": len(u), "same_prompt": sum(x["same_prompt"] for x in u),
                       "violations": sum(x["clean_unit"] != x["drift_unit"] for x in u if x["same_prompt"])}
    fs = M.load_jsonl(os.path.join(M.R, "fixedset%s.jsonl" % TAG))
    by = {(x["sid"], x["op"]): x["g"] for x in fs}
    res = {}
    for view in ("ax", "mindact", "rawdom"):
        n = viol = br = brn = acc_b = acc_d = 0
        for (sid, op), g in by.items():
            if op == "BASE" or (sid, "BASE") not in by: continue
            b, d = by[(sid, "BASE")][view], g[view]
            n += 1; viol += b["unit"] != d["unit"]; acc_b += b["hit"]; acc_d += d["hit"]
            if b["hit"]: brn += 1; br += not d["hit"]
        res[view] = {"n": n, "violation": viol / n if n else None, "break_rate": br / brn if brn else None,
                     "acc_clean": acc_b / n if n else None, "acc_drift": acc_d / n if n else None}
    out["fixed_candidate_set"] = res
    json.dump(out, open(os.path.join(M.R, "frontier_extras%s.json" % TAG), "w"), indent=1); print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
