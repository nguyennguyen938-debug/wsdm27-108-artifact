"""Context-aware verifier: re-score every logged proposal of the accessibility-tree grounder with a
stronger model that sees the task, the step, the whole shortlist and which element was chosen.
P(yes) from first-token log-probabilities (llm.yes_prob).
  python verify_ctx.py m2w|real RUN_TAG   -> results/verify_ctx_{m2w,real}<RUN_TAG>.jsonl"""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M, llm

VCTX = """A web agent must perform one step on a web page.
Task: {task}
Step: {query}
These are the candidate elements on the page:
{els}
The agent chose element {k}: {rep}
Is element {k} the right element to act on to perform this step? Answer yes or no."""

def jobs(which, tag):
    if which == "m2w":
        idx = {r["sid"]: r for r in M.index()}
        comp = {r["sid"]: r["query"] for r in M.load_jsonl(os.path.join(M.R, "m2w_compiled%s.jsonl" % os.environ.get("INTENTS", ""))) if r.get("query")}
        rows = M.load_jsonl(os.path.join(M.R, "m2w_llm_ground%s.jsonl" % tag))
        for r in rows:
            if r["sid"] in comp: yield ("%s|%s" % (r["sid"], r["op"]), idx[r["sid"]]["task"], comp[r["sid"]], r["g"]["ax"])
    else:
        comp = {r["rid"]: r["query"] for r in M.load_jsonl(os.path.join(M.R, "real_compiled%s.jsonl" % os.environ.get("INTENTS", ""))) if r.get("query")}
        for r in M.load_jsonl(os.path.join(M.R, "real_llm_ground%s.jsonl" % tag)):
            if r["rid"] in comp: yield ("%s|%s" % (r["rid"], r["side"]), "Use the home page of %s." % r["rid"].rsplit("_", 1)[0], comp[r["rid"]], r["g"]["ax"])

def main(which, tag, workers=32):
    outp = os.path.join(M.R, "verify_ctx_%s%s.jsonl" % (which, tag))
    done = {x["key"] for x in M.load_jsonl(outp)}
    lock = threading.Lock(); f = open(outp, "a")
    def one(job):
        key, task, query, g = job
        sl = g.get("shortlist") or []
        els = "\n".join("%d. %s" % (i + 1, c["rep"]) for i, c in enumerate(sl))
        pos = {c["mark"]: i + 1 for i, c in enumerate(sl)}
        ps = []
        for j, a in enumerate(g.get("attempts", [])):
            k = pos.get(a["mark"])
            if k is None or j >= 3: ps.append(None); continue        # proposal 3 is committed unconditionally for r <= 3
            ps.append(llm.yes_prob(VCTX.format(task=task, query=query, els=els, k=k, rep=sl[k - 1]["rep"])))
        with lock: f.write(json.dumps({"key": key, "p_yes_ctx": ps, "model": llm.MODEL}) + "\n"); f.flush()
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, [j for j in jobs(which, tag) if j[0] not in done]))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
