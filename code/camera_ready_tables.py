"""Write the camera-ready tables and the macros added after review, from the public result files alone.

  python code/camera_ready_tables.py OUT              # OUT/{strata,shortlist-audit}-numbers.tex, OUT/tables/*.tex
  python code/camera_ready_tables.py OUT --lineage    # also refresh the entries of these files in LINEAGE.json

Table 1 and Table 2 carry the numbers of make_table1.py and make_semantic_table.py in the published layout.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

import recompute_public as R
import stratum_breaks as SB

ROOT = Path(__file__).resolve().parents[1]
SEED, DRAWS = 20261224, 2000
OUTCOMES = ["results_public/m2w_steps.jsonl", "results_public/m2w_flags.jsonl", "results_public/m2w_outcomes_replay.jsonl",
            "results_public/m2w_outcomes_embpick.jsonl", "results_public/m2w_outcomes_llm_q7.jsonl"]
SEMANTIC = ["results/semantic_rescoring.json", "results/semantic_uncertainty.json"]
OUTPUTS = {   # output -> (public inputs, helper scripts, note)
    "tables/tab_main.tex": (["results/m2w_summary_q7.json"] + OUTCOMES, ["stratum_breaks.py", "recompute_public.py"],
                            "Clean, AX-preserving and composed columns as in make_table1.py; AX-changed columns from stratum_breaks.py."),
    "tables/tab_semantic.tex": (SEMANTIC, [], "The numbers of make_semantic_table.py without the rank column."),
    "tables/tab_label_views.tex": (["results/m2w_summary_q7_lf2.json"], [], "Label-free sentences, clean and composed accuracy."),
    "strata-numbers.tex": (OUTCOMES + ["results_public/m2w_outcomes_llm_l8.jsonl"], ["stratum_breaks.py", "recompute_public.py"],
                           "Break rates by AX stratum for both readers."),
    "shortlist-audit-numbers.tex": (OUTCOMES + ["results/fixedset_q7.jsonl"], ["recompute_public.py"],
                                    "Shared-candidate comparison; task bootstrap, %d draws, seed %d." % (DRAWS, SEED)),
}


def load(name):
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


def pm(c):
    return r"%.0f{\scriptsize$\pm$%.0f}" % (100 * c[0], 50 * (c[2] - c[1]))


def table1(cells):
    s = load("m2w_summary_q7.json")
    head = [r"\begin{tabular}{@{}lrrrrrrr@{}}\toprule",
            r"& & \multicolumn{2}{c}{AX-preserving pairs} & \multicolumn{2}{c}{AX-changed pairs} & \multicolumn{2}{c}{Composed edits (All)}\\",
            r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}",
            r"Grounder & Clean acc. & Break rate & $\Delta$ acc. (pp) & Break rate & $\Delta$ acc. (pp) & Accuracy & Break rate\\\midrule",
            r"\multicolumn{8}{l}{\textit{Known-element replay}}\\"]
    for g, name in SB.NAMES.items():
        if g == "lex_ax":
            head.append(r"\midrule\multicolumn{8}{l}{\textit{Instruction-based grounding}}\\")
        x, f = s["grounders"][g], s["frontier_accuracy"][g]
        brk = "%.0f" % (100 * f["break_rate"]) if not f.get("break_ci") or f["break_rate"] == 0 else pm(f["break_ci"])
        head.append(" & ".join([name, pm(x["BASE"]["acc"]), brk, "%+.0f" % (100 * f["net_change"]), cells[g],
                                pm(x["ALL"]["acc"]), "%.0f" % (100 * x["ALL"]["break_rate"][0])]) + r"\\")
    return head + [r"\bottomrule\end{tabular}"]


def table2():
    r, u = load("semantic_rescoring.json"), load("semantic_uncertainty.json")
    inside = r["groups"]["inside"]
    out = [r"\begin{tabular}{@{}lrrr@{}}\toprule", r"Policy & All (32) & AX same (10) & AX changed (22)\\\midrule"]
    for p, name in {"A": "A: hardcoded", "B": "B: structural", "B2": "B2: det. repair", "C": "C: LLM repair", "D": "D: semantic"}.items():
        q = u["policies"][p]
        cell = lambda k: "%.1f [%.1f, %.1f]" % tuple(100 * v for v in [q[k]] + q[k + "_ci"])
        out.append(r"%s & %s & %.1f (%d/%d) & %s \\" % (name, cell("before"), 100 * inside["accuracy"][p], inside["hits"][p], inside["n"], cell("after")))
    return out + [r"\bottomrule\end{tabular}"]


def label_free():
    g = load("m2w_summary_q7_lf2.json")["grounders"]
    out = [r"\begin{tabular}{@{}lrr@{}}\toprule", r"Grounder & Clean accuracy & All accuracy\\\midrule"]
    for k in ("lex_ax", "emb_mindact", "emb_ax", "llm_rawdom", "llm_mindact", "llm_ax"):
        name = SB.NAMES[k].replace(r"\textbf{", "").replace("}", "")
        out.append(r"%s & %s & %s\\" % (name, pm(g[k]["BASE"]["acc"]), pm(g[k]["ALL"]["acc"])))
    return out + [r"\bottomrule\end{tabular}"]


def shared():
    """Each reader with its own candidates against the shared MiniLM-selected AX elements, on AX-preserving pairs."""
    steps, rows, meta = R.load("m2w_outcomes_embpick.jsonl", "m2w_outcomes_llm_q7.jsonl")
    fixed = {(r["sid"], r["op"]): r["g"] for r in map(json.loads, (ROOT / "results/fixedset_q7.jsonl").read_text(encoding="utf-8").splitlines())}
    pairs = [(s, o) for s in steps for o in R.OPS[:-1] if meta[s, o]["applicable"] and meta[s, o]["ax_same"]]
    tasks = {t: i for i, t in enumerate(sorted(set(steps.values())))}
    draws = np.random.default_rng(SEED).multinomial(len(tasks), [1 / len(tasks)] * len(tasks), size=DRAWS)
    change = lambda x: 100 * (x[..., 2] - x[..., 1]) / np.maximum(x[..., 0], 1)
    mac = [("sharedPairs", len(pairs)), ("sharedSteps", len(steps))]
    for v, tag in (("ax", "Ax"), ("mindact", "Mind"), ("rawdom", "Raw")):
        own = lambda s, o: bool(rows[s, o]["llm_" + v]["hit"])
        sh = lambda s, o: bool(fixed[s, o][v]["hit"])
        a = np.zeros((len(tasks), 3))   # correct on both clean pages, breaks with own, breaks with shared candidates
        for s, o in pairs:
            if own(s, "BASE") and sh(s, "BASE"):
                a[tasks[steps[s]]] += [1, not own(s, o), not sh(s, o)]
        n, b_own, b_sh = a.sum(0).astype(int)
        lo, hi = np.percentile(change(draws @ a), [2.5, 97.5])
        mac += [("shared%s%s" % (tag, k), x) for k, x in (
            ("NativeHits", sum(own(s, "BASE") for s in steps)), ("SharedHits", sum(sh(s, "BASE") for s in steps)),
            ("PairHits", sum(sh(s, "BASE") for s, _ in pairs)), ("CommonN", n), ("NativeBreaks", b_own), ("SharedBreaks", b_sh),
            ("DiffCI", "[%.1f, %.1f]" % (lo, hi)), ("Diff", "%.1f" % change(a.sum(0))))]
    return mac


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lineage(out):
    path = ROOT / "LINEAGE.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    keep = [e for e in d["entries"] if e["output"][len("manuscript/"):] not in OUTPUTS]
    new = [{"output": "manuscript/" + o, "output_sha256": digest(out / o), "script": "artifact/code/camera_ready_tables.py",
            "script_sha256": digest(__file__),
            "helper_scripts": [{"path": "artifact/code/" + h, "sha256": digest(ROOT / "code" / h)} for h in helpers],
            "result_inputs": [{"path": "artifact/" + i, "exists": True, "sha256": digest(ROOT / i)} for i in inputs],
            "local_data_inputs": [], "missing_result_inputs": [], "note": note} for o, (inputs, helpers, note) in OUTPUTS.items()]
    d["entries"] = sorted(keep + new, key=lambda e: e["output"])
    check = d["table1_provenance_check"]
    check.pop("table_sha256_matches_manuscript/tables/tab_main.tex", None)
    check["table_note"] = ("table1_provenance.json records the digest of the table as make_table1.py writes it. The published layout, with the "
                           "AX-changed columns, comes from camera_ready_tables.py.")
    path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--lineage", action="store_true")
    a = ap.parse_args()
    (a.out / "tables").mkdir(parents=True, exist_ok=True)
    macros, cells = SB.strata()
    tex = lambda kv: ["\\newcommand{\\%s}{%s}" % p for p in kv]
    body = {"tables/tab_main.tex": table1(cells), "tables/tab_semantic.tex": table2(), "tables/tab_label_views.tex": label_free(),
            "strata-numbers.tex": ["% generated by code/camera_ready_tables.py"] + tex(macros),
            "shortlist-audit-numbers.tex": ["% generated by code/camera_ready_tables.py"] + tex(shared())}
    assert set(body) == set(OUTPUTS)
    for name, lines in body.items():
        (a.out / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    if a.lineage:
        lineage(a.out)


if __name__ == "__main__":
    main()
