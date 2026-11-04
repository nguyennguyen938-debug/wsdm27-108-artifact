"""A2: P1 analyses on saved results (T07 valid slice, T08 three equalities, T09 website clusters).

No LLM, no GPU, no network. Reads data/ and results/, writes only results/revision/.
usage (from artifact/): python code/revision_a2_run_audit.py, then python code/revision_a2_analysis.py
Outputs: a2_results.json, a2_tables.md, a2-numbers.tex, a2_inputs_sha256.json
Seeds are fixed; every bootstrap is 2000 draws of clusters (task, or website where stated).
"""
import collections, glob, gzip, hashlib, json, os, re, sys
from pathlib import Path
import numpy as np

ART = Path(__file__).resolve().parents[1]
REPO = ART.parent
HERE = ART / "results/revision"
HERE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ART / "code"))
os.environ.pop("INTENTS", None)
sys.argv = [sys.argv[0]]
import analyze_m2w as A          # reuse its loader so the saved-result reading is identical
M = A.M
B = 2000
SEED = 20261103
OPS1 = A.OPS[:-1]                # single operators (the frontier pools these), ALL is the composed one
AUDIT = HERE / "input_audit_rows.jsonl"   # written by revision_a2_run_audit.py
OUT = {"seed": SEED, "bootstrap_draws": B}
TABLES = []


def table(title, header, rows):
    TABLES.append("### %s\n\n| %s |\n|%s\n%s\n" % (title, " | ".join(header), "---|" * len(header),
                  "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in rows)))


def fmt(x, nd=1, pct=True):
    if x is None or (isinstance(x, float) and np.isnan(x)): return "n/a"
    return ("%.*f" % (nd, 100 * x if pct else x))


def ci(est, lo, hi, nd=1, pct=True):
    return "%s [%s, %s]" % (fmt(est, nd, pct), fmt(lo, nd, pct), fmt(hi, nd, pct))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- load
idx_l, rows, meta, n_llm = A.load()
idx = {r["sid"]: r for r in idx_l} if isinstance(idx_l, list) else idx_l
sids = sorted({s for s, _ in rows})
assert len(sids) == 546 and n_llm == 3339, (len(sids), n_llm)
task_of = {s: idx[s]["task_id"] for s in sids}
site_of = {s: idx[s]["website"] for s in sids}
OUT["n_steps"], OUT["n_tasks"], OUT["n_websites"] = len(sids), len(set(task_of.values())), len(set(site_of.values()))

# ---------------------------------------------------------------- slices (T07)
ax_reach = {s for s in sids if rows[(s, "BASE")]["llm_ax"]["gold_in_cands"]}
assert len(ax_reach) == 510, len(ax_reach)
audit = {r["sid"]: r for r in M.load_jsonl(str(AUDIT))} if AUDIT.exists() else None
if audit:
    assert len(audit) == 548 and set(sids) <= set(audit)   # audit also lists the 2 absent-target steps
    audit = {s: audit[s] for s in sids}
    vis = {s for s in sids if audit[s]["restored_gold_visible"]}
    both = ax_reach & vis
else:
    vis = both = None
slices = {"full": set(sids), "ax_reachable": ax_reach}
if audit:
    slices["visible"] = vis
    slices["both"] = both
OUT["slice_n"] = {k: len(v) for k, v in slices.items()}
if audit:
    OUT["slice_cross"] = {"visible_not_ax_reach": len(vis - ax_reach), "ax_reach_not_visible": len(ax_reach - vis),
                          "neither": len(set(sids) - vis - ax_reach), "both": len(both),
                          "naive_546_minus_26_minus_36": 546 - 26 - 36}
    table("Slice sizes (steps)", ["slice", "n steps"], [[k, len(v)] for k, v in slices.items()] +
          [["visible and not AX-reachable", len(vis - ax_reach)], ["AX-reachable and not visible", len(ax_reach - vis)],
           ["neither", len(set(sids) - vis - ax_reach)]])

# ---------------------------------------------------------------- cluster sums machinery
NV = 11
NAMES = ["n_clean", "hit_clean", "fr_pairs", "fr_base_hit_all", "fr_op_hit", "fr_base_hit", "fr_break", "all_n", "all_hit",
         "all_base_hit", "all_break"]


def step_vec(s, g):
    b = rows[(s, "BASE")].get(g)
    if b is None: return None
    v = np.zeros(NV)
    v[0], v[1] = 1, b["hit"]
    for op in OPS1:
        if not meta[(s, op)]["applicable"] or not meta[(s, op)]["ax_same"]: continue
        y = rows.get((s, op), {}).get(g)
        if y is None: continue
        v[2] += 1; v[3] += b["hit"]; v[4] += y["hit"]
        if b["hit"]: v[5] += 1; v[6] += (not y["hit"])
    if meta[(s, "ALL")]["applicable"]:
        y = rows.get((s, "ALL"), {}).get(g)
        if y is not None:
            v[7] += 1; v[8] += y["hit"]; v[9] += b["hit"]
            if b["hit"]: v[10] += (not y["hit"])
    return v


def metrics(t):
    """t: (..., NV) sums -> dict of arrays; nan where a denominator is zero"""
    t = np.asarray(t, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"clean": t[..., 1] / t[..., 0], "break": t[..., 6] / t[..., 5], "dacc": (t[..., 4] - t[..., 3]) / t[..., 2],
                "all_acc": t[..., 8] / t[..., 7], "all_break": t[..., 10] / t[..., 9]}


def cluster_matrix(vecs, key):
    """vecs: {sid: vector}; returns (cluster keys, matrix)"""
    acc = collections.defaultdict(lambda: 0)
    for s, v in vecs.items():
        acc[key[s]] = acc[key[s]] + v
    ks = sorted(acc)
    return ks, np.array([acc[k] for k in ks])


def boot(C, fn, seed=SEED):
    """cluster bootstrap: C (clusters x NV), fn maps summed vector(s) to array; returns [est, lo, hi, n_valid]"""
    est = float(fn(C.sum(0)))
    rng = np.random.default_rng(seed)
    draws = rng.integers(len(C), size=(B, len(C)))
    bs = np.asarray(fn(C[draws].sum(1)), dtype=float)
    bs = bs[np.isfinite(bs)]
    if not len(bs) or not np.isfinite(est): return [est if np.isfinite(est) else None, None, None, len(bs)]
    return [est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), int(len(bs))]


GROUNDERS = [("xpath", "Replay: absolute XPath"), ("idxpath", "Replay: id-anchored XPath"), ("attr", "Replay: attribute locator"),
             ("rolename", "Replay: role + name"), ("similo", "Similo (geometry-free)"), ("lex_ax", "Lexical, AX names"),
             ("emb_mindact", "MiniLM, MindAct view"), ("emb_ax", "MiniLM, AX"), ("llm_rawdom", "LLM, raw DOM"),
             ("llm_mindact", "LLM, MindAct view"), ("llm_ax", "LLM, AX")]
LLMS = ["llm_ax", "llm_mindact", "llm_rawdom"]


def slice_stats(S, key, seed):
    res = {}
    for g, _ in GROUNDERS:
        vecs = {s: step_vec(s, g) for s in S}
        vecs = {s: v for s, v in vecs.items() if v is not None}
        ks, C = cluster_matrix(vecs, key)
        tot = C.sum(0)
        r = {"counts": dict(zip(NAMES, [float(x) for x in tot])), "n_clusters": len(ks)}
        for m in ("clean", "break", "dacc", "all_acc", "all_break"):
            r[m] = boot(C, lambda t, m=m: metrics(t)[m], seed)
        res[g] = r
    return res


def diff_stats(S, key, g1, g2, seed):
    vecs = {}
    for s in S:
        a, b = rows[(s, "BASE")].get(g1), rows[(s, "BASE")].get(g2)
        if a is not None and b is not None: vecs[s] = np.array([1.0, float(a["hit"]) - float(b["hit"])])
    ks = sorted({key[s] for s in vecs})
    C = np.array([sum(vecs[s] for s in vecs if key[s] == k) for k in ks])
    fn = lambda t: np.asarray(t)[..., 1] / np.asarray(t)[..., 0]
    est = boot(C, fn, seed)
    # two-sided bootstrap p as in analyze_m2w.paired
    rng = np.random.default_rng(seed)
    draws = rng.integers(len(C), size=(B, len(C)))
    bs = fn(C[draws].sum(1))
    p = min(1.0, 2 * min(np.mean(bs <= 0), np.mean(bs >= 0)))
    return {"n": int(C[:, 0].sum()), "n_clusters": len(ks), "diff": est, "p_boot": float(p)}, ks, C


# ---------------------------------------------------------------- T07 sanity: full sample must equal the saved summary
S7 = json.loads((ART / "results/m2w_summary_q7.json").read_text())
st_full = slice_stats(slices["full"], task_of, SEED)
for g, _ in GROUNDERS:
    sg, fr = S7["grounders"][g], S7["frontier_accuracy"][g]
    assert abs(st_full[g]["clean"][0] - sg["BASE"]["acc"][0]) < 1e-9, g
    assert st_full[g]["counts"]["fr_pairs"] == fr["n"], (g, st_full[g]["counts"]["fr_pairs"], fr["n"])
    br = fr["break_rate"]
    assert (br is None and np.isnan(st_full[g]["break"][0] or np.nan)) or abs(st_full[g]["break"][0] - br) < 1e-9, g
    assert abs(st_full[g]["dacc"][0] - fr["net_change"]) < 1e-9, g
    assert abs(st_full[g]["all_acc"][0] - sg["ALL"]["acc"][0]) < 1e-9, g
    assert abs(st_full[g]["all_break"][0] - sg["ALL"]["break_rate"][0]) < 1e-9, g
OUT["full_sample_matches_saved_summary"] = True
print("full-sample point estimates match results/m2w_summary_q7.json for all 11 grounders")

STATS = {"full": st_full}
for name in ("ax_reachable", "visible", "both"):
    if name in slices:
        STATS[name] = slice_stats(slices[name], task_of, SEED)
OUT["t07"] = {k: {g: {m: v for m, v in r.items()} for g, r in d.items()} for k, d in STATS.items()}

DIFFS = {}
for name, S in slices.items():
    DIFFS[name] = {}
    for g2, label in (("llm_mindact", "ax_minus_mindact"), ("llm_rawdom", "ax_minus_rawdom")):
        d, _, _ = diff_stats(S, task_of, "llm_ax", g2, SEED)
        DIFFS[name][label] = d
OUT["t07_diffs_task_cluster"] = DIFFS
assert abs(DIFFS["full"]["ax_minus_mindact"]["diff"][0] - S7["paired_views"]["ax_minus_mindact"]["diff"][0]) < 1e-9

# frontier composition by operator inside each slice
comp = {}
for name, S in slices.items():
    c = collections.Counter()
    for s in S:
        for op in OPS1:
            if meta[(s, op)]["applicable"] and meta[(s, op)]["ax_same"]: c[op] += 1
    comp[name] = dict(c, total=sum(c.values()))
OUT["t07_frontier_by_op"] = comp
table("T07 frontier pairs by operator in each slice (pairs = step x single operator, applicable and AX-preserved)",
      ["slice", "steps"] + OPS1 + ["total"], [[k, len(slices[k])] + [comp[k].get(o, 0) for o in OPS1] + [comp[k]["total"]] for k in slices])

for name in STATS:
    rws = []
    for g, label in GROUNDERS:
        r = STATS[name][g]; c = r["counts"]
        rws.append([label, int(c["n_clean"]), ci(*r["clean"][:3]), "%d/%d" % (c["fr_break"], c["fr_base_hit"]),
                    ci(*r["break"][:3]), int(c["fr_pairs"]), "%+.1f" % (100 * r["dacc"][0]), int(c["all_n"]),
                    ci(*r["all_acc"][:3]), ci(*r["all_break"][:3])])
    table("T07 slice '%s': clean acc, frontier break, composed (task-cluster bootstrap, %d draws, seed %d)" % (name, B, SEED),
          ["grounder", "n steps", "clean acc %", "break k/n", "break % (frontier)", "frontier pairs", "dAcc pp", "composed n", "composed acc %", "composed break %"], rws)
rws = []
for name in DIFFS:
    for lab in ("ax_minus_mindact", "ax_minus_rawdom"):
        d = DIFFS[name][lab]
        rws.append([name, lab, d["n"], d["n_clusters"], ci(*d["diff"][:3]), "%.3f" % d["p_boot"]])
table("T07 clean-page accuracy difference (percentage points, paired by step, task-cluster bootstrap)", ["slice", "contrast", "n steps", "tasks", "diff pp [95% CI]", "p_boot"], rws)

# ---------------------------------------------------------------- T09 website dependence
SITE = {}
for name in slices:
    SITE[name] = {"break": {}, "diff": {}, "loso": {}}
    S = slices[name]
    for g in LLMS + ["emb_mindact", "emb_rawdom", "similo"]:
        vecs = {s: step_vec(s, g) for s in S if step_vec(s, g) is not None}
        for keyname, key in (("task", task_of), ("site", site_of)):
            ks, C = cluster_matrix(vecs, key)
            SITE[name]["break"].setdefault(g, {})[keyname] = dict(zip(["est", "lo", "hi", "n_valid"], boot(C, lambda t: metrics(t)["break"], SEED)), n_clusters=len(ks))
            if keyname == "site":
                tot = C.sum(0); loo = [(ks[i], float(metrics(tot - C[i])["break"])) for i in range(len(ks))]
                lo_ = min(loo, key=lambda x: x[1]); hi_ = max(loo, key=lambda x: x[1])
                SITE[name]["loso"].setdefault("break_" + g, {"min": lo_[1], "min_dropped": lo_[0], "max": hi_[1], "max_dropped": hi_[0], "n_sites": len(ks)})
    for g2, lab in (("llm_mindact", "ax_minus_mindact"), ("llm_rawdom", "ax_minus_rawdom")):
        SITE[name]["diff"][lab] = {}
        for keyname, key in (("task", task_of), ("site", site_of)):
            d, ks, C = diff_stats(S, key, "llm_ax", g2, SEED)
            SITE[name]["diff"][lab][keyname] = d
            if keyname == "site":
                tot = C.sum(0); loo = [(ks[i], float((tot - C[i])[1] / (tot - C[i])[0])) for i in range(len(ks))]
                lo_ = min(loo, key=lambda x: x[1]); hi_ = max(loo, key=lambda x: x[1])
                SITE[name]["loso"][lab] = {"min": lo_[1], "min_dropped": lo_[0], "max": hi_[1], "max_dropped": hi_[0], "n_sites": len(ks),
                                           "all_positive": all(x[1] > 0 for x in loo)}
OUT["t09"] = SITE
for name in slices:
    rws = []
    for g in LLMS + ["emb_mindact", "emb_rawdom", "similo"]:
        b = SITE[name]["break"][g]; l = SITE[name]["loso"]["break_" + g]
        rws.append([g, ci(b["task"]["est"], b["task"]["lo"], b["task"]["hi"]), b["task"]["n_clusters"],
                    ci(b["site"]["est"], b["site"]["lo"], b["site"]["hi"]), b["site"]["n_clusters"],
                    "%s (drop %s) to %s (drop %s)" % (fmt(l["min"]), l["min_dropped"], fmt(l["max"]), l["max_dropped"])])
    table("T09 slice '%s': break rate inside frontier, task vs website cluster bootstrap, leave-one-site-out range" % name,
          ["grounder", "break % [task CI]", "tasks", "break % [website CI]", "websites", "LOSO min to max %"], rws)
    rws = []
    for lab in ("ax_minus_mindact", "ax_minus_rawdom"):
        dt, ds, l = SITE[name]["diff"][lab]["task"], SITE[name]["diff"][lab]["site"], SITE[name]["loso"][lab]
        rws.append([lab, ci(*dt["diff"][:3]), dt["n_clusters"], ci(*ds["diff"][:3]), ds["n_clusters"], "%.3f" % ds["p_boot"],
                    "%s (drop %s) to %s (drop %s)" % (fmt(l["min"]), l["min_dropped"], fmt(l["max"]), l["max_dropped"]), l["all_positive"]])
    table("T09 slice '%s': clean-page accuracy difference pp, task vs website cluster bootstrap, leave-one-site-out" % name,
          ["contrast", "diff [task CI]", "tasks", "diff [website CI]", "websites", "p_boot (website)", "LOSO min to max pp", "every LOSO diff > 0"], rws)

# ---------------------------------------------------------------- T09 retention difference (label-free minus quoted), paired
A.INT = "_lf2"
_, rows_f, meta_f, _ = A.load()
A.INT = ""


def ret_pairs(rw, mt, op):
    d = collections.defaultdict(lambda: np.zeros(3))
    for (s, o), g in rw.items():
        if o != op or "llm_ax" not in g or not mt[(s, op)]["applicable"]: continue
        b = rw.get((s, "BASE"), {}).get("llm_ax")
        if b is not None: d[s] += [1, b["hit"], g["llm_ax"]["hit"]]
    return d


def ret_boot(C, seed):
    """C columns: nq, bq, cq, nf, bf, cf ; retention = c/b ; diff = ret_f - ret_q"""
    def fn(t):
        t = np.asarray(t, dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            return t[..., 5] / t[..., 4] - t[..., 2] / t[..., 1]
    return boot(C, fn, seed), fn


RET = {}
saved_ret = json.loads((ART / "results/sentence_retention.json").read_text())
for op in ("RELABEL", "REORDER", "NAVMOVE", "ALL"):
    dq, df = ret_pairs(rows, meta, op), ret_pairs(rows_f, meta_f, op)
    RET[op] = {}
    for keyname, key in (("task", task_of), ("site", site_of)):
        kq = collections.defaultdict(lambda: np.zeros(6))
        for s, v in dq.items(): kq[key[s]][:3] += v
        for s, v in df.items(): kq[key[s]][3:] += v
        ks = sorted(k for k, v in kq.items() if v[0] > 0 and v[3] > 0)
        C = np.array([kq[k] for k in ks])
        est, fn = ret_boot(C, SEED)
        RET[op][keyname] = dict(zip(["est", "lo", "hi", "n_valid"], est), n_clusters=len(ks), n_quoted=int(C[:, 0].sum()), n_lf=int(C[:, 3].sum()))
        if keyname == "site":
            tot = C.sum(0); loo = [(ks[i], float(fn(tot - C[i]))) for i in range(len(ks))]
            lo_ = min(loo, key=lambda x: x[1]); hi_ = max(loo, key=lambda x: x[1])
            RET[op]["loso"] = {"min": lo_[1], "min_dropped": lo_[0], "max": hi_[1], "max_dropped": hi_[0]}
    assert abs(RET[op]["task"]["est"] - saved_ret[op]["diff"][0]) < 1e-9, (op, RET[op]["task"]["est"], saved_ret[op]["diff"][0])
OUT["t09_retention_label_free_minus_quoted"] = RET
table("T09 retention difference, label-free minus label-quoting, LLM AX reader (paired, all steps; point estimates equal results/sentence_retention.json)",
      ["operator", "n quoted/lf pairs", "diff [task CI]", "tasks", "saved task CI (analyze_sentences.py, seed 0)", "diff [website CI]", "websites", "LOSO min to max"],
      [[op, "%d/%d" % (RET[op]["task"]["n_quoted"], RET[op]["task"]["n_lf"]), ci(RET[op]["task"]["est"], RET[op]["task"]["lo"], RET[op]["task"]["hi"], 2, False),
        RET[op]["task"]["n_clusters"], "[%.2f, %.2f]" % tuple(saved_ret[op]["diff"][1:]),
        ci(RET[op]["site"]["est"], RET[op]["site"]["lo"], RET[op]["site"]["hi"], 2, False), RET[op]["site"]["n_clusters"],
        "%.2f (drop %s) to %.2f (drop %s)" % (RET[op]["loso"]["min"], RET[op]["loso"]["min_dropped"], RET[op]["loso"]["max"], RET[op]["loso"]["max_dropped"])]
       for op in RET])

# task-channel stratum 'neither channel overlaps' (needs the regenerated audit rows)
TCH = None
if audit:
    quoted = {(r["sid"], r["op"]): r for r in M.load_jsonl(str(ART / "results/m2w_llm_ground_q7.jsonl"))}
    lf = {(r["sid"], r["op"]): r for r in M.load_jsonl(str(ART / "results/m2w_llm_ground_q7_lf2.jsonl"))}
    saved_tc = json.loads((ART / "results/task_channel_strata.json").read_text())
    TCH = {}
    for op in ("RELABEL", "ALL"):
        TCH[op] = {}
        recs = {}
        for s, a in audit.items():
            if not a["lf2_available"] or not meta[(s, op)]["applicable"]: continue
            if any((s, o) not in d for d in (quoted, lf) for o in ("BASE", op)): continue
            if a["task_any_label_overlap"]: continue
            assert not a["lf2_any_label_overlap"]
            recs[s] = np.array([1] + [int(d[(s, o)]["g"]["ax"]["hit"]) for d in (quoted, lf) for o in ("BASE", op)], dtype=float)
        for keyname, key in (("task", task_of), ("site", site_of)):
            kk = collections.defaultdict(lambda: np.zeros(5))
            for s, v in recs.items(): kk[key[s]] += v
            ks = sorted(kk); C = np.array([kk[k] for k in ks])

            def fn(t):
                t = np.asarray(t, dtype=float)
                with np.errstate(divide="ignore", invalid="ignore"):
                    return t[..., 4] / t[..., 3] - t[..., 2] / t[..., 1]
            r = dict(zip(["est", "lo", "hi", "n_valid"], boot(C, fn, SEED)), n_clusters=len(ks), n=int(C[:, 0].sum()))
            TCH[op][keyname] = r
            if keyname == "site":
                tot = C.sum(0); loo = [(ks[i], float(fn(tot - C[i]))) for i in range(len(ks))]
                lo_ = min(loo, key=lambda x: x[1]); hi_ = max(loo, key=lambda x: x[1])
                TCH[op]["loso"] = {"min": lo_[1], "min_dropped": lo_[0], "max": hi_[1], "max_dropped": hi_[0]}
        sv = saved_tc["results"]["ax"][op]["neither_channel_overlap"]
        assert TCH[op]["task"]["n"] == sv["n"], (op, TCH[op]["task"]["n"], sv["n"])
        assert abs(TCH[op]["task"]["est"] - sv["metrics"]["retention_difference"][0]) < 1e-9
        TCH[op]["saved_task_ci"] = sv["metrics"]["retention_difference"][1:]
    OUT["t09_task_channel_neither_overlap"] = TCH
    table("T09 retention difference in the 'neither channel overlaps' stratum, LLM AX (regenerated audit rows; point estimates and n equal results/task_channel_strata.json)",
          ["operator", "n steps", "diff [task CI, this run]", "saved task CI", "diff [website CI]", "websites", "LOSO min to max"],
          [[op, TCH[op]["task"]["n"], ci(TCH[op]["task"]["est"], TCH[op]["task"]["lo"], TCH[op]["task"]["hi"], 2, False),
            "[%.2f, %.2f]" % tuple(TCH[op]["saved_task_ci"]), ci(TCH[op]["site"]["est"], TCH[op]["site"]["lo"], TCH[op]["site"]["hi"], 2, False),
            TCH[op]["site"]["n_clusters"], "%.2f (drop %s) to %.2f (drop %s)" % (TCH[op]["loso"]["min"], TCH[op]["loso"]["min_dropped"], TCH[op]["loso"]["max"], TCH[op]["loso"]["max_dropped"])]
           for op in TCH])

# ---------------------------------------------------------------- T08 three equalities for the AX reader
q7 = M.load_jsonl(str(ART / "results/m2w_llm_ground_q7.jsonl"))
ax_rows = {(r["sid"], r["op"]): r["g"]["ax"] for r in q7}
OUT["t08_shortlist_present_in_all_ax_rows"] = {"rows": len(q7), "with_shortlist": sum("shortlist" in v for v in ax_rows.values()),
                                               "with_empty_shortlist": sum(1 for v in ax_rows.values() if not v.get("shortlist"))}
assert OUT["t08_shortlist_present_in_all_ax_rows"]["rows"] == OUT["t08_shortlist_present_in_all_ax_rows"]["with_shortlist"]
applicable_pairs = {(s, op) for s in sids for op in A.OPS if meta[(s, op)]["applicable"]}
OUT["t08_applicable_pairs_without_llm_row"] = len(applicable_pairs - set(ax_rows))


def chosen_pos(row):
    if row["mark"] is None: return None
    marks = [x["mark"] for x in row["shortlist"]]
    return marks.index(row["mark"]) if row["mark"] in marks else None


pairs = []
for (s, op) in sorted(applicable_pairs):
    if op == "BASE" or (s, op) not in ax_rows or (s, "BASE") not in ax_rows: continue
    b, v = ax_rows[(s, "BASE")], ax_rows[(s, op)]
    bm, vm = [x["mark"] for x in b["shortlist"]], [x["mark"] for x in v["shortlist"]]
    bp, vp = [x["rep"][:300] for x in b["shortlist"]], [x["rep"][:300] for x in v["shortlist"]]
    pairs.append({"sid": s, "op": op, "inside": bool(meta[(s, op)]["ax_same"]), "marks_same": bm == vm, "prompt_same": bp == vp,
                  "pos_same": chosen_pos(b) == chosen_pos(v), "mark_same": b["mark"] == v["mark"], "hit_same": b["hit"] == v["hit"],
                  "base_hit": bool(b["hit"]), "op_hit": bool(v["hit"]), "ans_both_valid": b["mark"] is not None and v["mark"] is not None})
OUT["t08_n_pairs"] = len(pairs)


def t08_counts(ps):
    ins = [p for p in ps if p["inside"]]; out = [p for p in ps if not p["inside"]]
    c = {"pairs": len(ps), "inside": len(ins), "outside": len(out)}
    for nm, grp in (("inside", ins), ("outside", out)):
        c[nm + "_marks_same"] = sum(p["marks_same"] for p in grp)
        c[nm + "_prompt_same"] = sum(p["prompt_same"] for p in grp)
        c[nm + "_both_same"] = sum(p["marks_same"] and p["prompt_same"] for p in grp)
        c[nm + "_prompt_same_marks_diff"] = sum(p["prompt_same"] and not p["marks_same"] for p in grp)
        c[nm + "_marks_same_prompt_diff"] = sum(p["marks_same"] and not p["prompt_same"] for p in grp)
        c[nm + "_neither"] = sum(not p["marks_same"] and not p["prompt_same"] for p in grp)
        bs = [p for p in grp if p["marks_same"] and p["prompt_same"]]
        c[nm + "_both_same_pos_changed"] = sum(not p["pos_same"] for p in bs)
        c[nm + "_both_same_mark_changed"] = sum(not p["mark_same"] for p in bs)
        c[nm + "_both_same_hit_changed"] = sum(not p["hit_same"] for p in bs)
        c[nm + "_both_same_base_hit_lost"] = sum(p["base_hit"] and not p["op_hit"] for p in bs)
        dd = [p for p in grp if not (p["marks_same"] and p["prompt_same"])]
        c[nm + "_notboth_hit_changed"] = sum(not p["hit_same"] for p in dd)
        c[nm + "_notboth_base_hit_lost"] = sum(p["base_hit"] and not p["op_hit"] for p in dd)
        c[nm + "_notboth_n"] = len(dd)
        md = [p for p in grp if p["marks_same"] and not p["prompt_same"]]
        c[nm + "_marks_same_prompt_diff_hit_changed"] = sum(not p["hit_same"] for p in md)
        c[nm + "_marks_same_prompt_diff_base_hit_lost"] = sum(p["base_hit"] and not p["op_hit"] for p in md)
        c[nm + "_all_base_hit_lost"] = sum(p["base_hit"] and not p["op_hit"] for p in grp)
        c[nm + "_all_hit_changed"] = sum(not p["hit_same"] for p in grp)
    return c


T08 = {"single_pooled": t08_counts([p for p in pairs if p["op"] != "ALL"]), "ALL": t08_counts([p for p in pairs if p["op"] == "ALL"]),
       "per_op": {op: t08_counts([p for p in pairs if p["op"] == op]) for op in A.OPS}}
# task-cluster bootstrap of the share of outside pairs that are false-outside (same marks and same prompt)
bt = collections.defaultdict(lambda: np.zeros(4))
for p in pairs:
    if p["op"] == "ALL": continue
    k = task_of[p["sid"]]
    bt[k][0] += not p["inside"]
    bt[k][1] += (not p["inside"]) and p["marks_same"] and p["prompt_same"]
    bt[k][2] += p["inside"]
    bt[k][3] += p["inside"] and not (p["marks_same"] and p["prompt_same"])
kt = sorted(bt)
Ct = np.array([bt[k] for k in kt])
T08["share_false_outside_of_outside_single"] = boot(Ct, lambda t: np.asarray(t)[..., 1] / np.asarray(t)[..., 0], SEED)
T08["share_inside_not_equal_prompt_single"] = boot(Ct, lambda t: np.asarray(t)[..., 3] / np.asarray(t)[..., 2], SEED)
OUT["t08"] = T08
sp = T08["single_pooled"]
rows8 = []
for nm, c in [("single operators pooled", sp), ("ALL (composed)", T08["ALL"])] + [(op, T08["per_op"][op]) for op in A.OPS[:-1]]:
    rows8.append([nm, c["pairs"], c["inside"], c["outside"], c["outside_marks_same"], c["outside_prompt_same"], c["outside_both_same"],
                  c["outside_prompt_same_marks_diff"], c["outside_marks_same_prompt_diff"], c["outside_neither"]])
table("T08 pairs by operator: pointed AX equality (inside = frontier) vs shortlist equality (marks) vs final-prompt equality (rep[:300] in order). Reader: LLM AX. Pairs = applicable (step, operator) with a BASE row",
      ["operator", "pairs", "inside frontier", "outside", "outside: marks same", "outside: prompt same", "outside: both same", "outside: prompt same, marks differ", "outside: marks same, prompt differs", "outside: neither same"], rows8)
rows8 = []
for nm, c in [("single operators pooled", sp), ("ALL (composed)", T08["ALL"])] + [(op, T08["per_op"][op]) for op in A.OPS[:-1]]:
    rows8.append([nm, c["inside_both_same"], c["inside_notboth_n"], c["inside_notboth_hit_changed"], c["inside_notboth_base_hit_lost"],
                  c["outside_both_same"], c["outside_both_same_pos_changed"], c["outside_both_same_mark_changed"], c["outside_both_same_hit_changed"],
                  c["outside_both_same_base_hit_lost"], c["outside_notboth_n"], c["outside_notboth_hit_changed"], c["outside_notboth_base_hit_lost"],
                  c["outside_marks_same_prompt_diff_hit_changed"], c["outside_marks_same_prompt_diff_base_hit_lost"]])
table("T08 answers: when marks and prompt are both identical the (deterministic, temperature 0) reader should answer the same",
      ["operator", "inside: both same", "inside: NOT both same", "of which hit changed", "of which base-hit lost", "outside: both same", "...chosen position changed", "...chosen mark changed", "...hit changed", "...base-hit lost", "outside: NOT both same", "of which hit changed", "of which base-hit lost", "outside: marks same, prompt differs: hit changed", "...base-hit lost"], rows8)
TABLES.append("Share of outside pairs (single operators) with identical marks and prompt (false-outside), task-cluster bootstrap: %s. Share of inside pairs whose marks or prompt differ: %s.\n" % (
    ci(*T08["share_false_outside_of_outside_single"][:3]), ci(*T08["share_inside_not_equal_prompt_single"][:3])))

# ---------------------------------------------------------------- numbers: LaTeX macros (names are letters only)
existing = set()
for f in glob.glob(str(REPO / "manuscript/*.tex")) + glob.glob(str(REPO / "manuscript/*/*.tex")):
    if f.endswith("revision-numbers.tex"): continue
    existing |= set(re.findall(r"\\(?:newcommand|renewcommand|providecommand)\*?\s*\{?\\([A-Za-z]+)", Path(f).read_text(encoding="utf-8", errors="ignore")))
MAC = []


def mac(name, val):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    assert name not in existing, "macro name already used: " + name
    MAC.append((name, val))


def pm1(x): return fmt(x, 1)
def ci1(e, lo, hi): return "%s [%s, %s]" % (fmt(e, 1), fmt(lo, 1), fmt(hi, 1))


for nm, k in (("Full", "full"), ("AxReach", "ax_reachable"), ("Visible", "visible"), ("Both", "both")):
    if k in slices: mac("slice" + nm + "N", str(len(slices[k])))
if audit:
    mac("sliceBothFrontierPairs", str(comp["both"]["total"]))
    mac("sliceFullFrontierPairs", str(comp["full"]["total"]))
for k, nm in (("both", "Both"), ("ax_reachable", "AxReach")):
    if k not in STATS: continue
    for g, gn in (("llm_ax", "Ax"), ("llm_mindact", "Mind"), ("llm_rawdom", "Raw")):
        r = STATS[k][g]
        mac("slice%sClean%s" % (nm, gn), ci1(*r["clean"][:3]))
        mac("slice%sBreak%s" % (nm, gn), ci1(*r["break"][:3]) if r["break"][0] else "0")
        mac("slice%sAll%s" % (nm, gn), ci1(*r["all_acc"][:3]))
    for lab, ln in (("ax_minus_mindact", "AxMind"), ("ax_minus_rawdom", "AxRaw")):
        d = DIFFS[k][lab]
        mac("slice%sDiff%s" % (nm, ln), ci1(*d["diff"][:3]))
for g, gn in (("llm_mindact", "Mind"), ("llm_rawdom", "Raw")):
    b = SITE["full"]["break"][g]["site"]
    mac("siteBreak%s" % gn, ci1(b["est"], b["lo"], b["hi"]))
mac("siteDiffAxMind", ci1(*SITE["full"]["diff"]["ax_minus_mindact"]["site"]["diff"][:3]))
mac("siteDiffAxRaw", ci1(*SITE["full"]["diff"]["ax_minus_rawdom"]["site"]["diff"][:3]))
mac("siteLosoAxMindMin", pm1(SITE["full"]["loso"]["ax_minus_mindact"]["min"]))
mac("siteLosoAxMindMax", pm1(SITE["full"]["loso"]["ax_minus_mindact"]["max"]))
mac("siteLosoAxRawMin", pm1(SITE["full"]["loso"]["ax_minus_raw" + "dom"]["min"]))
mac("siteLosoAxRawMax", pm1(SITE["full"]["loso"]["ax_minus_raw" + "dom"]["max"]))
if audit:
    mac("siteBothDiffAxMind", ci1(*SITE["both"]["diff"]["ax_minus_mindact"]["site"]["diff"][:3]))
for op, on in (("RELABEL", "Relabel"), ("REORDER", "Reorder"), ("NAVMOVE", "Navmove"), ("ALL", "All")):
    r = RET[op]["site"]
    mac("siteRetDiff" + on, "%.2f [%.2f, %.2f]" % (r["est"], r["lo"], r["hi"]))
for key, nm in (("pairs", "Pairs"), ("inside", "Inside"), ("outside", "Outside"), ("outside_both_same", "OutsideBothSame"),
                ("outside_prompt_same", "OutsidePromptSame"), ("outside_marks_same", "OutsideMarksSame"),
                ("inside_notboth_n", "InsideNotEqual"), ("outside_both_same_hit_changed", "OutsideBothSameHitChanged"),
                ("outside_both_same_mark_changed", "OutsideBothSameMarkChanged"), ("outside_both_same_base_hit_lost", "OutsideBothSameLost")):
    mac("eqCheck" + nm, str(sp[key]))
mac("eqCheckFalseOutsideShare", ci1(*T08["share_false_outside_of_outside_single"][:3]))
mac("eqCheckComposedPairs", str(T08["ALL"]["pairs"]))
mac("eqCheckComposedOutsideBothSame", str(T08["ALL"]["outside_both_same"]))
(HERE / "a2-numbers.tex").write_text("%% Generated by artifact/code/revision_a2_analysis.py (seed %d, %d draws). Sample numbers: 546 surveyed steps, not the domain.\n" % (SEED, B) +
                                    "".join("\\newcommand{\\%s}{%s}\n" % m for m in MAC), encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- inputs hashes and output
ins = [ART / "results/m2w_llm_ground_q7.jsonl", ART / "results/m2w_llm_ground_q7_lf2.jsonl", ART / "data/m2w_index.jsonl",
       ART / "results/m2w_summary_q7.json", ART / "results/sentence_retention.json", ART / "results/task_channel_strata.json",
       ART / "results/m2w_compiled_lf2.jsonl", ART / "results/m2w_compiled.jsonl"]
ins += sorted(Path(p) for p in glob.glob(str(ART / "results/server_m2w_embpick*.jsonl")))
if audit: ins.append(AUDIT)
H = {p.relative_to(REPO).as_posix(): sha(p) for p in ins}
vd = sorted(Path(M.VDIR).glob("*.json.gz"))
H["artifact/data/m2w_views/*.json.gz (%d files; sha256 of the sorted 'name sha256' lines)" % len(vd)] = hashlib.sha256(
    "\n".join("%s %s" % (p.name, sha(p)) for p in vd).encode()).hexdigest()
(HERE / "a2_inputs_sha256.json").write_text(json.dumps(H, indent=1) + "\n", encoding="utf-8", newline="\n")
(HERE / "a2_results.json").write_text(json.dumps(OUT, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
(HERE / "a2_tables.md").write_text("\n".join(TABLES) + "\n", encoding="utf-8", newline="\n")
print("done; macros:", len(MAC))
