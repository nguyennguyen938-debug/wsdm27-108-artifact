"""Render every number, table and figure of the manuscript from results/*.json (round-1 revision).
usage: make_tables.py  ->  manuscript/numbers.tex, manuscript/tables/*.tex, manuscript/figures/*.pdf
Main run: Qwen2.5-7B-Instruct-AWQ with the constrained-choice harness (tag _q7); replication _l8."""
import json, os, re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import paperfig
from paperfig import GRAY, BLUE, ORANGE, AQUA, GREEN

A = os.path.join(os.path.dirname(__file__), "..")
R, MS = os.path.join(A, "results"), os.path.join(A, "..", "manuscript")
T = "_q7"
macros = {}
DIG = {"0": "Zero", "1": "One", "2": "Two", "3": "Three", "4": "Four", "5": "Five", "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine"}

def J(name):
    p = os.path.join(R, name)
    return json.load(open(p)) if os.path.exists(p) else None

def pct(x, d=0):
    return ("%%.%df" % d) % (100 * x) if x is not None else "--"

def pm(ci, d=0):
    """estimate with the half-width of its 95% CI"""
    if ci is None or ci[0] is None: return "--"
    if ci[1] is None: return pct(ci[0], d)
    return "%s{\\scriptsize$\\pm$%s}" % (pct(ci[0], d), pct((ci[2] - ci[1]) / 2, d))

def m(name, val):
    name = re.sub(r"[^A-Za-z]", "", "".join(DIG.get(ch, ch) for ch in name))
    assert name not in macros or macros[name] == val, "macro collision: %s" % name
    macros[name] = val

def P(x, d=0): return pct(x, d) + "\\%"

def pv(p): return "$p<0.01$" if p < 0.005 else "$p=%.2f$" % p

ROWS = [("xpath", "Replay: absolute XPath", "old el."), ("idxpath", "Replay: id-anchored XPath", "old el."),
        ("attr", "Replay: attribute locator", "old el."), ("rolename", "Replay: role + name", "old el."),
        ("similo", "Similo (geometry-free)", "old el."),
        ("lex_ax", "Lexical, AX names", "intent"), ("emb_mindact", "MiniLM, MindAct view", "intent"),
        ("emb_ax", "MiniLM, AX", "intent"), ("llm_rawdom", "LLM, raw DOM", "intent"),
        ("llm_mindact", "LLM, MindAct view", "intent"), ("llm_ax", "LLM, AX", "intent")]

def main():
    S, SL = J("m2w_summary%s.json" % T), J("m2w_summary%s_lf.json" % T)
    S2 = J("m2w_summary%s_lf2.json" % T)
    RP, PR = J("repair_summary%s.json" % T), J("repair_prediction%s.json" % T)
    FX, QA, SR = J("frontier_extras%s.json" % T), J("intent_quote_audit.json"), J("similo_repro.json")
    LL = J("m2w_summary_l8.json")
    os.makedirs(os.path.join(MS, "tables"), exist_ok=True); os.makedirs(os.path.join(MS, "figures"), exist_ok=True)
    G, O, F = S["grounders"], S["operators"], S["frontier_accuracy"]
    # ---- data and frontier
    m("nSteps", S["n_steps"]); m("nTasks", S["n_tasks"]); m("nWebsites", S["n_websites"])
    for op in ("ATTR", "WRAP", "RELABEL", "REORDER", "NAVMOVE", "ALL"):
        m("nAXpres" + op, P(O[op]["ax_preserved"][0])); m("nApp" + op, O[op]["applicable"])
    m("nAXpresWRAPci", "%s, %s" % (pct(O["WRAP"]["ax_preserved"][1]), pct(O["WRAP"]["ax_preserved"][2])))
    m("nPresN", S["prop1"]["llm_ax"]["n_preserved"])
    for g in ("llm_mindact", "llm_rawdom", "similo", "attr", "emb_mindact", "emb_rawdom"):
        m("brk" + g, P(F[g]["break_rate"])); m("net" + g, "%.1f" % (100 * F[g]["net_change"])); m("vio" + g, P(S["prop1"][g]["rate_preserved"]))
    m("nParseFail", P(max(v["parse_fail_rate"] for v in S["parse_fail"].values()), 1))
    if FX:
        m("nUncN", FX["uncached"]["n"]); m("nUncViol", FX["uncached"]["violations"])
        fc = FX["fixed_candidate_set"]
        for v in ("ax", "mindact", "rawdom"):
            m("fixbrk" + v, P(fc[v]["break_rate"])); m("fixvio" + v, P(fc[v]["violation"]))
            m("fixacc" + v, P(fc[v]["acc_clean"], 1))      # clean accuracy of each view on the same fifteen candidates (n = fc[v]["n"] pairs)
        accs = [fc[v]["acc_clean"] for v in ("ax", "mindact", "rawdom")]
        m("fixaccgap", "%.1f" % (100 * (max(accs) - min(accs))))   # largest gap between the three views, in points
    for g in ("llm_ax", "llm_mindact", "llm_rawdom", "rolename", "similo"):
        m("acc" + g + "BASE", pct(G[g]["BASE"]["acc"][0])); m("acc" + g + "ALL", pct(G[g]["ALL"]["acc"][0]))
        m("brk" + g + "ALL", P(G[g]["ALL"]["break_rate"][0]))
    m("accrolenameRELABEL", pct(G["rolename"]["RELABEL"]["acc"][0]))
    m("nRecallAx", P(S["shortlist_recall"]["llm_ax"]["gold_in_top15"])); m("nRecallRaw", P(S["shortlist_recall"]["llm_rawdom"]["gold_in_top15"]))
    m("nRecallMa", P(S["shortlist_recall"]["llm_mindact"]["gold_in_top15"]))
    m("nRetSynAx", "%.2f" % S["retention_all"]["llm_ax"])
    m("nRetSynLo", P(min(S["retention_all"][g] for g in ("llm_ax", "llm_mindact", "llm_rawdom", "emb_ax", "emb_mindact", "lex_ax"))))
    m("nRetSynHi", P(max(S["retention_all"][g] for g in ("llm_ax", "llm_mindact", "llm_rawdom", "emb_ax", "emb_mindact", "lex_ax"))))
    if SL:
        GL = SL["grounders"]; IO = ("llm_ax", "llm_mindact", "llm_rawdom", "emb_ax", "emb_mindact", "lex_ax")
        for g in ("llm_ax", "llm_mindact", "llm_rawdom"):
            m("lfacc" + g + "BASE", pct(GL[g]["BASE"]["acc"][0])); m("lfacc" + g + "ALL", pct(GL[g]["ALL"]["acc"][0])); m("lfacc" + g + "RELABEL", pct(GL[g]["RELABEL"]["acc"][0]))
        rets = [SL["retention_all"][g] for g in IO if SL["retention_all"].get(g) is not None]
        m("nLfRetSynLo", P(min(rets))); m("nLfRetSynHi", P(max(rets)))
        m("nLfRetSynAx", "%.2f" % SL["retention_all"]["llm_ax"])
    # Only Mind2Web evidence remains eligible after archive-lineage deletion.
    if QA:
        m("nQuoteMtw", P(QA["m2w_original"]["quote_rate"]))
        m("nLfMtwN", QA["m2w_labelfree"]["n"])
        m("nLfMtwDrop", QA["m2w_labelfree"]["dropped"])
    if SR:
        m("nSimRepLoc", SR["located"]); m("nSimRepN", SR["pairs"]); m("nSimRepPct", P(SR["located"] / SR["pairs"], 1))
    # ---- repair
    if RP:
        oc = RP["oracle"]
        for op in ("BASE", "ALL", "RELABEL"):
            m("orc" + op + "Pzero", P(oc[op]["P0"])); m("orc" + op + "rOne", P(oc[op]["r1"])); m("orc" + op + "rThree", P(oc[op]["r3"]))
        for k, nm in (("p_yes", "Self"), ("p_ctx", "Ctx")):
            v = RP["verifiers"][k]; m("nAUC" + nm, "%.2f" % v["auc"]); m("nAlpha" + nm, P(v["alpha0_t05"])); m("nBeta" + nm, P(v["beta0_t05"]))
            cf = RP["crossfit"][k]
            for meth in ("eq1_same_op", "eq1_clean_transfer", "direct_same_op", "no_change"):
                m("cf" + nm + meth, "%.1f" % (100 * cf[meth]))
                for grp in ("tree_kept", "tree_changed"): m("cf" + nm + meth + grp, "%.1f" % (100 * cf["groups"][grp][meth]))
        pre = RP["preregistered"]
        for op, v in pre.items():
            m("pre" + op + "pred", "%+.1f" % (100 * v["predicted"])); m("pre" + op + "t", "%g" % v["t_star"])
            m("pre" + op + "meas", "%+.1f" % (100 * v["measured"][0])); m("pre" + op + "ci", "%+.1f, %+.1f" % (100 * v["measured"][1], 100 * v["measured"][2]))
            m("selfgain" + op, "%+.1f" % (100 * v["measured_self_t05"][0])); m("ctxgain" + op, "%+.1f" % (100 * v["measured_ctx_t05"][0]))
        cm = RP["components"]
        for op in ("BASE", "RELABEL", "ALL"):
            m("cmp" + op + "FNR", "%.2f" % cm[op]["FNR"]); m("cmp" + op + "TNR", "%.2f" % cm[op]["TNR"]); m("cmp" + op + "cw", "%.2f" % cm[op]["c1w"])
            m("cmp" + op + "gain", "%+.1f" % (100 * cm[op]["gain_in_operator"]))
        m("nPredPays", sum(1 for v in PR["pred"].values() if v["repair_pays"]))
        m("nPredSignOK", sum(1 for op, v in pre.items() if (v["predicted"] > 0) == (v["measured"][0] > 0)))
        m("nPredN", len(pre))
        m("nPredMAE", "%.1f" % (100 * np.mean([abs(v["predicted"] - v["measured"][0]) for v in pre.values()])))
    RPL = J("repair_summary%s_lf2.json" % T)
    if RPL:
        pre = RPL["preregistered"]; drifted = [op for op in pre if op != "BASE"]
        inside = sum(1 for op in drifted if pre[op]["measured"][1] <= pre[op]["predicted"] <= pre[op]["measured"][2])
        m("nLfFcInside", inside); m("nLfFcN", len(drifted))
        m("lfpreALLpred", "%+.1f" % (100 * pre["ALL"]["predicted"])); m("lfpreALLmeas", "%+.1f" % (100 * pre["ALL"]["measured"][0]))
        m("lfpreALLci", "%+.1f, %+.1f" % (100 * pre["ALL"]["measured"][1], 100 * pre["ALL"]["measured"][2]))
        m("lfpreNAVMOVEpred", "%+.1f" % (100 * pre["NAVMOVE"]["predicted"])); m("lfpreNAVMOVEmeas", "%+.1f" % (100 * pre["NAVMOVE"]["measured"][0]))
        cm = RPL["components"]; m("lfcmpBASEFNR", "%.2f" % cm["BASE"]["FNR"]); m("lfcmpALLFNR", "%.2f" % cm["ALL"]["FNR"])
        m("nLfMaxAbsGain", "%.0f" % (100 * max(abs(v["measured"][0]) for v in pre.values())))
        dd = [op for op in ("RELABEL", "REORDER", "NAVMOVE", "ALL")]
        m("nLfGainLo", "%+.1f" % (100 * min(pre[o]["measured"][0] for o in dd))); m("nLfGainHi", "%+.1f" % (100 * max(pre[o]["measured"][0] for o in dd)))
        m("nLfBeatsNull", sum(1 for o in dd if abs(pre[o]["predicted"] - pre[o]["measured"][0]) < abs(pre[o]["measured"][0])))
    for k, nm in (("", "One"), ("_lf2", "Two")):
        RPX = J("repair_summary%s%s.json" % (T, k))
        if RPX and "forecast_scoring" in RPX:
            m("fc" + nm + "mae", "%.1f" % (100 * RPX["forecast_scoring"]["mae_forecast"])); m("fc" + nm + "null", "%.1f" % (100 * RPX["forecast_scoring"]["mae_null"]))
    pv_ = S["paired_views"]
    m("nAxMindactDiff", "%+.1f" % (100 * pv_["ax_minus_mindact"]["diff"][0])); m("nAxMindactCI", "%+.1f, %+.1f" % (100 * pv_["ax_minus_mindact"]["diff"][1], 100 * pv_["ax_minus_mindact"]["diff"][2]))
    if LL:
        pl = LL["paired_views"]
        m("nLlAxMindactDiff", "%+.1f" % (100 * pl["ax_minus_mindact"]["diff"][0])); m("nLlAxMindactCI", "%+.1f, %+.1f" % (100 * pl["ax_minus_mindact"]["diff"][1], 100 * pl["ax_minus_mindact"]["diff"][2]))
        m("nLlAccMindact", P(LL["grounders"]["llm_mindact"]["BASE"]["acc"][0]))
    def rci(x): return "%.2f [%.2f, %.2f]" % tuple(x)
    for nm, SS in (("Q", S), ("F", S2)):
        if SS:
            for op in ("RELABEL", "ALL"): m("ret" + nm + op, rci(SS["grounders"]["llm_ax"][op]["retention"]))
    RD = J("reader_q32.json")
    if RD:
        V = RD["views"]
        m("rdAxClean", P(V["ax"]["clean"][0])); m("rdMaClean", P(V["mindact"]["clean"][0]))
        m("rdBrkMa", "%s [%s, %s]" % (P(V["mindact"]["frontier_break"][0], 1), pct(V["mindact"]["frontier_break"][1], 1), pct(V["mindact"]["frontier_break"][2], 1)))
        m("rdBrkRaw", "%s [%s, %s]" % (P(V["rawdom"]["frontier_break"][0], 1), pct(V["rawdom"]["frontier_break"][1], 1), pct(V["rawdom"]["frontier_break"][2], 1)))
        m("rdAxMa", "%+.1f [%+.1f, %+.1f]" % tuple(100 * x for x in RD["ax_minus_mindact_clean"]))
    RRC = J("reader_retrieval_cuda_summary.json") or J("reader_retrieval_summary.json")
    if RRC:
        for view, short in (("ax", "Ax"), ("mindact", "Ma"), ("rawdom", "Raw")):
            base = RRC["views"][view]["operators"]["BASE"]
            for retriever, rshort in (("minilm", "Mini"), ("cross_encoder", "Ce")):
                m("retReader" + short + rshort + "Acc", "%.1f" % (100 * base["retrievers"][retriever]["accuracy"][0]))
            diff = base["paired_ce_minus_minilm"]["accuracy"]
            m("retReader" + short + "Diff", "%+.1f [%+.1f, %+.1f]" % tuple(100 * x for x in diff))
            frontier = RRC["views"][view]["frontier"]["single_operators"]["True"]
            for retriever, rshort in (("minilm", "Mini"), ("cross_encoder", "Ce")):
                ci = frontier[retriever]["break_rate"]
                m("retReader" + short + rshort + "Break", "%.1f [%.1f, %.1f]" % tuple(100 * x for x in ci))
    SRt = J("sentence_retention.json")
    if SRt:
        for op in ("RELABEL", "ALL"): m("retDiff" + op, "%+.2f [%+.2f, %+.2f]" % tuple(SRt[op]["diff"]))
    if S2:
        G2 = S2["grounders"]
        for g in ("llm_ax", "llm_mindact", "llm_rawdom"):
            for op in ("BASE", "RELABEL", "ALL"): m("lftwo" + g + op, pct(G2[g][op]["acc"][0]))
        m("nLfTwoRetAx", "%.2f" % S2["retention_all"]["llm_ax"])
        m("nLfTwoN", S2["n_llm_steps"])
    if QA and "m2w_labelfree" in QA:
        m("nLfLeak", QA["m2w_labelfree"]["paraphrase_leak"]); m("nLfLeakN", QA["m2w_labelfree"]["n_with_paraphrase"])
        m("nLfLeakRate", P(QA["m2w_labelfree"]["paraphrase_leak_rate"])); m("nTaskLabel", P(QA["m2w_labelfree"]["task_text_rate"]))
        if "m2w_labelfree2" in QA and QA["m2w_labelfree2"].get("paraphrase_leak") is not None:
            m("nLfTwoLeak", QA["m2w_labelfree2"]["paraphrase_leak"]); m("nLfTwoDrop", QA["m2w_labelfree2"]["dropped"])
            macros["nTaskLabel"] = P(QA["m2w_labelfree2"]["task_text_rate"]); m("nLfTwoEmpty", QA["m2w_labelfree2"]["empty_banned"])
    # ---- length law (limitations)
    nd = S["prop3_nondegenerate"]
    m("nLenMAE", "%.1f" % (100 * nd["mae_indep"])); m("nLenMean", P(nd["mean_measured"], 1)); m("nLenRel", P(nd["mean_abs_rel_error"]))
    # ---- replication
    if LL:
        m("nLlViolAx", LL["prop1"]["llm_ax"]["viol_preserved"]); m("nLlBrkMindact", P(LL["frontier_accuracy"]["llm_mindact"]["break_rate"]))
        m("nLlBrkRaw", P(LL["frontier_accuracy"]["llm_rawdom"]["break_rate"])); m("nLlAccAx", P(LL["grounders"]["llm_ax"]["BASE"]["acc"][0]))
        m("nLlParse", P(max(v["parse_fail_rate"] for v in LL["parse_fail"].values()), 1))
    # ---------------- Table 1 (synthetic drift only)
    two = S2 is not None
    L = ["\\begin{tabular}{@{}llrrrrr" + ("rr" if two else "") + "@{}}\\toprule",
         "& & & \\multicolumn{2}{c}{Inside frontier} & \\multicolumn{2}{c}{Composed op.\\ (All)}" + (" & \\multicolumn{2}{c}{Label-free sent.}" if two else "") + " \\\\",
         "\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}" + ("\\cmidrule(lr){8-9}" if two else ""),
         "Grounder & Input & Clean & Break & $\\Delta$acc & Acc. & Break" + (" & Clean & All" if two else "") + " \\\\\\midrule"]
    for key, name, inp in ROWS:
        g = G[key]; f = F[key]
        brk = pct(f["break_rate"]) if not f.get("break_ci") or f["break_rate"] == 0 else pm(f["break_ci"])
        cells = [pm(g["BASE"]["acc"]), brk, "%+.0f" % (100 * f["net_change"]), pm(g["ALL"]["acc"]), pct(g["ALL"]["break_rate"][0])]
        if two:
            if inp == "intent": cells += [pm(S2["grounders"][key]["BASE"]["acc"]), pm(S2["grounders"][key]["ALL"]["acc"])]
            else: cells += ["n/a", "n/a"]   # replay rows never read the step sentence
        L.append("%s & %s & %s\\\\" % (name, inp, " & ".join(cells)))
        if key in ("similo",): L.append("\\addlinespace[2pt]")
    L.append("\\bottomrule\\end{tabular}")
    open(os.path.join(MS, "tables", "tab_main.tex"), "w", newline="\n").write("\n".join(L) + "\n")
    # ---------------- Figure: repair (oracle ceiling vs verifiers), clean and All
    if RP:
        paperfig.apply_style()
        chains = None
        fig, ax = plt.subplots(1, 2, figsize=(3.4, 1.85), sharey=True)
        curves = RP.get("curves")
        for i, op in enumerate(("BASE", "ALL")):
            c = curves[op]
            rs = [0, 1, 2, 3]
            ax[i].plot(rs, c["oracle"], marker="o", color=GREEN, label="perfect verifier", markersize=3)
            ax[i].plot(rs, c["p_ctx"], marker="s", color=BLUE, label="32B, with context", markersize=3)
            ax[i].plot(rs, c["p_yes"], marker="^", color=ORANGE, label="7B self-check", markersize=3)
            ax[i].set_title("Clean" if op == "BASE" else "Composed (All)", loc="left", fontsize=7)
            ax[i].set_xticks(rs); ax[i].set_xlabel("repairs $r$"); ax[i].grid(True, axis="y")
        ax[0].set_ylabel("step accuracy")
        h, l = ax[0].get_legend_handles_labels()
        fig.legend(h, l, loc="lower center", ncol=3, fontsize=5.6, handlelength=1.4, columnspacing=0.9, bbox_to_anchor=(0.5, -0.01))
        fig.tight_layout(w_pad=0.6, rect=(0, 0.1, 1, 1)); fig.savefig(os.path.join(MS, "figures", "fig_repair.pdf")); plt.close(fig)
    with open(os.path.join(MS, "numbers.tex"), "w", newline="\n") as f:
        f.write("%% generated by code/make_tables.py from results/*.json; do not edit\n")
        for k, v in sorted(macros.items()): f.write("\\newcommand{\\%s}{%s}\n" % (k, v))
    print("macros", len(macros))

if __name__ == "__main__":
    main()
