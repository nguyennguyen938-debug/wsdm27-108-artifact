"""Label-free step intents: the intent may not contain any content word of the target's visible or
accessible label (nor a word sharing a 5-character prefix with one). Generated with a re-ask loop and
checked mechanically; intents that still quote the label after 3 attempts are dropped and counted.

  python labelfree.py m2w|real        -> results/{m2w,real}_compiled_lf.jsonl
  python labelfree.py audit           -> results/intent_quote_audit.json (quote rates of all intent sets)
"""
import json, os, re, sys, gzip
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M

STOP = set("""a an the and or of to in on for with by at from as is are be this that these those it its your you
our we all any more most other some such into over under then than here there click link button page site select
open go see view use""".split())

def words(label):
    return sorted({w for w in re.findall(r"[a-z0-9]+", (label or "").lower()) if (len(w) >= 3 or w.isdigit()) and w not in STOP})

def quotes(intent, banned):
    toks = re.findall(r"[a-z0-9]+", (intent or "").lower())
    for b in banned:
        for t in toks:
            if t == b or (len(b) >= 5 and len(t) >= 5 and t[:5] == b[:5]): return True
    return False

LF_M2W = """A user is doing this task on a website: {task}
Steps already done: {prev}
Next recorded step: {rep}
Rewrite the next step as one short instruction that says what to do, describing the control only by its purpose, in plain words that would still make sense after a redesign of the site. Do not use any of these words or any form of them: {banned}. Reply with the instruction only."""
LF_REAL = """This element is on the home page of the website {app}:
{desc}
Write one short instruction telling a user to operate this element, describing it only by its purpose or by what it leads to, in plain words that would still make sense after a redesign of the site. Do not use any of these words or any form of them: {banned}. Reply with the instruction only."""
FIX = "\nYour previous answer used a forbidden word. Rewrite it without any of: {banned}."

def gen(prompt, banned):
    import llm
    for k in range(3):
        q = llm.chat(prompt + (FIX.format(banned=", ".join(banned)) if k else ""), num_predict=60).strip().split("\n")[0].strip().strip('"')
        if q and not quotes(q, banned): return q, k
    return None, 3

def target_label_m2w(r):
    """label of the target: words of the recorded action label and of the target's AX name on the clean page"""
    lab = re.sub(r"^\[[^\]]*\]\s*", "", r["action_repr"]).split("->")[0].strip()
    rec = json.load(gzip.open(os.path.join(M.VDIR, r["sid"] + ".json.gz"), "rt"))
    names = [c["name"] for c in rec["variants"]["BASE"]["ax"] if c["hit"]][:2]
    return " ".join([lab] + names)

def paraphrase_words(sid, comp_orig):
    c = comp_orig.get(sid) or {}
    return words(c.get("new_label") or "")

def cmd(which, workers=16):
    from concurrent.futures import ThreadPoolExecutor
    import threading
    lock = threading.Lock()
    if which in ("m2w", "m2w2"):
        idx = [r for r in M.index() if os.path.exists(os.path.join(M.VDIR, r["sid"] + ".json.gz"))]
        comp_orig = {x["sid"]: x for x in M.load_jsonl(os.path.join(M.R, "m2w_compiled.jsonl"))}
        outp = os.path.join(M.R, "m2w_compiled_lf%s.jsonl" % ("2" if which == "m2w2" else "")); key = "sid"
        def make(r):
            banned = words(target_label_m2w(r))
            if which == "m2w2":       # also ban every content word of the synthetic Relabel paraphrase
                banned = sorted(set(banned) | set(paraphrase_words(r["sid"], comp_orig)))
            return LF_M2W.format(task=r["task"], prev="; ".join(r["prev_reprs"][-3:]) or "none", rep=r["action_repr"], banned=", ".join(banned) or "(none)"), banned
    else:
        idx = M.load_jsonl(os.path.join(M.D, "real_index.jsonl")); outp = os.path.join(M.R, "real_compiled_lf.jsonl"); key = "rid"
        def make(r):
            nm = re.findall(r'"([^"]*)"', r["old_desc"])
            banned = words(nm[0] if nm else r["old_desc"])
            return LF_REAL.format(app=r["app"], desc=r["old_desc"][:300], banned=", ".join(banned) or "(none)"), banned
    done = {x[key] for x in M.load_jsonl(outp)}
    f = open(outp, "a")
    def one(r):
        p, banned = make(r)
        q, tries = gen(p, banned)
        with lock: f.write(json.dumps({key: r[key], "query": q, "banned": banned, "tries": tries, "dropped": q is None}) + "\n"); f.flush()
    with ThreadPoolExecutor(workers) as ex: list(ex.map(one, [r for r in idx if r[key] not in done]))

def audit():
    out = {}
    m2w = {r["sid"]: r for r in M.index()}
    for name, path, key in (("m2w_original", "m2w_compiled.jsonl", "sid"), ("m2w_labelfree", "m2w_compiled_lf.jsonl", "sid"), ("m2w_labelfree2", "m2w_compiled_lf2.jsonl", "sid")):
        rows = M.load_jsonl(os.path.join(M.R, path))
        if not rows: continue
        real_idx = {r["rid"]: r for r in M.load_jsonl(os.path.join(M.D, "real_index.jsonl"))}
        n = q = drop = 0
        for x in rows:
            if x.get("dropped") or not x.get("query"): drop += 1; continue
            if key == "sid":
                if not os.path.exists(os.path.join(M.VDIR, x["sid"] + ".json.gz")): continue
                banned = x.get("banned") or words(target_label_m2w(m2w[x["sid"]]))
            else:
                if x["rid"] not in real_idx: continue
                nm = re.findall(r'"([^"]*)"', real_idx[x["rid"]]["old_desc"]); banned = x.get("banned") or words(nm[0] if nm else real_idx[x["rid"]]["old_desc"])
            n += 1; q += quotes(x["query"], banned) if banned else 0
        out[name] = {"n": n, "quote_label": q, "quote_rate": q / n if n else None, "dropped": drop}
    comp_orig = {x["sid"]: x for x in M.load_jsonl(os.path.join(M.R, "m2w_compiled.jsonl"))}
    for name, path in (("m2w_labelfree", "m2w_compiled_lf.jsonl"), ("m2w_labelfree2", "m2w_compiled_lf2.jsonl")):
        rows = [x for x in M.load_jsonl(os.path.join(M.R, path)) if x.get("query") and os.path.exists(os.path.join(M.VDIR, x["sid"] + ".json.gz"))]
        if not rows: continue
        rel = [x for x in rows if paraphrase_words(x["sid"], comp_orig)]
        leak = sum(1 for x in rel if quotes(x["query"], paraphrase_words(x["sid"], comp_orig)))
        task_has_label = sum(1 for x in rows if x.get("banned") and quotes(m2w[x["sid"]]["task"], words(target_label_m2w(m2w[x["sid"]]))))
        out.setdefault(name, {}).update({"n_with_paraphrase": len(rel), "paraphrase_leak": leak, "paraphrase_leak_rate": leak / len(rel) if rel else None,
                                         "empty_banned": sum(1 for x in rows if not x.get("banned")),
                                         "task_text_contains_label_word": task_has_label, "task_text_rate": task_has_label / len(rows)})
    json.dump(out, open(os.path.join(M.R, "intent_quote_audit.json"), "w"), indent=1); print(out)

if __name__ == "__main__":
    if sys.argv[1] == "audit": audit()
    else: cmd(sys.argv[1])
