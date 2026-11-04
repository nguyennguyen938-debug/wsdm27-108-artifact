"""Verified repair on the logged proposal chains of the accessibility-tree grounder.

  predict TAG   pre-registered prediction. Reads ONLY clean-page (BASE) chains with the context
                verifier's scores and, for each drifted operator, the accuracy of the first proposal
                (which does not involve any verifier). Writes results/repair_prediction<TAG>.json and
                prints its SHA-256. Must be run before `measure`.
  measure TAG   measured outcomes for the same policies, per-fold errors of Eq. (1) against trivial
                estimators, oracle ceilings, verifier rates. Writes results/repair_summary<TAG>.json.

Verifiers: self = the grounder's own model shown only the chosen element (logged p_yes);
           ctx  = a stronger model shown task, step, the whole shortlist and the choice (verify_ctx).
"""
import hashlib, json, os, random, sys, collections
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M

OPS = ["ATTR", "WRAP", "RELABEL", "REORDER", "NAVMOVE", "ALL"]
GRID = [0.001, 0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9]

def load(tag):
    idx = {r["sid"]: r for r in M.index()}
    ctx = {x["key"]: x["p_yes_ctx"] for x in M.load_jsonl(os.path.join(M.R, "verify_ctx_m2w%s.jsonl" % tag))}
    chains = []
    for fn in sorted(os.listdir(M.R)):
        if not (fn.startswith("m2w_llm_ground%s." % tag) or fn == "m2w_llm_ground%s.jsonl" % tag): continue
        for r in M.load_jsonl(os.path.join(M.R, fn)):
            att = r["g"]["ax"].get("attempts") or []
            if not att: continue
            pc = ctx.get("%s|%s" % (r["sid"], r["op"]))
            for j, a in enumerate(att): a["p_ctx"] = pc[j] if pc and j < len(pc) else None
            chains.append({"sid": r["sid"], "op": r["op"], "task": idx[r["sid"]]["task_id"], "site": idx[r["sid"]]["website"], "att": att})
    return chains

def commit(att, r, key, t):
    for a in att[:r]:
        p = a.get(key)
        if p is not None and p >= t: return a["hit"]
    return att[min(r, len(att) - 1)]["hit"]

def proposer(ch):
    w = [c["att"] for c in ch if not c["att"][0]["hit"] and len(c["att"]) > 1]
    k = [c["att"] for c in ch if c["att"][0]["hit"] and len(c["att"]) > 1]
    return {"c1w": float(np.mean([a[1]["hit"] for a in w])) if w else 0.0, "d": float(np.mean([a[1]["hit"] for a in k])) if k else 0.0}

def roc(ch, key, t):
    pc = [c["att"][0][key] for c in ch if c["att"][0]["hit"] and c["att"][0].get(key) is not None]
    pw = [c["att"][0][key] for c in ch if not c["att"][0]["hit"] and c["att"][0].get(key) is not None]
    return {"FNR": float(np.mean([p < t for p in pc])) if pc else 0.0, "TNR": float(np.mean([p < t for p in pw])) if pw else 0.0}

def gain1(c0, pr, rc):
    """Eq. (2) with c_1 split by the correctness of proposal 0 (multiple acceptable elements allowed)"""
    return (1 - c0) * rc["TNR"] * pr["c1w"] - c0 * rc["FNR"] * (1 - pr["d"])

def predict(tag):
    chains = load(tag)
    base = [c for c in chains if c["op"] == "BASE"]
    pr = proposer(base)
    out = {"tag": tag, "inputs": "BASE chains with context-verifier scores; first-proposal accuracy per operator",
           "proposer_clean": pr, "roc_clean": {str(t): roc(base, "p_ctx", t) for t in GRID}, "pred": {}}
    for op in ["BASE"] + OPS:
        sel = [c for c in chains if c["op"] == op]
        c0 = float(np.mean([c["att"][0]["hit"] for c in sel]))
        g = {str(t): gain1(c0, pr, out["roc_clean"][str(t)]) for t in GRID}
        tbest = max(g, key=g.get)
        out["pred"][op] = {"n": len(sel), "eps0": 1 - c0, "gain_by_threshold": g, "t_star": float(tbest), "gain_at_t_star": g[tbest],
                           "repair_pays": g[tbest] > 0}
    p = os.path.join(M.R, "repair_prediction%s.json" % tag)
    s = json.dumps(out, indent=1, sort_keys=True); open(p, "w").write(s)
    print("sha256", hashlib.sha256(s.encode()).hexdigest())
    for op, v in out["pred"].items(): print(op, "eps0 %.3f t* %s gain %+.3f pays %s" % (v["eps0"], v["t_star"], v["gain_at_t_star"], v["repair_pays"]))

def boot_gain(sel, r, key, t, B=2000, seed=0):
    by = collections.defaultdict(list)
    for c in sel: by[c["task"]].append(commit(c["att"], r, key, t) - c["att"][0]["hit"])
    tasks = list(by); rng = random.Random(seed)
    est = float(np.mean([x for v in by.values() for x in v]))
    bs = [np.mean([x for tt in rng.choices(tasks, k=len(tasks)) for x in by[tt]]) for _ in range(B)]
    return [est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

def measure(tag):
    chains = load(tag)
    P = json.load(open(os.path.join(M.R, "repair_prediction%s.json" % tag)))
    out = {"tag": tag, "verifiers": {}, "oracle": {}, "preregistered": {}, "crossfit": {}}
    # verifier quality on first proposals
    for key in ("p_yes", "p_ctx"):
        pc = [c["att"][0][key] for c in chains if c["att"][0]["hit"] and c["att"][0].get(key) is not None]
        pw = [c["att"][0][key] for c in chains if not c["att"][0]["hit"] and c["att"][0].get(key) is not None]
        from scipy.stats import mannwhitneyu
        auc = float(mannwhitneyu(pc, pw).statistic / (len(pc) * len(pw))) if pc and pw else None
        out["verifiers"][key] = {"auc": auc, "alpha0_t05": float(np.mean([p < 0.5 for p in pc])), "beta0_t05": float(np.mean([p >= 0.5 for p in pw]))}
    # oracle ceilings
    for op in ["BASE"] + OPS:
        sel = [c["att"] for c in chains if c["op"] == op]
        out["oracle"][op] = {"P0": float(np.mean([a[0]["hit"] for a in sel])), "r1": float(np.mean([any(x["hit"] for x in a[:2]) for a in sel])),
                             "r3": float(np.mean([any(x["hit"] for x in a[:4]) for a in sel]))}
    # forecast scoring over the distinct drifted operators (Attr and Wrap duplicate the clean page)
    dist = ["RELABEL", "REORDER", "NAVMOVE", "ALL"]
    pre = {op: P["pred"][op]["gain_at_t_star"] for op in dist}
    meas = {}
    for op in dist:
        sel = [c for c in chains if c["op"] == op]
        meas[op] = float(np.mean([commit(c["att"], 1, "p_ctx", P["pred"][op]["t_star"]) - c["att"][0]["hit"] for c in sel]))
    out["forecast_scoring"] = {"operators": dist, "mae_forecast": float(np.mean([abs(pre[o] - meas[o]) for o in dist])),
                               "mae_null": float(np.mean([abs(meas[o]) for o in dist]))}
    # accuracy curves over r (threshold 0.5) for the figure
    out["curves"] = {}
    for op in ["BASE"] + OPS:
        sel = [c["att"] for c in chains if c["op"] == op]
        out["curves"][op] = {"oracle": [float(np.mean([any(x["hit"] for x in a[:r + 1]) for a in sel])) for r in range(4)],
                             "p_yes": [float(np.mean([commit(a, r, "p_yes", 0.5) for a in sel])) for r in range(4)],
                             "p_ctx": [float(np.mean([commit(a, r, "p_ctx", 0.5) for a in sel])) for r in range(4)]}
    # pre-registered: measured gain of one repair with the context verifier at the predicted threshold
    for op, pv in P["pred"].items():
        sel = [c for c in chains if c["op"] == op]
        out["preregistered"][op] = {"predicted": pv["gain_at_t_star"], "t_star": pv["t_star"], "measured": boot_gain(sel, 1, "p_ctx", pv["t_star"]),
                                    "measured_self_t05": boot_gain(sel, 1, "p_yes", 0.5),
                                    "measured_ctx_t05": boot_gain(sel, 1, "p_ctx", 0.5)}
    # components of Eq. (2) measured within each operator at the forecast threshold (diagnosis)
    out["components"] = {}
    for op, pv in P["pred"].items():
        sel = [c for c in chains if c["op"] == op]; t = pv["t_star"]
        pr, rc = proposer(sel), roc(sel, "p_ctx", t)
        c0 = float(np.mean([c["att"][0]["hit"] for c in sel]))
        out["components"][op] = {"t": t, "c1w": pr["c1w"], "d": pr["d"], "TNR": rc["TNR"], "FNR": rc["FNR"], "gain_in_operator": gain1(c0, pr, rc)}
    # per-fold held-out error of Eq. (1) vs trivial estimators (self verifier at 0.5, ctx verifier at 0.5)
    tasks = sorted({c["task"] for c in chains}); random.Random(1).shuffle(tasks); fold = {t: i % 5 for i, t in enumerate(tasks)}
    def eq1(train, test_c0, r, key, t):
        c = [[0, 0] for _ in range(r + 1)]; al = [[0, 0] for _ in range(r + 1)]; be = [[0, 0] for _ in range(r + 1)]
        for ch in train:
            for j in range(min(r + 1, len(ch["att"]))):
                a = ch["att"][j]; p = a.get(key); acc = p is not None and p >= t
                c[j][0] += a["hit"]; c[j][1] += 1
                if a["hit"]: al[j][0] += (not acc); al[j][1] += 1
                else: be[j][0] += acc; be[j][1] += 1
                if acc: break
        f = lambda v: [x[0] / x[1] if x[1] else 0.0 for x in v]
        cc, aa, bb = f(c), f(al), f(be); cc[0] = test_c0
        Rj, Pr = 1.0, 0.0
        for j in range(r): Pr += Rj * cc[j] * (1 - aa[j]); Rj *= cc[j] * aa[j] + (1 - cc[j]) * (1 - bb[j])
        return Pr + Rj * cc[r]
    for key in ("p_yes", "p_ctx"):
        res = {"eq1_same_op": [], "eq1_clean_transfer": [], "direct_same_op": [], "no_change": [], "groups": {}}
        rows_ = []
        for op in ["BASE"] + OPS:
            for r in (1, 2, 3):
                for f in range(5):
                    tr = [c for c in chains if fold[c["task"]] != f]; te = [c for c in chains if fold[c["task"]] == f and c["op"] == op]
                    if not te: continue
                    meas = float(np.mean([commit(c["att"], r, key, 0.5) for c in te]))
                    c0 = float(np.mean([c["att"][0]["hit"] for c in te]))        # the operator's offline drift error on the test fold
                    tr_op = [c for c in tr if c["op"] == op]; tr_b = [c for c in tr if c["op"] == "BASE"]
                    rows_.append({"op": op, "r": r, "fold": f, "measured": meas,
                                  "eq1_same_op": eq1(tr_op, c0, r, key, 0.5), "eq1_clean_transfer": eq1(tr_b, c0, r, key, 0.5),
                                  "direct_same_op": float(np.mean([commit(c["att"], r, key, 0.5) for c in tr_op])),
                                  "no_change": c0})
        for m in ("eq1_same_op", "eq1_clean_transfer", "direct_same_op", "no_change"):
            res[m] = float(np.mean([abs(x[m] - x["measured"]) for x in rows_]))
            for gname, ops in (("tree_kept", ("BASE", "ATTR", "WRAP")), ("tree_changed", ("RELABEL", "REORDER", "NAVMOVE", "ALL"))):
                res["groups"].setdefault(gname, {})[m] = float(np.mean([abs(x[m] - x["measured"]) for x in rows_ if x["op"] in ops]))
        out["crossfit"][key] = res
    json.dump(out, open(os.path.join(M.R, "repair_summary%s.json" % tag), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "crossfit"}, indent=0)[:3000]); print(json.dumps(out["crossfit"], indent=0))

if __name__ == "__main__":
    {"predict": predict, "measure": measure}[sys.argv[1]](sys.argv[2])
