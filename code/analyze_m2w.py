"""Analysis of the Mind2Web synthetic-drift experiment. Writes results/m2w_summary<TAG>.json.
usage: analyze_m2w.py [_vllm|''|_llama]   (LLM run tag)"""
import gzip, json, os, sys, glob, random, collections, math
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import run_m2w as M
import views
from sim_bound import P_exact

TAG = sys.argv[1] if len(sys.argv) > 1 else "_q7"
INT = os.environ.get("INTENTS", "")                 # "" original intents, "_lf" label-free intents
OPS = M.VARIANTS[1:]
NONLLM = ["xpath", "idxpath", "attr", "rolename", "similo"]
EMB = ["emb_ax", "emb_mindact", "emb_rawdom", "lex_dom", "lex_ax"]
LLM = ["llm_ax", "llm_mindact", "llm_rawdom"]
AX_FACTORING = ["llm_ax", "emb_ax", "lex_ax", "repair_r1", "repair_r2", "repair_r3"]
B = 2000

def commit(att, r):
    """element committed with at most r repairs"""
    for j, a in enumerate(att[:r]):
        if a["accept"]: return a
    return att[min(r, len(att) - 1)]

def load():
    idx = {r["sid"]: r for r in M.index()}
    rows = {}        # (sid, op) -> {grounder: {hit, unit}} ; plus meta
    meta = {}
    for fn in sorted(os.listdir(M.VDIR)):
        if not fn.endswith(".json.gz"): continue
        rec = json.load(gzip.open(os.path.join(M.VDIR, fn), "rt")); sid = rec["sid"]
        base = rec["variants"]["BASE"]
        for op, v in rec["variants"].items():
            ap = v.get("applied", {})
            applicable = True if op == "BASE" else (any(ap.values()) if op == "ALL" else bool(ap.get(op)))
            meta[(sid, op)] = {"applicable": applicable, "applied": ap, "ax_same": v["ax_sig"] == base["ax_sig"],
                               "ax_same_nomark": v["ax_sig_nomark"] == base["ax_sig_nomark"],
                               "gold_in_ax": any(c["hit"] for c in v["ax"]), "n_ax": len(v["ax"]), "n_dom": len(v["dom"])}
            g = {k: {"hit": v["replay"][k]["hit"], "unit": v["replay"][k]["unit"]} for k in ("xpath", "idxpath", "attr")}
            g["similo"] = {"hit": v["similo"]["hit"], "unit": v["similo"]["unit"]}
            bh = {c["mark"] for c in base["ax"] if c["hit"]}
            m = views.rolename_replay(base["ax"], bh, v["ax"])
            cm = next((c for c in v["ax"] if c["mark"] == m), None)
            g["rolename"] = {"hit": bool(cm and cm["hit"]), "unit": cm["unit"] if cm else None}
            rows[(sid, op)] = g
    emb_files = [fn for fn in sorted(glob.glob(os.path.join(M.R, "server_m2w_embpick%s*.jsonl" % INT)))
                 if INT or "_lf" not in os.path.basename(fn)]
    for r in [r for fn in emb_files for r in M.load_jsonl(fn)]:
        for op, g in r["ops"].items():
            if (r["sid"], op) in rows: rows[(r["sid"], op)].update(g)
    n_llm = 0
    for fn in glob.glob(os.path.join(M.R, "m2w_llm_ground%s%s*.jsonl" % (TAG, INT))):
        base = os.path.basename(fn)[len("m2w_llm_ground%s%s" % (TAG, INT)):]
        if not (base == ".jsonl" or base[1:-6].isdigit()): continue
        for r in M.load_jsonl(fn):
            k = (r["sid"], r["op"])
            if k not in rows: continue
            for g in ("ax", "mindact", "rawdom"):
                rows[k]["llm_" + g] = {"hit": r["g"][g]["hit"], "unit": r["g"][g]["unit"], "gold_in_topk": r["g"][g]["gold_in_topk"],
                                       "parse_fail": r["g"][g].get("parse_fail", None), "gold_in_cands": r["g"][g].get("gold_in_cands")}
            att = r["g"]["ax"].get("attempts")
            if att:
                rows[k]["attempts"] = att
                for rr in (1, 2, 3):
                    c = commit(att, rr); rows[k]["repair_r%d" % rr] = {"hit": c["hit"], "unit": c["unit"]}
            n_llm += 1
    return idx, rows, meta, n_llm

def boot_ci(vals_by_task, fn, rng):
    tasks = list(vals_by_task)
    est = fn([v for t in tasks for v in vals_by_task[t]])
    bs = []
    for _ in range(B):
        samp = [v for t in rng.choices(tasks, k=len(tasks)) for v in vals_by_task[t]]
        if samp: bs.append(fn(samp))
    bs = [b for b in bs if b is not None and not (isinstance(b, float) and math.isnan(b))]
    if est is None or not bs: return [est, None, None]
    return [est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

def mean(xs): return float(np.mean(xs)) if len(xs) else None

def main():
    rng = random.Random(0)
    idx, rows, meta, n_llm = load()
    sids = sorted({s for s, _ in rows})
    out = {"tag": TAG, "n_steps": len(sids), "n_tasks": len({idx[s]["task_id"] for s in sids}),
           "n_websites": len({idx[s]["website"] for s in sids}), "n_llm_rows": n_llm,
           "n_llm_steps": len({s for (s, op) in rows if "llm_ax" in rows[(s, op)]})}
    def get(sid, op, g):
        """outcome of grounder g on (sid, op); an inapplicable operator is the identity"""
        if not meta[(sid, op)]["applicable"]: op = "BASE"
        return rows.get((sid, op), {}).get(g)
    grounders = NONLLM + EMB + LLM + ["repair_r1", "repair_r2", "repair_r3"]
    # ---- operator applicability and AX preservation
    out["operators"] = {}
    for op in OPS:
        app = [s for s in sids if meta[(s, op)]["applicable"]]
        by_t = collections.defaultdict(list)
        for s in app: by_t[idx[s]["task_id"]].append(1.0 * meta[(s, op)]["ax_same"])
        out["operators"][op] = {"applicable": len(app), "applicable_frac": len(app) / len(sids),
                                "ax_preserved": boot_ci(by_t, mean, rng),
                                "ax_preserved_n": int(sum(meta[(s, op)]["ax_same"] for s in app)),
                                "ax_preserved_ignoring_markers": mean([1.0 * meta[(s, op)]["ax_same_nomark"] for s in app])}
    out["gold_in_ax_candidates_base"] = mean([1.0 * meta[(s, "BASE")]["gold_in_ax"] for s in sids])
    # ---- accuracy, violation, break rates per grounder x operator (applicable instances)
    tab = {}
    for g in grounders:
        tab[g] = {}
        have = [s for s in sids if rows.get((s, "BASE"), {}).get(g) is not None]
        by_t = collections.defaultdict(list)
        for s in have: by_t[idx[s]["task_id"]].append(1.0 * rows[(s, "BASE")][g]["hit"])
        tab[g]["BASE"] = {"n": len(have), "acc": boot_ci(by_t, mean, rng)}
        for op in OPS:
            app = [s for s in have if meta[(s, op)]["applicable"] and rows.get((s, op), {}).get(g) is not None]
            if not app: continue
            recs = collections.defaultdict(list)
            for s in app:
                b, v = rows[(s, "BASE")][g], rows[(s, op)][g]
                recs[idx[s]["task_id"]].append((b["hit"], v["hit"], b["unit"] != v["unit"], meta[(s, op)]["ax_same"]))
            f_acc = lambda xs: mean([x[1] for x in xs])
            f_base = lambda xs: mean([x[0] for x in xs])
            f_viol = lambda xs: mean([x[2] for x in xs])
            f_break = lambda xs: mean([1.0 - x[1] for x in xs if x[0]]) if any(x[0] for x in xs) else None
            f_ret = lambda xs: (mean([x[1] for x in xs]) / mean([x[0] for x in xs])) if mean([x[0] for x in xs]) else None
            f_vp = lambda xs: mean([x[2] for x in xs if x[3]]) if any(x[3] for x in xs) else None
            f_vn = lambda xs: mean([x[2] for x in xs if not x[3]]) if any(not x[3] for x in xs) else None
            allx = [x for t in recs for x in recs[t]]
            tab[g][op] = {"n": len(app), "acc": boot_ci(recs, f_acc, rng), "base_acc_same_items": f_base(allx),
                          "violation": boot_ci(recs, f_viol, rng), "break_rate": boot_ci(recs, f_break, rng),
                          "retention": boot_ci(recs, f_ret, rng),
                          "n_ax_preserved": sum(1 for x in allx if x[3]), "violations_ax_preserved": int(sum(x[2] for x in allx if x[3])),
                          "violation_ax_preserved": f_vp(allx), "violation_ax_changed": f_vn(allx),
                          "n_ax_changed": sum(1 for x in allx if not x[3])}
    out["grounders"] = tab
    # ---- frontier filter: pooled over operators, split by engine-verified AX preservation
    p1 = {}
    for g in grounders:
        a = [0, 0, 0, 0]
        for op in OPS[:-1]:
            t = tab[g].get(op)
            if not t: continue
            a[0] += t["n_ax_preserved"]; a[1] += t["violations_ax_preserved"]
            a[2] += t["n_ax_changed"]; a[3] += round((t["violation_ax_changed"] or 0) * t["n_ax_changed"])
        p1[g] = {"n_preserved": a[0], "viol_preserved": a[1], "rate_preserved": a[1] / a[0] if a[0] else None,
                 "n_changed": a[2], "viol_changed": a[3], "rate_changed": a[3] / a[2] if a[2] else None,
                 "factors_through_ax": g in AX_FACTORING}
    out["prop1"] = p1
    # ---- verified repair (legacy pooled analysis; see analyze_repair.py), cross-fitted over task folds
    tasks = sorted({idx[s]["task_id"] for s in sids}); random.Random(1).shuffle(tasks)
    fold = {t: i % 5 for i, t in enumerate(tasks)}
    att_rows = [(s, op, rows[(s, op)]["attempts"]) for (s, op) in rows if "attempts" in rows[(s, op)] and meta[(s, op)]["applicable"]]
    T = 0.5
    def rates_const(sel):
        """constant-rate model (assumptions U and V): c_j given all earlier wrong and rejected, pooled alpha/beta"""
        acc_w = rej_c = n_c = n_w = 0
        cw = collections.defaultdict(lambda: [0, 0]); u_viol = [0, 0]
        for s, op, att in sel:
            prev = True; lost = False
            for j, a_ in enumerate(att):
                if prev: cw[j][1] += 1; cw[j][0] += a_["hit"]
                if lost: u_viol[1] += 1; u_viol[0] += a_["hit"]
                if a_["hit"]: n_c += 1; rej_c += (not a_["accept"])
                else: n_w += 1; acc_w += a_["accept"]
                if a_["hit"] and not a_["accept"]: lost = True
                prev = prev and (not a_["hit"]) and (not a_["accept"])
        return {"alpha": rej_c / n_c if n_c else 0.0, "beta": acc_w / n_w if n_w else 0.0,
                "c": {j: (v[0] / v[1] if v[1] else 0.0) for j, v in cw.items()}, "u_violation": u_viol}
    def rates_gen(sel, r=3):
        """attempt-indexed model: c_j = P(proposal j correct | proposals < j rejected), alpha_j, beta_j at attempt j"""
        c = [[0, 0] for _ in range(r + 1)]; al = [[0, 0] for _ in range(r + 1)]; be = [[0, 0] for _ in range(r + 1)]
        for s, op, att in sel:
            for j in range(min(r + 1, len(att))):
                x = att[j]; c[j][0] += x["hit"]; c[j][1] += 1
                acc = x["p_yes"] >= T
                if x["hit"]: al[j][0] += (not acc); al[j][1] += 1
                else: be[j][0] += acc; be[j][1] += 1
                if acc: break
        f = lambda v: [x[0] / x[1] if x[1] else 0.0 for x in v]
        return {"c": f(c), "alpha": f(al), "beta": f(be), "n": [x[1] for x in c]}
    def P_gen(c, al, be):
        Rj, P = 1.0, 0.0; r = len(c) - 1
        for j in range(r):
            P += Rj * c[j] * (1 - al[j]); Rj *= c[j] * al[j] + (1 - c[j]) * (1 - be[j])
        return P + Rj * c[r]
    def gain1(c0, g):
        """P_1 - P_0 under the attempt-indexed model with first-proposal accuracy c0"""
        return -c0 * g["alpha"][0] + (c0 * g["alpha"][0] + (1 - c0) * (1 - g["beta"][0])) * g["c"][1]
    def eps_star(g):
        # gain1 = c1(1-b0) - c0[a0 + (1-b0)c1 - a0 c1]; zero at c0* -> eps* = 1 - c0*
        den = g["alpha"][0] + (1 - g["beta"][0]) * g["c"][1] - g["alpha"][0] * g["c"][1]
        return 1 - g["c"][1] * (1 - g["beta"][0]) / den if den > 0 else None
    G_all = rates_gen(att_rows); G_base = rates_gen([x for x in att_rows if x[1] == "BASE"])
    p2 = {"const_rates": rates_const(att_rows), "gen_rates": G_all, "gen_rates_clean": G_base,
          "eps_star": eps_star(G_all), "eps_star_clean": eps_star(G_base)}
    cr = p2["const_rates"]; c1c = cr["c"].get(1, 0.0)
    p2["eps_star_const"] = cr["alpha"] / (cr["alpha"] + (1 - cr["beta"]) * c1c)
    pred_rows = []
    for op in ["BASE"] + OPS:
        for r in (0, 1, 2, 3):
            meas, pc, pg, pt = [], [], [], []
            for f in range(5):
                tr = [x for x in att_rows if fold[idx[x[0]]["task_id"]] != f]
                te = [x for x in att_rows if fold[idx[x[0]]["task_id"]] == f and x[1] == op]
                if not te: continue
                c0 = mean([1.0 * x[2][0]["hit"] for x in tr if x[1] == op])      # offline drift error of the operator
                Rc = rates_const(tr)
                cc = [c0] + [Rc["c"].get(j, 0.0) for j in range(1, r + 1)]
                g_all = rates_gen(tr); g_cl = rates_gen([x for x in tr if x[1] == "BASE"])
                m = [commit(att, r)["hit"] for _, _, att in te]
                meas += m
                pc += [P_exact(cc, Rc["alpha"], Rc["beta"])] * len(m)
                pg += [P_gen([c0] + g_all["c"][1:r + 1], g_all["alpha"][:r + 1], g_all["beta"][:r + 1])] * len(m)
                pt += [P_gen([c0] + g_cl["c"][1:r + 1], g_cl["alpha"][:r + 1], g_cl["beta"][:r + 1])] * len(m)
            if meas:
                pred_rows.append({"op": op, "r": r, "n": len(meas), "measured": mean(meas), "pred_const": mean(pc), "pred_gen": mean(pg), "pred_transfer": mean(pt)})
    p2["crossfit"] = pred_rows
    rr = [x for x in pred_rows if x["r"] > 0]
    p2["mae_const"] = mean([abs(x["measured"] - x["pred_const"]) for x in rr])
    p2["mae_gen"] = mean([abs(x["measured"] - x["pred_gen"]) for x in rr])
    p2["mae_transfer"] = mean([abs(x["measured"] - x["pred_transfer"]) for x in rr])
    p2["mae_no_repair_baseline"] = mean([abs(x["measured"] - next(y["measured"] for y in pred_rows if y["op"] == x["op"] and y["r"] == 0)) for x in rr])
    p2["mae_transfer_drift_only"] = mean([abs(x["measured"] - x["pred_transfer"]) for x in rr if x["op"] != "BASE"])
    # gain of one repair per operator and per website x operator cell (cross-fitted rates, cell c0)
    gain = []
    for op in ["BASE"] + OPS:
        sel = [x for x in att_rows if x[1] == op]
        c0 = mean([1.0 * x[2][0]["hit"] for x in sel]); g1 = mean([1.0 * commit(x[2], 1)["hit"] for x in sel])
        gain.append({"op": op, "eps0": 1 - c0, "measured_gain_r1": g1 - c0, "predicted_gain_r1": gain1(c0, G_all), "predicted_gain_r1_const": (1 - c0) * (1 - cr["beta"]) * c1c - c0 * cr["alpha"]})
    p2["gain"] = gain
    cells = collections.defaultdict(list)
    for x in att_rows: cells[(idx[x[0]]["website"], x[1])].append(x)
    cell_rows = []
    for (w, op), sel in cells.items():
        if len(sel) < 5: continue
        f_ = collections.Counter(fold[idx[x[0]]["task_id"]] for x in sel).most_common(1)[0][0]
        g_tr = rates_gen([x for x in att_rows if fold[idx[x[0]]["task_id"]] != f_ and idx[x[0]]["website"] != w])
        c0 = mean([1.0 * x[2][0]["hit"] for x in sel]); g1 = mean([1.0 * commit(x[2], 1)["hit"] for x in sel])
        cell_rows.append({"website": w, "op": op, "n": len(sel), "eps0": 1 - c0, "measured": g1 - c0, "predicted": gain1(c0, g_tr)})
    from scipy import stats as _st
    p2["cells"] = {"n": len(cell_rows),
                   "pearson": float(_st.pearsonr([x["predicted"] for x in cell_rows], [x["measured"] for x in cell_rows]).statistic),
                   "mae": mean([abs(x["predicted"] - x["measured"]) for x in cell_rows]),
                   "n_pred_positive": sum(1 for x in cell_rows if x["predicted"] > 0),
                   "n_meas_positive": sum(1 for x in cell_rows if x["measured"] > 0),
                   "sign_agree_nonzero": mean([1.0 * ((x["predicted"] > 0) == (x["measured"] > 0)) for x in cell_rows if x["measured"] != 0]),
                   "rows": cell_rows}
    # threshold sweep: does any acceptance threshold make one repair pay (in-sample and predicted)
    sweep = []
    for t in (0.05, 0.2, 0.5, 0.8, 0.95, 0.99):
        T0 = T; T = t
        g = rates_gen(att_rows)
        def commit_t(att, r):
            for j, a_ in enumerate(att[:r]):
                if a_["p_yes"] >= t: return a_
            return att[min(r, len(att) - 1)]
        sweep.append({"t": t, "measured_P1": mean([1.0 * commit_t(x[2], 1)["hit"] for x in att_rows]), "P0": mean([1.0 * x[2][0]["hit"] for x in att_rows]),
                      "alpha0": g["alpha"][0], "beta0": g["beta"][0], "eps_star": eps_star(g)})
        T = T0
    p2["threshold_sweep"] = sweep
    # verifier discrimination at attempt 0 (AUC of p_yes)
    pos = [x[2][0]["p_yes"] for x in att_rows if x[2][0]["hit"]]; neg = [x[2][0]["p_yes"] for x in att_rows if not x[2][0]["hit"]]
    p2["verifier_auc0"] = float(_st.mannwhitneyu(pos, neg).statistic / (len(pos) * len(neg))) if pos and neg else None
    out["prop2"] = p2
    # ---- joint step correctness (limitations), cross-fitted
    by_task = collections.defaultdict(list)
    for s in sids: by_task[idx[s]["task_id"]].append(s)
    for t in by_task: by_task[t].sort(key=lambda s: idx[s]["step"])
    p3_rows = []
    for g in grounders:
        for op in ["BASE"] + OPS:
            seqs = {}
            for t, ss in by_task.items():
                v = [get(s, op, g) for s in ss]
                if any(x is None for x in v): continue
                seqs[t] = [1.0 * x["hit"] for x in v]
            if len(seqs) < 20: continue
            for k in (2, 3, 4, 5, 6):
                meas, p_ind, p_mix = [], [], []
                for f in range(5):
                    tr = [seqs[t] for t in seqs if fold[t] != f]; te = [seqs[t] for t in seqs if fold[t] == f and len(seqs[t]) >= k]
                    if not te or not tr: continue
                    p = float(np.mean([x for s_ in tr for x in s_]))
                    num = den = 0.0
                    for s_ in tr:
                        n_ = len(s_); h = sum(s_)
                        if n_ >= 2: num += h * (h - 1); den += n_ * (n_ - 1)
                    p11 = num / den if den else p * p
                    icc = min(max((p11 - p * p) / (p * (1 - p)), 0.0), 0.999) if 0 < p < 1 else 0.0
                    mix = float(np.prod([(p * (1 - icc) + i * icc) / (1 - icc + i * icc) for i in range(k)]))
                    m = [1.0 * all(s_[:k]) for s_ in te]
                    meas += m; p_ind += [p ** k] * len(m); p_mix += [mix] * len(m)
                if meas:
                    p3_rows.append({"g": g, "op": op, "k": k, "n_tasks": len(meas), "measured": mean(meas), "indep": mean(p_ind), "mixture": mean(p_mix)})
    nd = [x for x in p3_rows if 0.05 < x["indep"] ** (1.0 / x["k"]) < 0.95]
    out["prop3_nondegenerate"] = {"n_cells": len(nd), "mae_indep": mean([abs(x["measured"] - x["indep"]) for x in nd]),
                                  "mae_mixture": mean([abs(x["measured"] - x["mixture"]) for x in nd]),
                                  "frac_measured_ge_indep": mean([1.0 * (x["measured"] >= x["indep"] - 1e-9) for x in nd]),
                                  "mean_measured": mean([x["measured"] for x in nd]), "mean_indep": mean([x["indep"] for x in nd])}
    out["prop3"] = {"rows": p3_rows,
                    "mae_indep": mean([abs(x["measured"] - x["indep"]) for x in p3_rows]),
                    "mae_mixture": mean([abs(x["measured"] - x["mixture"]) for x in p3_rows]),
                    "frac_measured_ge_indep": mean([1.0 * (x["measured"] >= x["indep"] - 1e-9) for x in p3_rows]),
                    "n_cells": len(p3_rows)}
    # ---- harness health: parse failures (constrained decoding should give zero)
    pf = {}
    for g in ("llm_ax", "llm_mindact", "llm_rawdom"):
        v = [rows[k][g].get("parse_fail") for k in rows if g in rows[k]]
        v = [x for x in v if x is not None]
        pf[g] = {"n": len(v), "parse_fail_rate": mean([1.0 * x for x in v]) if v else None}
    out["parse_fail"] = pf
    # ---- W2: inside the frontier, break rate and net accuracy change (pooled over frontier instances)
    fr = {}
    for g in grounders:
        b = v_ = n_ = br = brn = 0
        for op in OPS[:-1]:
            for s_ in sids:
                if not meta[(s_, op)]["applicable"] or not meta[(s_, op)]["ax_same"]: continue
                x, y = rows.get((s_, "BASE"), {}).get(g), rows.get((s_, op), {}).get(g)
                if x is None or y is None: continue
                n_ += 1; b += x["hit"]; v_ += y["hit"]
                if x["hit"]: brn += 1; br += (not y["hit"])
        if n_: fr[g] = {"n": n_, "acc_clean": b / n_, "acc_drift": v_ / n_, "net_change": (v_ - b) / n_, "break_rate": br / brn if brn else None}
    # task-cluster bootstrap CIs for frontier break rates, and paired view differences on clean pages
    tasks_ = sorted({idx[s_]["task_id"] for s_ in sids}); rngb = random.Random(7)
    by_task = collections.defaultdict(list)
    for s_ in sids: by_task[idx[s_]["task_id"]].append(s_)
    def frontier_pairs(g):
        out_ = collections.defaultdict(list)
        for op in OPS[:-1]:
            for s_ in sids:
                if not meta[(s_, op)]["applicable"] or not meta[(s_, op)]["ax_same"]: continue
                x, y = rows.get((s_, "BASE"), {}).get(g), rows.get((s_, op), {}).get(g)
                if x is None or y is None or not x["hit"]: continue
                out_[idx[s_]["task_id"]].append(1.0 * (not y["hit"]))
        return out_
    for g in list(fr):
        fp = frontier_pairs(g)
        if fp: fr[g]["break_ci"] = boot_ci(fp, mean, rngb)
    def paired(g1, g2, op="BASE"):
        d = collections.defaultdict(list)
        for s_ in sids:
            a, b = rows.get((s_, op), {}).get(g1), rows.get((s_, op), {}).get(g2)
            if a is None or b is None: continue
            d[idx[s_]["task_id"]].append(1.0 * a["hit"] - 1.0 * b["hit"])
        est = boot_ci(d, mean, rngb)
        bs = []
        tl = list(d)
        for _ in range(2000):
            smp = [v for t in rngb.choices(tl, k=len(tl)) for v in d[t]]
            bs.append(mean(smp))
        p = 2 * min(np.mean([b <= 0 for b in bs]), np.mean([b >= 0 for b in bs]))
        return {"diff": est, "p_boot": float(min(p, 1.0))}
    out["paired_views"] = {"ax_minus_mindact": paired("llm_ax", "llm_mindact"), "ax_minus_rawdom": paired("llm_ax", "llm_rawdom"),
                           "ax_minus_mindact_all": paired("llm_ax", "llm_mindact", "ALL")}
    out["frontier_accuracy"] = fr
    out["retention_all"] = {g: (tab[g]["ALL"]["retention"][0] if "ALL" in tab[g] else None) for g in grounders}
    # gold recall of the MiniLM top-15 shortlist on clean pages, and accuracy given gold in the shortlist
    rec = {}
    for g in ("llm_ax", "llm_mindact", "llm_rawdom"):
        xs = [rows[(s_, "BASE")][g] for s_ in sids if g in rows.get((s_, "BASE"), {})]
        rec[g] = {"gold_in_cands": mean([1.0 * bool(x.get("gold_in_cands")) for x in xs]), "gold_in_top15": mean([1.0 * bool(x["gold_in_topk"]) for x in xs]),
                  "acc_given_gold_in_top15": mean([1.0 * x["hit"] for x in xs if x["gold_in_topk"]])}
    out["shortlist_recall"] = rec
    # ---- W4: oracle (perfect) verifier ceilings from the proposal chains of the AX grounder
    oc = {}
    for op in ["BASE"] + OPS:
        ch = [x[2] for x in att_rows if x[1] == op]
        if not ch: continue
        oc[op] = {"n": len(ch), "P0": mean([1.0 * c[0]["hit"] for c in ch]),
                  "oracle_r1": mean([1.0 * any(a["hit"] for a in c[:2]) for c in ch]),
                  "oracle_r3": mean([1.0 * any(a["hit"] for a in c[:4]) for c in ch]),
                  "c1_given_wrong": mean([1.0 * c[1]["hit"] for c in ch if not c[0]["hit"] and len(c) > 1]),
                  "any123_given_wrong": mean([1.0 * any(a["hit"] for a in c[1:4]) for c in ch if not c[0]["hit"]])}
    out["oracle_ceiling"] = oc
    # ---- W7: length law in absolute and relative terms
    nd3 = [x for x in p3_rows if 0.05 < x["indep"] ** (1.0 / x["k"]) < 0.95]
    out["prop3_nondegenerate"]["mean_abs_rel_error"] = mean([abs(x["measured"] - x["indep"]) / x["measured"] for x in nd3 if x["measured"] > 0])
    json.dump(out, open(os.path.join(M.R, "m2w_summary%s%s.json" % (TAG, INT)), "w"), indent=1)
    # console digest
    print("steps", out["n_steps"], "tasks", out["n_tasks"], "llm rows", n_llm)
    for op in OPS: print(op, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out["operators"][op].items() if k != "ax_preserved"}, out["operators"][op]["ax_preserved"])
    print("%-12s" % "grounder", " ".join("%-7s" % o for o in ["BASE"] + OPS))
    for g in grounders:
        print("%-12s" % g, " ".join("%-7s" % ("%.3f" % tab[g][o]["acc"][0] if o in tab[g] and tab[g][o]["acc"][0] is not None else "-") for o in ["BASE"] + OPS), "| viol", " ".join("%.2f" % tab[g][o]["violation"][0] if o in tab[g] else "-" for o in OPS))
    for g in grounders: print("P1", g, p1[g])
    print("P2 const", {k: v for k, v in p2["const_rates"].items()}, "eps*const", p2["eps_star_const"])
    print("P2 gen", p2["gen_rates"], "eps*", p2["eps_star"], "eps*clean", p2["eps_star_clean"], "AUC0", p2["verifier_auc0"])
    print("MAE const %.3f gen %.3f transfer %.3f (drift only %.3f) no-repair %.3f" % (p2["mae_const"], p2["mae_gen"], p2["mae_transfer"], p2["mae_transfer_drift_only"], p2["mae_no_repair_baseline"]))
    for x in pred_rows: print("  ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items()})
    for x in p2["gain"]: print("  gain", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items()})
    print("cells", {k: v for k, v in p2["cells"].items() if k != "rows"})
    for x in p2["threshold_sweep"]: print("  sweep", x)
    print("P3 nondeg", out["prop3_nondegenerate"])
    print("P3", {k: v for k, v in out["prop3"].items() if k != "rows"})

if __name__ == "__main__":
    main()
