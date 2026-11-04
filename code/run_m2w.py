"""Mind2Web experiment driver (synthetic drift operators).

  python run_m2w.py compile   semantic action per step + label paraphrase (LLM)
  python run_m2w.py views [shard nshards]   build page variants, AX trees, candidates, non-LLM grounders
  python run_m2w.py ground    LLM grounders (MindAct-style, raw DOM, AX) with verification and repair
"""
import gzip, json, os, random, re, sys, time, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import pages, operators, views
from pages import parse, serialise, by_mid

A = os.path.join(os.path.dirname(__file__), "..")
D, R = os.path.join(A, "data"), os.path.join(A, "results")
VDIR = os.path.join(D, "m2w_views")
VARIANTS = ["BASE"] + operators.OPS
TOPK, MAX_REPAIR = 15, int(os.environ.get("MAX_REPAIR", "2"))

def index():
    idx = [json.loads(l) for l in open(os.path.join(D, "m2w_index.jsonl"))]
    seen = set()
    for r in idx:
        r["sid"] = r["page"][:-5]
    first = {}
    for r in idx:
        first.setdefault(r["website"], r["task_id"])
    for r in idx:
        r["llm_subset"] = first[r["website"]] == r["task_id"]
    return idx

def load_jsonl(p):
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []

# ---------------- compile ----------------
COMPILE = """A user is doing this task on a website: {task}
Steps already done: {prev}
Next recorded step: {rep}
(The recorded format is [element type] label -> OPERATION: value.)
Rewrite the next step as one short instruction that says what to do and on which kind of control, in plain words that would still make sense after a redesign of the site. Reply with the instruction only."""
PARA = """Rewrite this user-interface label with different words that mean the same thing. Keep names, numbers, dates and prices unchanged. If it cannot be reworded, for example because it is only a name or a number, reply SAME.
Label: "{x}"
Reply with the new label only."""

def cmd_compile(workers=6):
    import llm, threading
    from concurrent.futures import ThreadPoolExecutor
    idx = index()
    out_p = os.path.join(R, "m2w_compiled.jsonl")
    done = {r["sid"] for r in load_jsonl(out_p)}
    idx.sort(key=lambda r: (not r["llm_subset"], r["sid"]))
    lock = threading.Lock()
    f = open(out_p, "a")
    def one(r):
        q = llm.chat(COMPILE.format(task=r["task"], prev="; ".join(r["prev_reprs"][-3:]) or "none", rep=r["action_repr"]), num_predict=48).strip().split("\n")[0]
        root = parse(open(os.path.join(D, "m2w_pages", r["page"]), encoding="utf-8").read())
        tgt = by_mid(root).get(r["pos"][0])
        src = operators.label_source(tgt) if tgt is not None else None
        new = None
        if src is not None and 1 < len(src[2]) <= 120:
            a = llm.chat(PARA.format(x=src[2]), num_predict=40).strip().split("\n")[0].strip().strip('"')
            if a and a.upper() != "SAME" and len(a) <= 160: new = a
        with lock:
            f.write(json.dumps({"sid": r["sid"], "query": q, "label": src[2] if src else None, "label_kind": src[0] if src else None, "new_label": new}) + "\n"); f.flush()
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, [r for r in idx if r["sid"] not in done]))
    print("compiled", len(load_jsonl(out_p)))

# ---------------- views ----------------
def build_variant(r, op, comp):
    html = open(os.path.join(D, "m2w_pages", r["page"]), encoding="utf-8").read()
    root = parse(html)
    mids = by_mid(root)
    tgt = mids.get(r["pos"][0])
    applied = {}
    if op != "BASE":
        applied = operators.apply(op, root, tgt, "%s|%s|0" % (r["sid"], op), new_label=(comp or {}).get("new_label"))
    return root, applied

def view_of(root, engine, pos, loc=None, tprops=None, cand_rule=None, use_geom=False):
    html = serialise(root)
    raw = engine.ax(html)
    root2 = parse(html)          # what the browser saw
    mids = by_mid(root2)
    av = views.ax_view(raw)
    unit = {}
    def unit_of(m):
        if m not in unit:
            e = mids.get(m); u = operators.interactive_unit(e) if e is not None else None
            unit[m] = (u.get("data-mid") if u is not None and u.get("data-mid") else m)
        return unit[m]
    axc = views.ax_candidates(av)
    for c in axc: c["hit"] = views.hit(root2, c["mark"], pos, mids); c["unit"] = unit_of(c["mark"])
    domc = views.dom_candidates(root2, cand_rule)
    for c in domc: c["hit"] = views.hit(root2, c["mark"], pos, mids); c["unit"] = unit_of(c["mark"])
    v = {"ax_sig": views.ax_signature(av), "ax_sig_nomark": views.ax_signature(av, False), "n_ax": len(av), "ax": axc, "dom": domc}
    if loc is not None:
        rp = {}
        for k in ("xpath", "idxpath", "attr"):
            m = views.replay(root2, loc, k)
            rp[k] = {"mark": m, "hit": views.hit(root2, m, pos, mids) if m else False, "unit": unit_of(m) if m else None}
        v["replay"] = rp
    if tprops is not None:
        props = []
        for el in views.similo_candidates(root2):
            p = views.similo_props(root2, el); p["mark"] = el.get("data-mid"); props.append(p)
        for g in ((False, True) if use_geom else (False,)):
            if g: views.add_neighbor_text(props)
            best, bs = None, -1
            for p in props:
                s = views.similo_score(tprops, p, use_geom=g)
                if s > bs: bs, best = s, p
            m = best["mark"] if best else None
            v["similo_geom" if g else "similo"] = {"mark": m, "hit": views.hit(root2, m, pos, mids) if m else False, "unit": unit_of(m) if m else None}
    return v

def cmd_views(shard=0, nshards=1):
    from axtree import AXEngine
    os.makedirs(VDIR, exist_ok=True)
    idx = index()
    comp = {r["sid"]: r for r in load_jsonl(os.path.join(R, "m2w_compiled.jsonl"))}
    idx.sort(key=lambda r: (not r["llm_subset"], r["sid"]))
    eng = AXEngine()
    n = 0
    for i, r in enumerate(idx):
        if i % nshards != shard or r["sid"] not in comp: continue
        outp = os.path.join(VDIR, r["sid"] + ".json.gz")
        if os.path.exists(outp): continue
        try:
            base_root, _ = build_variant(r, "BASE", None)
            mids = by_mid(base_root); tgt = mids[r["pos"][0]]
            loc = views.record_locators(base_root, tgt)
            tprops = views.similo_props(base_root, tgt)
            rec = {"sid": r["sid"], "chromium": eng.version, "locator": loc, "variants": {}}
            for op in VARIANTS:
                root, applied = build_variant(r, op, comp[r["sid"]])
                v = view_of(root, eng, r["pos"], loc, tprops)
                v["applied"] = applied
                rec["variants"][op] = v
            with gzip.open(outp + ".tmp", "wt") as f: json.dump(rec, f)
            os.replace(outp + ".tmp", outp); n += 1
        except Exception as e:
            print("ERR", r["sid"], repr(e)[:300], flush=True)
        if n % 20 == 0: print(shard, n, time.strftime("%H:%M:%S"), flush=True)
    eng.close()

# ---------------- LLM grounding ----------------
GROUND = """You are operating a web page. Choose the element to act on for the current step.
Task: {task}
Step: {query}
Elements:
{els}
Reply with the number of the single best element."""
VERIFY = """A web agent must perform this step on a web page.
Task: {task}
Step: {query}
It chose this element: {rep}
Will acting on this element perform the step? Answer yes or no."""

import threading
_enc, _enc_lock = None, threading.Lock()
class _HFEncoder:
    """all-MiniLM-L6-v2 through plain transformers (mean pooling, L2 normalisation), used where
    sentence-transformers is not installable; same weights and pooling as the packaged model."""
    def __init__(self, name, device):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch, self.device = torch, device
        revision = os.environ.get("ENC_REVISION", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41")
        self.tok = AutoTokenizer.from_pretrained(name, revision=revision); self.m = AutoModel.from_pretrained(name, revision=revision).to(device).eval()
    def encode(self, texts, batch_size=256, **kw):
        import numpy as np
        torch = self.torch; out = []
        with torch.no_grad():
            for i in range(0, len(texts), batch_size):
                b = self.tok(texts[i:i + batch_size], padding=True, truncation=True, max_length=256, return_tensors="pt").to(self.device)
                h = self.m(**b).last_hidden_state; mask = b["attention_mask"].unsqueeze(-1).float()
                e = (h * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
                out.append(torch.nn.functional.normalize(e, dim=-1).cpu().numpy())
        if self.device == "cuda": torch.cuda.empty_cache()      # keep the shared GPU slice small
        return np.concatenate(out)

def encoder():
    global _enc
    if _enc is None:
        name, dev = "sentence-transformers/all-MiniLM-L6-v2", os.environ.get("ENC_DEVICE", "mps")
        if os.environ.get("ENC_IMPL", "st") == "st":
            from sentence_transformers import SentenceTransformer
            _enc = SentenceTransformer(name, device=dev, revision=os.environ.get("ENC_REVISION", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"))
        else:
            _enc = _HFEncoder(name, dev)
    return _enc

_vec = {}
def embed(texts):
    """MiniLM vectors with a per-process memo keyed by string (pages share most candidate strings)."""
    import numpy as np
    with _enc_lock:
        miss = [t for t in dict.fromkeys(texts) if t not in _vec]
        if miss:
            if len(_vec) + len(miss) > 400000: _vec.clear(); miss = list(dict.fromkeys(texts))
            if os.environ.get("ENC_IMPL", "st") == "st":
                E = encoder().encode(miss, batch_size=256, normalize_embeddings=True, show_progress_bar=False)
            else:
                E = encoder().encode(miss)
            for t, e in zip(miss, E): _vec[t] = e
        return np.stack([_vec[t] for t in texts])

def topk(query, cands, key, k=TOPK, exclude=()):
    pool = [c for c in cands if c["mark"] not in exclude]
    if not pool: return []
    E = embed([query] + [c[key] for c in pool])
    s = E[1:] @ E[0]
    order = sorted(range(len(pool)), key=lambda i: (-float(s[i]), i))[:k]
    return [pool[i] for i in sorted(order)]      # document order

REASK = "\nAnswer with one number between 1 and {n} and nothing else."

def llm_pick(task, query, short, key, stats=None):
    """Constrained choice among the shortlist indices. An unparsable answer is re-asked once and then
    recorded as a failure (no element selected); there is no silent fallback to the first candidate."""
    import llm
    if not short: return None
    n = len(short)
    els = "\n".join("%d. %s" % (i + 1, c[key][:300]) for i, c in enumerate(short))
    prompt = GROUND.format(task=task, query=query, els=els)
    choices = [str(i) for i in range(1, n + 1)]
    for attempt in range(2):
        a = llm.chat(prompt if attempt == 0 else prompt + REASK.format(n=n), num_predict=4, choices=choices)
        m = re.fullmatch(r"\s*(\d+)\s*\.?\s*", a or "")
        if m and 1 <= int(m.group(1)) <= n:
            if stats is not None: stats["reask"] = attempt
            return short[int(m.group(1)) - 1]
    if stats is not None: stats["parse_fail"] = True; stats["raw"] = (a or "")[:40]
    return None

def verify(task, query, cand, key):
    """verifier score P(yes) that acting on the candidate performs the step"""
    import llm
    return llm.yes_prob(VERIFY.format(task=task, query=query, rep=cand[key][:300]))

def ground_variant(task, query, v, grounders=("ax", "mindact", "rawdom"), repair=True):
    """One constrained LLM pick per grounder. For the AX grounder also the full proposal chain: proposal j
    is the pick after excluding proposals 0..j-1, with its verifier score, and the shortlist it came from,
    so that any verified-repair policy and any later verifier can be evaluated from the same log."""
    rows = {}
    for g in grounders:
        cands = v["ax"] if g == "ax" else v["dom"]
        key = "rep" if g == "ax" else g
        short = topk(query, cands, key)
        st = {}
        c = llm_pick(task, query, short, key, st)
        row = {"mark": c["mark"] if c else None, "hit": bool(c and c["hit"]), "unit": c["unit"] if c else None,
               "parse_fail": bool(st.get("parse_fail")), "reask": st.get("reask", 0),
               "gold_in_topk": any(x["hit"] for x in short), "gold_in_cands": any(x["hit"] for x in cands), "n_cands": len(cands)}
        if g == "ax" and repair:
            row["shortlist"] = [{"mark": x["mark"], "hit": bool(x["hit"]), "unit": x["unit"], "rep": x[key][:300]} for x in short]
            att, cur, cur_short = [], c, short
            for j in range(MAX_REPAIR + 1):
                if cur is None: break
                py = verify(task, query, cur, key)
                att.append({"mark": cur["mark"], "hit": bool(cur["hit"]), "unit": cur["unit"], "p_yes": py, "accept": py >= 0.5})
                cur_short = [x for x in cur_short if x["mark"] != cur["mark"]]
                if j == MAX_REPAIR or not cur_short: break
                st2 = {}
                cur = llm_pick(task, query, cur_short, key, st2)
                if st2.get("parse_fail"): row["chain_parse_fail"] = True; break
            row["attempts"] = att
        rows[g] = row
    return rows

INTENT_SFX = os.environ.get("INTENTS", "")          # "" original intents, "_lf" label-free intents

def cmd_ground(workers=6, subset_only=os.environ.get("SUBSET_ONLY", "1") == "1"):
    import threading
    from concurrent.futures import ThreadPoolExecutor
    idx = index()
    comp = {r["sid"]: r for r in load_jsonl(os.path.join(R, "m2w_compiled%s.jsonl" % INTENT_SFX)) if r.get("query")}
    tag = os.environ.get("RUN_TAG", ""); shard, nsh = int(os.environ.get("SHARD", "0")), int(os.environ.get("NSHARDS", "1"))
    tag = tag + INTENT_SFX
    outp = os.path.join(R, "m2w_llm_ground%s%s.jsonl" % (tag, ".%d" % shard if nsh > 1 else ""))
    done = set()
    for fn in os.listdir(R):
        if fn.startswith("m2w_llm_ground%s." % tag):
            done |= {(r["sid"], r["op"]) for r in load_jsonl(os.path.join(R, fn))}
    idx = [r for r in idx if (r["llm_subset"] or not subset_only)]
    tasks = sorted({r["task_id"] for r in idx})
    random.Random(0).shuffle(tasks)
    torder = {t: i for i, t in enumerate(tasks)}
    idx.sort(key=lambda r: (torder[r["task_id"]], r["step"]))
    idx = [r for r in idx if torder[r["task_id"]] % nsh == shard]
    lock = threading.Lock()
    f = open(outp, "a")
    def one(r):
        vp = os.path.join(VDIR, r["sid"] + ".json.gz")
        if not os.path.exists(vp) or r["sid"] not in comp: return
        subset = [o for o in os.environ.get("OPS_SUBSET", "").split(",") if o]
        todo = [op for op in VARIANTS if (r["sid"], op) not in done and (not subset or op in subset)]
        if not todo: return
        rec = json.load(gzip.open(vp, "rt"))
        for op in todo:
            v = rec["variants"][op]
            if op != "BASE" and not any(v["applied"].values()): continue     # operator not applicable
            t0 = time.time()
            try:
                rows = ground_variant(r["task"], comp[r["sid"]]["query"], v, repair=os.environ.get("NO_REPAIR", "0") != "1")
            except Exception as e:
                print("ERR", r["sid"], op, repr(e)[:200], flush=True); continue
            with lock:
                f.write(json.dumps({"sid": r["sid"], "op": op, "g": rows, "secs": round(time.time() - t0, 1)}) + "\n"); f.flush()
        print(r["sid"], time.strftime("%H:%M:%S"), flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, idx))

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "compile": cmd_compile()
    elif c == "views": cmd_views(*[int(x) for x in sys.argv[2:4]])
    elif c == "ground": cmd_ground(*[int(x) for x in sys.argv[2:3]])
