"""A5: break, fix and net counts per grounder (R3 item 3), and release locator hits on the 43 initial targets (R3 item 5).
No LLM, no GPU, no network. Writes results/revision/: a5-numbers.tex, a5_flips.json, a5_tables.md.
Run (from artifact/):  python code/revision_a5_flips.py
Inputs: the saved LLM and MiniLM rows (through analyze_m2w.load, same frontier join as analyze_m2w.py and
revision_a2_analysis.py), data/m2w_views (restricted, read locally; only counts leave this script),
results/{m2w_summary_q7,reprobreak_initial_baselines}.json.
Definitions, per grounder and per (step, operator) pair, BASE = clean page:
  break = correct on BASE and wrong on the drifted page (denominator: pairs correct before),
  fix   = wrong on BASE and correct on the drifted page (denominator: pairs wrong before),
  net   = fix - break (denominator: all pairs), and net / pairs equals the Delta-acc of Table 1.
Frontier = single-operator pairs (ATTR, WRAP, RELABEL, REORDER, NAVMOVE) that apply and keep the AX signature (1100 pairs);
composed = the ALL operator on the 546 steps (outside the 1100). Task-cluster bootstrap, 2000 draws, seed SEED.
All numbers are of the 546 sampled Mind2Web steps and the 43 released ReproBreak targets, not of the field."""
import collections, hashlib, json, re
from pathlib import Path
import numpy as np
import revision_a1_data_counts as D

ART = D.ART
RES = ART / "results"
HERE = RES / "revision"
HERE.mkdir(parents=True, exist_ok=True)
B, SEED = 2000, 20261104
J = lambda n: json.loads((RES / n).read_text(encoding="utf-8"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
S7, BASE = J("m2w_summary_q7.json"), J("reprobreak_initial_baselines.json")
M, MD, R = {}, [], {}


def macro(name, val):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    assert name not in M, name
    M[name] = val


idx, rows, meta, _ = D.load_m2w()
sids = sorted({s for s, _ in rows})
assert len(sids) == 546
task_of = {s: idx[s]["task_id"] for s in sids}
NAMES = ["fr_n", "fr_cb", "fr_brk", "fr_fix", "co_n", "co_cb", "co_brk", "co_fix"]   # frontier then composed sums


def step_vec(s, g):
    b = rows[(s, "BASE")].get(g)
    v = np.zeros(8)
    if b is None:
        return v
    for op in D.FRONTIER_OPS:
        if not meta[(s, op)]["applicable"] or not meta[(s, op)]["ax_same"]:
            continue
        y = rows.get((s, op), {}).get(g)
        if y is None:
            continue
        v[0] += 1; v[1] += b["hit"]; v[2] += b["hit"] and not y["hit"]; v[3] += (not b["hit"]) and y["hit"]
    if meta[(s, "ALL")]["applicable"]:
        y = rows.get((s, "ALL"), {}).get(g)
        if y is not None:
            v[4] += 1; v[5] += b["hit"]; v[6] += b["hit"] and not y["hit"]; v[7] += (not b["hit"]) and y["hit"]
    return v


def rates(t, o):
    """t: (..., 8) sums; o = 0 frontier, 4 composed. break, fix rate (percent), net as percentage points of all pairs"""
    t = np.asarray(t, float)
    n, cb, br, fx = (t[..., o + i] for i in range(4))
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"break": 100 * br / cb, "fix": 100 * fx / (n - cb), "net": 100 * (fx - br) / n}


def ci(C, o, key):
    est = float(rates(C.sum(0), o)[key])
    draws = np.random.default_rng(SEED).integers(len(C), size=(B, len(C)))
    bs = rates(C[draws].sum(1), o)[key]
    bs = bs[np.isfinite(bs)]
    if not np.isfinite(est) or not len(bs):
        return [None, None, None]
    return [est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


NAME = {"xpath": "Replay: absolute XPath", "idxpath": "Replay: id-anchored XPath", "attr": "Replay: attribute locator",
        "rolename": "Replay: role + name", "similo": "Similo (geometry-free)", "lex_ax": "Lexical, AX names",
        "emb_mindact": "MiniLM, MindAct view", "emb_ax": "MiniLM, AX", "llm_rawdom": "LLM, raw DOM",
        "llm_mindact": "LLM, MindAct view", "llm_ax": "LLM, AX"}
MACRO_ROWS = {"llm_mindact": "Mind", "llm_rawdom": "Raw", "emb_mindact": "Mini"}   # rows that get macros
ms_num = D.REPO / "manuscript/numbers.tex"
NUMTEX = ms_num.read_text(encoding="utf-8") if ms_num.exists() else ""
NETMACRO = {"attr": "netattr", "similo": "netsimilo", "emb_mindact": "netembmindact", "llm_mindact": "netllmmindact",
            "llm_rawdom": "netllmrawdom"}
fmt = lambda e: "n/a" if e[0] is None else "%.1f [%.1f, %.1f]" % tuple(e)
T = {"fr": [], "co": []}
for g in D.ROWS:
    C = np.array([sum(step_vec(s, g) for s in sids if task_of[s] == t) for t in sorted(set(task_of.values()))])
    tot = C.sum(0)
    c = dict(zip(NAMES, (int(x) for x in tot)))
    # checks against the saved summary (the point estimates behind Table 1)
    F, G = S7["frontier_accuracy"][g], S7["grounders"][g]["ALL"]
    assert c["fr_n"] == F["n"] == 1100 and c["co_n"] == G["n"] == 546, (g, c)
    assert abs(c["fr_cb"] / c["fr_n"] - F["acc_clean"]) < 1e-12 and abs((c["fr_cb"] - c["fr_brk"] + c["fr_fix"]) / c["fr_n"] - F["acc_drift"]) < 1e-12, g
    assert abs((c["fr_fix"] - c["fr_brk"]) / c["fr_n"] - F["net_change"]) < 1e-12, g                  # net = Delta-acc of Table 1
    assert (F["break_rate"] is None and c["fr_cb"] == 0) or abs(c["fr_brk"] / c["fr_cb"] - F["break_rate"]) < 1e-12, g
    assert abs(c["co_cb"] / c["co_n"] - S7["grounders"][g]["BASE"]["acc"][0]) < 1e-12, g
    assert abs((c["co_cb"] - c["co_brk"] + c["co_fix"]) / c["co_n"] - G["acc"][0]) < 1e-12, g
    assert c["co_cb"] == 0 or abs(c["co_brk"] / c["co_cb"] - G["break_rate"][0]) < 1e-12, g
    if g in NETMACRO and NUMTEX:                                                                        # macro \net* of numbers.tex
        m = re.search(r"\\newcommand\{\\%s\}\{([^}]*)\}" % NETMACRO[g], NUMTEX)
        assert m is None or m.group(1) == "%.1f" % (100 * (c["fr_fix"] - c["fr_brk"]) / c["fr_n"]), (g, m.group(1))
    res = {"counts": c}
    for key, o in (("fr", 0), ("co", 4)):
        res[key] = {k: ci(C, o, k) for k in ("break", "fix", "net")}
        n, cb, br, fx = (c[key + "_" + x] for x in ("n", "cb", "brk", "fix"))
        T[key].append([NAME[g], n, "%d/%d" % (br, cb), "%d/%d" % (fx, n - cb), "%+d" % (fx - br), "%+.1f" % (100 * (fx - br) / n),
                       fmt(res[key]["break"]), fmt(res[key]["fix"]), fmt(res[key]["net"])])
        if g in MACRO_ROWS:
            P, s = ("Fr" if key == "fr" else "Co"), MACRO_ROWS[g]
            macro("flip%sBreak%s" % (P, s), br); macro("flip%sCorrect%s" % (P, s), cb)
            macro("flip%sFix%s" % (P, s), fx); macro("flip%sWrong%s" % (P, s), n - cb)
            macro("flip%sNet%s" % (P, s), fx - br)                                  # count, plain like \net* (minus sign, no plus)
            macro("flip%sFixRate%s" % (P, s), fmt(res[key]["fix"]))                 # percent of pairs wrong before [95% CI]
            macro("flip%sNetPp%s" % (P, s), fmt(res[key]["net"]))                   # percentage points of all pairs [95% CI]
    R[g] = res
macro("flipFrPairs", 1100); macro("flipCoPairs", 546)

# ---- R3 item 5: locators on the 43 initial release targets (before the frontier filter), saved by evaluate_reprobreak.py
bf, rr = BASE["before_frontier_filter"], BASE["rows"]
assert len(rr) == BASE["n_unique_targets"] == 43
for k, v in bf.items():                                          # the aggregate must equal the per-target rows
    assert v["n"] == len(rr), k
    assert v["exact_hits"] == sum(r["models"][k]["exact_hit"] for r in rr), k
    assert v["action_hits"] == sum(r["models"][k]["action_hit"] for r in rr), k
others = ["xpath", "idxpath", "attr", "legacy_similo", "legacy_von", "legacy_hybrid"]
assert len({bf[k]["exact_hits"] for k in others}) == 1 and all(bf[k]["action_hits"] == bf[k]["exact_hits"] for k in others)
common = bf["xpath"]["exact_hits"]
for name, k in (("releaseXpathHits", "xpath"), ("releaseIdXpathHits", "idxpath"), ("releaseAttrHits", "attr"),
                ("releaseSimiloHits", "legacy_similo"), ("releaseCssHits", "released_css")):
    macro(name, bf[k]["exact_hits"])
macro("releaseAllOtherHits", common)                             # XPath, id-XPath, attribute, Legacy Similo, VON, Hybrid: all equal
macro("releaseRoleNameExact", bf["ax_rolename"]["exact_hits"]); macro("releaseRoleNameAction", bf["ax_rolename"]["action_hits"])
# releaseVonHits, releaseHybridHits, releaseTargets already exist (release-numbers.tex, written by evaluate_reprobreak.py)
rel = ART.parent / "manuscript/release-numbers.tex"
if rel.exists():
    t = rel.read_text(encoding="utf-8")
    for n, k in (("releaseVonHits", "legacy_von"), ("releaseHybridHits", "legacy_hybrid")):
        assert re.search(r"\\newcommand\{\\%s\}\{%d\}" % (n, bf[k]["exact_hits"]), t), n
    assert re.search(r"\\newcommand\{\\releaseTargets\}\{43\}", t)
dmn = re.sub(r"\s+", " ", (ART / "DATA.md").read_text(encoding="utf-8"))   # sentences of DATA.md that state these counts
assert "old CSS fails on all %d" % bf["released_css"]["n"] in dmn and bf["released_css"]["exact_hits"] == 0
assert "recover %d exact targets" % common in dmn
assert "recovers %d exact targets or %d action-equivalent" % (bf["ax_rolename"]["exact_hits"], bf["ax_rolename"]["action_hits"]) in dmn
R["release_initial_43"] = {k: {"exact": v["exact_hits"], "action": v["action_hits"], "n": v["n"]} for k, v in bf.items()}
R["release_initial_43"]["data_md_matches"] = True

LAB = ["grounder", "pairs", "break k/n", "fix k/n", "net", "net pp", "break % [CI]", "fix % [CI]", "net pp [CI]"]
for key, title in (("fr", "Frontier (single-operator pairs, AX preserved), 1100 pairs"), ("co", "Composed operator (All), 546 steps")):
    MD.append("\n### %s: break = correct before and wrong after, fix = wrong before and correct after, net = fix - break\n" % title)
    MD.append("| " + " | ".join(LAB) + " |"); MD.append("|" + "---|" * len(LAB))
    MD.extend("| " + " | ".join(str(c) for c in r) + " |" for r in T[key])
MD.append("\n### Release: exact and action-equivalent hits on the 43 initial targets (before the frontier filter)\n")
MD.append("| locator | exact | action-equivalent |\n|---|---|---|")
MD.extend("| %s | %d/43 | %d/43 |" % (k, v["exact_hits"], v["action_hits"]) for k, v in bf.items())

FILES = [RES / "m2w_llm_ground_q7.jsonl", RES / "m2w_summary_q7.json", RES / "reprobreak_initial_baselines.json", ART / "data/m2w_index.jsonl"] + \
        sorted(p for p in RES.glob("server_m2w_embpick*.jsonl") if "_lf" not in p.name)
tex = ["% Generated by artifact/code/revision_a5_flips.py (run from artifact/). Copied to manuscript/revision-numbers.tex by make_revision_numbers.py.",
       "% Numbers are of the 546 sampled Mind2Web steps and the 43 released ReproBreak targets, not of the field."]
tex += ["\\newcommand{\\%s}{%s}" % kv for kv in M.items()]
(HERE / "a5-numbers.tex").write_text("\n".join(tex) + "\n", encoding="utf-8", newline="\n")
(HERE / "a5_flips.json").write_text(json.dumps({"seed": SEED, "bootstrap_draws": B, "inputs_sha256": {p.name: sha(p) for p in FILES},
                                                "macros": M, "results": R}, indent=1) + "\n", encoding="utf-8", newline="\n")
(HERE / "a5_tables.md").write_text("\n".join(MD) + "\n", encoding="utf-8", newline="\n")
print("macros:", len(M)); print("\n".join(MD))
