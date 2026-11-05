"""Recompute the Table 1 statistics from the public per-step files alone.

Reads only results_public/ (step ids, drift operator, grounder, hit and node-id flags; no page
text, no model output) and repeats the task-cluster bootstrap of analyze_m2w.py with the same
seeds and the same draw order, so the intervals should match results/m2w_summary_q7.json
and results/m2w_summary_q7_lf2.json to the last digit when those files are present.

  python code/recompute_public.py             # print Table 1 and compare with the shipped summaries
  python code/recompute_public.py --draws 200 # quick run; the comparison is then skipped

The bootstrap resamples tasks with replacement (`B` = 2000 draws), exactly as the paper states.
"""
import argparse
import collections
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "results_public"
OPS = ["ATTR", "WRAP", "RELABEL", "REORDER", "NAVMOVE", "ALL"]
NONLLM = ["xpath", "idxpath", "attr", "rolename", "similo"]
EMB = ["emb_ax", "emb_mindact", "emb_rawdom", "lex_dom", "lex_ax"]
LLM = ["llm_ax", "llm_mindact", "llm_rawdom"]
GROUNDERS = NONLLM + EMB + LLM
ROWS = [("xpath", "Replay: absolute XPath", "old el."), ("idxpath", "Replay: id-anchored XPath", "old el."),
        ("attr", "Replay: attribute locator", "old el."), ("rolename", "Replay: role + name", "old el."),
        ("similo", "Similo (geometry-free)", "old el."), ("lex_ax", "Lexical, AX names", "intent"),
        ("emb_mindact", "MiniLM, MindAct view", "intent"), ("emb_ax", "MiniLM, AX", "intent"),
        ("llm_rawdom", "LLM, raw DOM", "intent"), ("llm_mindact", "LLM, MindAct view", "intent"),
        ("llm_ax", "LLM, AX", "intent")]


def jsonl(name):
    with open(PUB / name, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load(emb_file, llm_file):
    """rows[(sid, op)][grounder] = {hit, unit}; meta[(sid, op)] = {applicable, ax_same}; task of each step."""
    steps = {r["sid"]: r["task_id"] for r in jsonl("m2w_steps.jsonl") if r["analysed"]}
    meta = {(r["sid"], r["op"]): r for r in jsonl("m2w_flags.jsonl")}
    rows = {(r["sid"], r["op"]): dict(r["g"]) for r in jsonl("m2w_outcomes_replay.jsonl")}
    for r in jsonl(emb_file):
        if (r["sid"], r["op"]) in rows:
            rows[(r["sid"], r["op"])].update(r["g"])
    for r in jsonl(llm_file):
        k = (r["sid"], r["op"])
        if k in rows:
            for view, g in r["g"].items():
                rows[k]["llm_" + view] = {"hit": g["hit"], "unit": g["unit"]}
    return steps, rows, meta


def mean(xs):
    return float(np.mean(xs)) if len(xs) else None


def boot_ci(vals_by_task, fn, rng, B):
    tasks = list(vals_by_task)
    est = fn([v for t in tasks for v in vals_by_task[t]])
    bs = []
    for _ in range(B):
        samp = [v for t in rng.choices(tasks, k=len(tasks)) for v in vals_by_task[t]]
        if samp:
            bs.append(fn(samp))
    bs = [b for b in bs if b is not None and not (isinstance(b, float) and math.isnan(b))]
    if est is None or not bs:
        return [est, None, None]
    return [est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def table1_stats(emb_file, llm_file, B=2000):
    steps, rows, meta = load(emb_file, llm_file)
    sids = sorted(steps)
    task = steps.get
    rng = random.Random(0)
    for op in OPS:                       # same call order as analyze_m2w.py, so the seeded draws line up
        by_t = collections.defaultdict(list)
        for s in sids:
            if meta[(s, op)]["applicable"]:
                by_t[task(s)].append(1.0 * meta[(s, op)]["ax_same"])
        boot_ci(by_t, mean, rng, B)
    tab = {}
    for g in GROUNDERS:
        tab[g] = {}
        have = [s for s in sids if rows.get((s, "BASE"), {}).get(g) is not None]
        by_t = collections.defaultdict(list)
        for s in have:
            by_t[task(s)].append(1.0 * rows[(s, "BASE")][g]["hit"])
        tab[g]["BASE"] = {"acc": boot_ci(by_t, mean, rng, B)}
        for op in OPS:
            app = [s for s in have if meta[(s, op)]["applicable"] and rows.get((s, op), {}).get(g) is not None]
            if not app:
                continue
            recs = collections.defaultdict(list)
            for s in app:
                b, v = rows[(s, "BASE")][g], rows[(s, op)][g]
                recs[task(s)].append((b["hit"], v["hit"], b["unit"] != v["unit"], meta[(s, op)]["ax_same"]))
            f_acc = lambda xs: mean([x[1] for x in xs])
            f_viol = lambda xs: mean([x[2] for x in xs])
            f_break = lambda xs: mean([1.0 - x[1] for x in xs if x[0]]) if any(x[0] for x in xs) else None
            f_ret = lambda xs: (mean([x[1] for x in xs]) / mean([x[0] for x in xs])) if mean([x[0] for x in xs]) else None
            tab[g][op] = {"acc": boot_ci(recs, f_acc, rng, B), "violation": boot_ci(recs, f_viol, rng, B),
                          "break_rate": boot_ci(recs, f_break, rng, B), "retention": boot_ci(recs, f_ret, rng, B)}
    fr = {}
    for g in GROUNDERS:
        b = v_ = n_ = br = brn = 0
        for op in OPS[:-1]:
            for s in sids:
                if not meta[(s, op)]["applicable"] or not meta[(s, op)]["ax_same"]:
                    continue
                x, y = rows.get((s, "BASE"), {}).get(g), rows.get((s, op), {}).get(g)
                if x is None or y is None:
                    continue
                n_ += 1; b += x["hit"]; v_ += y["hit"]
                if x["hit"]:
                    brn += 1; br += (not y["hit"])
        if n_:
            fr[g] = {"n": n_, "net_change": (v_ - b) / n_, "break_rate": br / brn if brn else None}
    rngb = random.Random(7)
    for g in list(fr):
        out_ = collections.defaultdict(list)
        for op in OPS[:-1]:
            for s in sids:
                if not meta[(s, op)]["applicable"] or not meta[(s, op)]["ax_same"]:
                    continue
                x, y = rows.get((s, "BASE"), {}).get(g), rows.get((s, op), {}).get(g)
                if x is None or y is None or not x["hit"]:
                    continue
                out_[task(s)].append(1.0 * (not y["hit"]))
        if out_:
            fr[g]["break_ci"] = boot_ci(out_, mean, rngb, B)
    return tab, fr, len(sids), len({task(s) for s in sids})


def pct(x, d=0):
    return ("%%.%df" % d) % (100 * x) if x is not None else "--"


def pm(ci):
    if ci is None or ci[0] is None:
        return "--"
    return pct(ci[0]) if ci[1] is None else "%s +/- %s" % (pct(ci[0]), pct((ci[2] - ci[1]) / 2))


def compare(tab, fr, summary):
    """Largest absolute difference to the shipped summary, over every number Table 1 prints."""
    worst = 0.0
    for g, _, _ in ROWS:
        pairs = [(tab[g]["BASE"]["acc"], summary["grounders"][g]["BASE"]["acc"]),
                 (tab[g]["ALL"]["acc"], summary["grounders"][g]["ALL"]["acc"]),
                 (tab[g]["ALL"]["break_rate"], summary["grounders"][g]["ALL"]["break_rate"]),
                 ([fr[g]["net_change"]], [summary["frontier_accuracy"][g]["net_change"]]),
                 ([fr[g]["break_rate"]], [summary["frontier_accuracy"][g]["break_rate"]])]
        if "break_ci" in fr[g] and "break_ci" in summary["frontier_accuracy"][g]:
            pairs.append((fr[g]["break_ci"], summary["frontier_accuracy"][g]["break_ci"]))
        for mine, theirs in pairs:
            for a, b in zip(mine, theirs):
                if a is None and b is None:
                    continue
                worst = max(worst, float("inf") if (a is None) != (b is None) else abs(a - b))
    return worst


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args(argv)
    ok = True
    for title, emb, llm, summary in (
            ("original step sentences", "m2w_outcomes_embpick.jsonl", "m2w_outcomes_llm_q7.jsonl", "m2w_summary_q7.json"),
            ("label-free step sentences", "m2w_outcomes_embpick_lf2.jsonl", "m2w_outcomes_llm_q7_lf2.jsonl", "m2w_summary_q7_lf2.json")):
        tab, fr, n_steps, n_tasks = table1_stats(emb, llm, a.draws)
        print("== %s: %d steps, %d tasks, %d bootstrap draws" % (title, n_steps, n_tasks, a.draws))
        print("%-26s %-8s %-10s %-10s %6s %-10s %6s" % ("grounder", "input", "clean", "break", "dAcc", "all acc", "all brk"))
        for g, name, inp in ROWS:
            f = fr[g]
            brk = pct(f["break_rate"]) if not f.get("break_ci") or f["break_rate"] == 0 else pm(f["break_ci"])
            print("%-26s %-8s %-10s %-10s %+6.0f %-10s %6s" % (name, inp, pm(tab[g]["BASE"]["acc"]), brk, 100 * f["net_change"],
                                                               pm(tab[g]["ALL"]["acc"]), pct(tab[g]["ALL"]["break_rate"][0])))
        path = ROOT / "results" / summary
        if a.draws == 2000 and path.exists():
            worst = compare(tab, fr, json.loads(path.read_text(encoding="utf-8")))
            print("largest difference to %s: %.3g  %s" % (summary, worst, "(identical)" if worst < 1e-9 else "(MISMATCH)"))
            ok = ok and worst < 1e-9
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
