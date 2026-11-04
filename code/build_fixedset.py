"""Fixed-candidate-set ablation inputs: for every frontier instance (operator leaves the AX tree
unchanged) and its clean page, take the MiniLM top-15 of the AX candidates and render exactly those
elements in all three views (AX, MindAct-style DOM, raw DOM), so that the views differ only in
representation. Writes data/fixedset.jsonl."""
import gzip, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M, views
from pages import serialise, parse, by_mid

def main():
    idx = {r["sid"]: r for r in M.index()}
    comp = {r["sid"]: r for r in M.load_jsonl(os.path.join(M.R, "m2w_compiled.jsonl"))}
    out = open(os.path.join(M.D, "fixedset.jsonl"), "w")
    for fn in sorted(f for f in os.listdir(M.VDIR) if f.endswith(".json.gz")):
        rec = json.load(gzip.open(os.path.join(M.VDIR, fn), "rt")); sid = rec["sid"]; r = idx[sid]
        base_sig = rec["variants"]["BASE"]["ax_sig"]
        ops = ["BASE"] + [op for op in ("ATTR", "WRAP", "RELABEL", "REORDER") if rec["variants"][op]["ax_sig"] == base_sig
                          and any(rec["variants"][op]["applied"].values())]
        if len(ops) == 1: continue
        for op in ops:
            v = rec["variants"][op]
            short = M.topk(comp[sid]["query"], v["ax"], "rep")
            marks = [c["mark"] for c in short]
            root, _ = M.build_variant(r, op, comp[sid]); root2 = parse(serialise(root)); mids = by_mid(root2)
            dc = {c["mark"]: c for c in views.dom_candidates(root2, cand_rule=lambda el: el.get("data-mid") in set(marks))}
            items = []
            for c in short:
                d = dc.get(c["mark"])
                items.append({"mark": c["mark"], "hit": c["hit"], "unit": c["unit"], "rep": c["rep"],
                              "mindact": d["mindact"] if d else c["rep"], "rawdom": d["rawdom"] if d else c["rep"]})
            out.write(json.dumps({"sid": sid, "op": op, "items": items}) + "\n")
    out.close()

if __name__ == "__main__":
    main()
