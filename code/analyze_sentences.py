"""Paired task-bootstrap of the retention difference (label-free v2 minus label-quoting) for the
accessibility-tree LLM grounder, per operator. -> results/sentence_retention.json"""
import sys, os, json, random, collections
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import analyze_m2w as A

def pairs(idx, rows, meta, op):
    d = collections.defaultdict(list)
    for (s, o), g in rows.items():
        if o != op or "llm_ax" not in g or not meta[(s, op)]["applicable"]: continue
        b = rows.get((s, "BASE"), {}).get("llm_ax")
        if b is not None: d[idx[s]["task_id"]].append((b["hit"], g["llm_ax"]["hit"]))
    return d

def main():
    A.INT = ""; idx, rq, mq, _ = A.load()
    A.INT = "_lf2"; _, rf, mf, _ = A.load()
    out = {}
    for op in ("RELABEL", "REORDER", "NAVMOVE", "ALL"):
        dq, df = pairs(idx, rq, mq, op), pairs(idx, rf, mf, op)
        tasks = sorted(set(dq) & set(df)); rng = random.Random(0)
        def ret(d, ts):
            x = [v for t in ts for v in d[t]]; b = np.mean([a for a, _ in x]); return np.mean([c for _, c in x]) / b if b else np.nan
        est = ret(df, tasks) - ret(dq, tasks); bs = []
        for _ in range(2000):
            ts = rng.choices(tasks, k=len(tasks)); bs.append(ret(df, ts) - ret(dq, ts))
        out[op] = {"n_tasks": len(tasks), "diff": [float(est), float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]}
    json.dump(out, open(os.path.join(A.M.R, "sentence_retention.json"), "w"), indent=1); print(out)

if __name__ == "__main__":
    main()
