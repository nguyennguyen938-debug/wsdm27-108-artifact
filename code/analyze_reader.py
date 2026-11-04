"""Stronger reader: Qwen2.5-32B as grounder (run tag _q32, no repair) on clean, Attr, Wrap and All pages,
with the same MiniLM shortlists as the 7B run. Per view: clean and All accuracy, break rate inside the
page-level frontier, and the paired AX-minus-MindAct difference. -> results/reader_q32.json"""
import gzip, json, os, sys, random, collections
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M
from analyze_m2w import boot_ci, mean

def main(tag="_q32"):
    idx = {r["sid"]: r for r in M.index()}
    ax_same = {}
    for fn in os.listdir(M.VDIR):
        if not fn.endswith(".json.gz"): continue
        rec = json.load(gzip.open(os.path.join(M.VDIR, fn), "rt")); b = rec["variants"]["BASE"]["ax_sig"]
        for op in ("ATTR", "WRAP"):
            v = rec["variants"][op]; ax_same[(rec["sid"], op)] = any(v["applied"].values()) and v["ax_sig"] == b
    rows = {}
    for fn in os.listdir(M.R):
        if fn.startswith("m2w_llm_ground%s." % tag) or fn == "m2w_llm_ground%s.jsonl" % tag:
            for r in M.load_jsonl(os.path.join(M.R, fn)): rows[(r["sid"], r["op"])] = r["g"]
    rng = random.Random(0); out = {"tag": tag, "n_rows": len(rows), "views": {}}
    for v in ("ax", "mindact", "rawdom"):
        acc = {}
        for op in ("BASE", "ALL"):
            by = collections.defaultdict(list)
            for (s, o), g in rows.items():
                if o == op: by[idx[s]["task_id"]].append(1.0 * g[v]["hit"])
            acc[op] = boot_ci(by, mean, rng)
        br = collections.defaultdict(list)
        for (s, o), g in rows.items():
            if o in ("ATTR", "WRAP") and ax_same.get((s, o)) and (s, "BASE") in rows and rows[(s, "BASE")][v]["hit"]:
                br[idx[s]["task_id"]].append(1.0 * (not g[v]["hit"]))
        out["views"][v] = {"clean": acc["BASE"], "all": acc["ALL"], "frontier_break": boot_ci(br, mean, rng),
                           "parse_fail": mean([1.0 * bool(g[v].get("parse_fail")) for g in rows.values()])}
    d = collections.defaultdict(list)
    for (s, o), g in rows.items():
        if o == "BASE": d[idx[s]["task_id"]].append(1.0 * g["ax"]["hit"] - 1.0 * g["mindact"]["hit"])
    out["ax_minus_mindact_clean"] = boot_ci(d, mean, rng)
    json.dump(out, open(os.path.join(M.R, "reader%s.json" % tag), "w"), indent=1); print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_q32")
