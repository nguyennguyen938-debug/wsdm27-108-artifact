"""Serving-noise check: re-issue a sample of cached grounding prompts without the cache and
count answers that differ from the cached answer. Writes results/server_determinism.json."""
import json, os, random, sqlite3, sys
sys.path.insert(0, os.path.dirname(__file__))
import llm

def main(n=300):
    con = sqlite3.connect(llm._DB)
    rows = con.execute("select prompt, out, model from c where prompt like 'You are operating a web page%' and model=?", (llm.MODEL,)).fetchall()
    random.Random(0).shuffle(rows); rows = rows[:n]
    diff = 0; res = []
    for p, o, m in rows:
        o2 = llm.chat(p, m, num_predict=6, use_cache=False)
        d = o2.strip() != o.strip(); diff += d
        if d: res.append({"cached": o, "replay": o2})
    out = {"model": llm.MODEL, "backend": llm.BACKEND, "n": len(rows), "n_different": diff, "rate": diff / max(len(rows), 1), "examples": res[:20]}
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "..", "results", "server_determinism%s.json" % os.environ.get("RUN_TAG", "")), "w"), indent=1)
    print(out["n"], out["n_different"])

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
