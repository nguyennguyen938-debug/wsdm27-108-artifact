"""Two frontier checks with the served LLM.
  fixedset : the three views pick among the same 15 elements (data/fixedset.jsonl) -> results/fixedset<TAG>.jsonl
  uncached : every frontier instance's AX prompt is re-issued with the cache bypassed, so a violation can
             only come from serving noise -> results/frontier_uncached<TAG>.jsonl"""
import gzip, json, os, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M, llm

TAG = os.environ.get("RUN_TAG", "")

def pick(task, query, items, key, use_cache=True):
    n = len(items)
    els = "\n".join("%d. %s" % (i + 1, c[key][:300]) for i, c in enumerate(items))
    a = llm.chat(M.GROUND.format(task=task, query=query, els=els), num_predict=4, choices=[str(i) for i in range(1, n + 1)], use_cache=use_cache)
    m = re.fullmatch(r"\s*(\d+)\s*", a or "")
    return items[int(m.group(1)) - 1] if m and 1 <= int(m.group(1)) <= n else None

def fixedset(workers=24):
    idx = {r["sid"]: r for r in M.index()}
    comp = {r["sid"]: r["query"] for r in M.load_jsonl(os.path.join(M.R, "m2w_compiled.jsonl"))}
    outp = os.path.join(M.R, "fixedset%s.jsonl" % TAG); done = {(x["sid"], x["op"]) for x in M.load_jsonl(outp)}
    lock = threading.Lock(); f = open(outp, "a")
    def one(x):
        res = {}
        for view, key in (("ax", "rep"), ("mindact", "mindact"), ("rawdom", "rawdom")):
            c = pick(idx[x["sid"]]["task"], comp[x["sid"]], x["items"], key)
            res[view] = {"mark": c["mark"] if c else None, "hit": bool(c and c["hit"]), "unit": c["unit"] if c else None}
        with lock: f.write(json.dumps({"sid": x["sid"], "op": x["op"], "g": res}) + "\n"); f.flush()
    jobs = [x for x in M.load_jsonl(os.path.join(M.D, "fixedset.jsonl")) if (x["sid"], x["op"]) not in done]
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, jobs))

def uncached(workers=24):
    idx = {r["sid"]: r for r in M.index()}
    comp = {r["sid"]: r["query"] for r in M.load_jsonl(os.path.join(M.R, "m2w_compiled.jsonl"))}
    outp = os.path.join(M.R, "frontier_uncached%s.jsonl" % TAG); done = {(x["sid"], x["op"]) for x in M.load_jsonl(outp)}
    lock = threading.Lock(); f = open(outp, "a")
    jobs = []
    for fn in sorted(x for x in os.listdir(M.VDIR) if x.endswith(".json.gz")):
        rec = json.load(gzip.open(os.path.join(M.VDIR, fn), "rt"))
        b = rec["variants"]["BASE"]
        for op, v in rec["variants"].items():
            if op == "BASE" or not any(v["applied"].values()) or v["ax_sig"] != b["ax_sig"] or (rec["sid"], op) in done: continue
            jobs.append((rec["sid"], op, b, v))
    def one(j):
        sid, op, b, v = j
        q = comp[sid]; t = idx[sid]["task"]
        sb = M.topk(q, b["ax"], "rep"); sv = M.topk(q, v["ax"], "rep")
        cb = pick(t, q, sb, "rep", use_cache=True)              # the logged clean answer
        cv = pick(t, q, sv, "rep", use_cache=False)             # fresh call on the drifted page
        with lock:
            f.write(json.dumps({"sid": sid, "op": op, "same_prompt": [c["mark"] for c in sb] == [c["mark"] for c in sv],
                                "clean": cb["mark"] if cb else None, "drift_uncached": cv["mark"] if cv else None,
                                "clean_unit": cb["unit"] if cb else None, "drift_unit": cv["unit"] if cv else None}) + "\n"); f.flush()
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, jobs))

if __name__ == "__main__":
    {"fixedset": fixedset, "uncached": uncached}[sys.argv[1]]()
