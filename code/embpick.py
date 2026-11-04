"""Non-LLM locator-free grounders over all views: MiniLM top-1 on each representation (AX,
MindAct-style, raw DOM) and a lexical token-overlap matcher. Usage: embpick.py m2w|real"""
import gzip, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M, views
import numpy as np

def _encode(texts):
    if os.environ.get("ENC_IMPL", "st") == "st":
        return M.encoder().encode(texts, batch_size=256, normalize_embeddings=True, show_progress_bar=False)
    return M.encoder().encode(texts)

def picks_many(query, vs):
    """vs: {name: view}. Unique candidate strings are encoded once across all views."""
    uniq = {query: 0}
    for v in vs.values():
        for cands, key in ((v["ax"], "rep"), (v["dom"], "mindact"), (v["dom"], "rawdom")):
            for c in cands: uniq.setdefault(c[key], len(uniq))
    E = _encode(list(uniq)); q = E[0]
    res = {}
    for name, v in vs.items():
        out = {}
        for g, cands, key in (("emb_ax", v["ax"], "rep"), ("emb_mindact", v["dom"], "mindact"), ("emb_rawdom", v["dom"], "rawdom")):
            if not cands: out[g] = {"mark": None, "hit": False, "unit": None}; continue
            s = E[[uniq[c[key]] for c in cands]] @ q; c = cands[int(np.argmax(s))]
            out[g] = {"mark": c["mark"], "hit": bool(c["hit"]), "unit": c.get("unit")}
        for g, cands, key in (("lex_dom", v["dom"], "text"), ("lex_ax", v["ax"], "name")):
            m = views.lexical_best(query, cands, key)
            c = next((x for x in cands if x["mark"] == m), None)
            out[g] = {"mark": m, "hit": bool(c and c["hit"]), "unit": c.get("unit") if c else None}
        res[name] = out
    return res

def main(which):
    if which == "m2w":
        SFX = os.environ.get("INTENTS", "")
        comp = {r["sid"]: r for r in M.load_jsonl(os.path.join(M.R, "m2w_compiled%s.jsonl" % SFX)) if r.get("query")}
        shard, nsh = int(os.environ.get("SHARD", "0")), int(os.environ.get("NSHARDS", "1"))
        outp = os.path.join(M.R, "server_m2w_embpick%s%s.jsonl" % (SFX, ".%d" % shard if nsh > 1 else ""))
        done = set()
        for fn in os.listdir(M.R):
            if fn.startswith("server_m2w_embpick%s." % SFX) or fn == "server_m2w_embpick%s.jsonl" % SFX:
                done |= {r["sid"] for r in M.load_jsonl(os.path.join(M.R, fn))}
        with open(outp, "a") as f:
            for i, fn in enumerate(sorted(os.listdir(M.VDIR))):
                sid = fn[:-8]
                if i % nsh != shard: continue
                if not fn.endswith(".json.gz") or sid in done or sid not in comp: continue
                rec = json.load(gzip.open(os.path.join(M.VDIR, fn), "rt"))
                row = {"sid": sid, "ops": picks_many(comp[sid]["query"], rec["variants"])}
                f.write(json.dumps(row) + "\n"); f.flush()
    else:
        import run_real as RR
        SFX = os.environ.get("INTENTS", "")
        comp = {r["rid"]: r["query"] for r in M.load_jsonl(os.path.join(M.R, "real_compiled%s.jsonl" % SFX)) if r.get("query")}
        outp = os.path.join(M.R, "server_real_embpick%s.jsonl" % SFX)
        done = {r["rid"] for r in M.load_jsonl(outp)}
        with open(outp, "a") as f:
            for fn in sorted(os.listdir(RR.VDIR)):
                if not fn.endswith(".json.gz"): continue
                rec = json.load(gzip.open(os.path.join(RR.VDIR, fn), "rt"))
                for p in rec["pairs"]:
                    rid = "%s_%d" % (rec["app"], p["pair"])
                    if rid in done or rid not in comp: continue
                    vs = {}
                    for side in ("old", "new"):
                        hits = set(p[side + "_hits"])
                        vs[side] = {"ax": [dict(c, hit=c["mark"] in hits) for c in rec[side]["ax"]], "dom": [dict(c, hit=c["mark"] in hits) for c in rec[side]["dom"]]}
                    row = {"rid": rid, "sides": picks_many(comp[rid], vs)}
                    f.write(json.dumps(row) + "\n"); f.flush()

if __name__ == "__main__":
    main(sys.argv[1])
