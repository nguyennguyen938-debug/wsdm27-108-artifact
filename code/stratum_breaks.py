"""Break rates split by AX preservation, from the public per-step files alone (results_public/).

Pools single-operator step/edit pairs, as the AX-preserving columns of Table 1 do, and reports the
preserving, changed and pooled strata. Intervals are 95% task-cluster bootstraps (2,000 draws, seed
20261224); every grounder shares the same resampled tasks, so AX-minus-DOM contrasts are paired.

  python code/stratum_breaks.py              # print the strata; camera_ready_tables.py writes them to LaTeX
  python code/stratum_breaks.py --counts     # write STRATA_COUNTS.md: N, C, B, F for every grounder and stratum
"""
import sys

import numpy as np

import recompute_public as R

OPS = R.OPS[:-1]
NAMES = {"xpath": "Replay: absolute XPath", "idxpath": "Replay: id-anchored XPath", "attr": "Replay: attribute locator",
         "rolename": "Replay: role + name", "similo": "Similo (geometry-free)", "lex_ax": "Lexical, AX names",
         "emb_mindact": "MiniLM, MindAct view", "emb_ax": "MiniLM, AX", "llm_rawdom": r"\textbf{LLM, raw DOM}",
         "llm_mindact": r"\textbf{LLM, MindAct view}", "llm_ax": r"\textbf{LLM, AX}"}
STRATA = {"Pres": True, "Chg": False, "Pool": None}


def counts(data, tasks, g, same):
    """Per task: pairs, clean hits, drift hits, breaks, fixes."""
    steps, rows, meta = data
    a = np.zeros((len(tasks), 5))
    for op in OPS:
        for s in sorted(steps):
            m = meta[(s, op)]
            if not m["applicable"] or (same is not None and bool(m["ax_same"]) != same):
                continue
            x, y = rows.get((s, "BASE"), {}).get(g), rows.get((s, op), {}).get(g)
            if x is None or y is None:
                continue
            h, k = bool(x["hit"]), bool(y["hit"])
            a[tasks[steps[s]]] += [1, h, k, h and not k, k and not h]
    return a


def rates(a):
    n, c, d, b, f = (a[..., i] for i in range(5))
    return np.stack([100 * b / np.maximum(c, 1), 100 * (f - b) / n, 100 * d / n])


def analyse(llm_file):
    data = R.load("m2w_outcomes_embpick.jsonl", llm_file)
    tasks = {t: i for i, t in enumerate(sorted(set(data[0].values())))}
    draws = np.random.default_rng(20261224).multinomial(len(tasks), [1 / len(tasks)] * len(tasks), size=2000)
    out = {}
    for name, same in STRATA.items():
        for g in NAMES:
            a = counts(data, tasks, g, same)
            out[name, g] = (a.sum(0).astype(int), rates(a.sum(0)), rates(draws @ a))
    return out


def ci(bs):
    return np.percentile(bs, [2.5, 97.5])


def strata():
    """Macro list for strata-numbers.tex, and the two AX-changed cells of each Table 1 row."""
    mac = []
    q7 = None
    for tag, f in (("Qw", "m2w_outcomes_llm_q7.jsonl"), ("Ll", "m2w_outcomes_llm_l8.jsonl")):
        r = analyse(f)
        q7 = q7 or r
        for name in STRATA:
            for g, v in (("llm_ax", "Ax"), ("llm_mindact", "Ma"), ("llm_rawdom", "Raw")):
                (n, c, d, b, fx), e, bs = r[name, g]
                lo, hi = ci(bs[0])
                key = "strata%s%s%s" % (tag, name, v)
                mac += [(key + "Break", "%.1f" % e[0]), (key + "BreakCI", "%.1f [%.1f, %.1f]" % (e[0], lo, hi)),
                        (key + "B", b), (key + "C", c), (key + "Drift", "%.1f" % e[2]), (key + "Clean", "%.1f" % (100 * c / n)), (key + "Net", "%+.1f" % e[1])]
            for g, v in (("llm_mindact", "Ma"), ("llm_rawdom", "Raw")):
                d = r[name, "llm_ax"][1][0] - r[name, g][1][0]
                lo, hi = ci(r[name, "llm_ax"][2][0] - r[name, g][2][0])
                mac.append(("strata%s%sAxMinus%s" % (tag, name, v), "%+.1f [%.1f, %.1f]" % (d, lo, hi)))
        if tag == "Qw":
            mac += [("strata%sN" % n, int(r[n, "llm_ax"][0][0])) for n in STRATA]
    # the preserving stratum must reproduce the counts recompute_public.py already verifies
    assert tuple(q7["Pres", "llm_mindact"][0][[0, 1, 3]]) == (1100, 503, 68)
    assert tuple(q7["Pres", "llm_rawdom"][0][[0, 1, 3, 4]]) == (1100, 411, 97, 83)
    assert all(q7["Pres", g][0][3] == 0 for g in ("llm_ax", "emb_ax", "lex_ax", "rolename"))
    assert q7["Pres", "llm_ax"][0][0] + q7["Chg", "llm_ax"][0][0] == q7["Pool", "llm_ax"][0][0]
    cells = {}
    for g in NAMES:
        _, e, bs = q7["Chg", g]
        lo, hi = ci(bs[0])
        net = "%+.0f" % e[1] if abs(e[1]) >= 0.5 else "%+.1f" % e[1]   # avoid printing "-0"
        cells[g] = r"%.0f{\scriptsize$\pm$%.0f} & %s" % (e[0], (hi - lo) / 2, net)
    return mac, cells


def counts_table():
    """STRATA_COUNTS.md, from the public files; also checks the published Table 1 counts."""
    out = ["# Counts behind the break rates", "",
           "Written by `python code/stratum_breaks.py --counts`. Units are applicable step/edit pairs of the five single operators,",
           "label-quoting sentences. N: pairs. C: correct on the clean page. B: correct to wrong. F: wrong to correct.",
           "Break rate = 100 B / C (undefined when C = 0). Net change = 100 (F - B) / N, in percentage points.",
           "C counts pairs, not steps: a step contributes once per applicable edit, so C is not clean accuracy times N.",
           "AX preservation is `ax_same` in `results_public/m2w_flags.jsonl`.",
           "The Qwen2.5-32B reader ran only on Attr and Wrap, so its strata are marked and not comparable with the others.", "",
           "| Model | View or method | Stratum | N | C | B | F | Break rate (%) | Net change (pp) | Outcomes |",
           "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    label = {"Pres": "AX-preserving", "Chg": "AX-changed", "Pool": "pooled"}
    views = {"llm_ax": "AX", "llm_mindact": "MindAct", "llm_rawdom": "raw DOM"}
    base = [("Replay", {"xpath": "absolute XPath", "idxpath": "id-anchored XPath", "attr": "attribute locator", "rolename": "role + name",
                        "similo": "Similo (geometry-free)"}, "m2w_outcomes_replay.jsonl"),
            ("Lexical", {"lex_ax": "AX names"}, "m2w_outcomes_embpick.jsonl"),
            ("MiniLM-L6-v2", {"emb_ax": "AX", "emb_mindact": "MindAct"}, "m2w_outcomes_embpick.jsonl")]
    runs = [("m2w_outcomes_llm_q7.jsonl", base + [("Qwen2.5-7B-Instruct-AWQ", views, "m2w_outcomes_llm_q7.jsonl")]),
            ("m2w_outcomes_llm_l8.jsonl", [("Llama-3.1-8B-Instruct-AWQ", views, "m2w_outcomes_llm_l8.jsonl")]),
            ("m2w_outcomes_llm_q32.jsonl", [("Qwen2.5-32B-Instruct-AWQ", views, "m2w_outcomes_llm_q32.jsonl")])]
    for run, groups in runs:
        data = R.load("m2w_outcomes_embpick.jsonl", run)
        tasks = {t: i for i, t in enumerate(sorted(set(data[0].values())))}
        for model, methods, source in groups:
            for g, name in methods.items():
                for key, same in STRATA.items():
                    n, c, _, b, f = counts(data, tasks, g, same).sum(0).astype(int)
                    if n == 0:
                        continue
                    if model.startswith("Qwen2.5-7B") and key == "Pres":
                        assert (n, c, b, f) == {"llm_ax": (1100, 596, 0, 0), "llm_mindact": (1100, 503, 68, 25), "llm_rawdom": (1100, 411, 97, 83)}[g]
                    out.append("| %s | %s | %s | %d | %d | %d | %d | %s | %+.2f | `results_public/%s` |" % (
                        model, name, label[key] + (" (Attr, Wrap only)" if "32B" in model else ""), n, c, b, f, "%.2f" % (100 * b / c) if c else "undefined", 100 * (f - b) / n, source))
    (R.ROOT / "STRATA_COUNTS.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if "--counts" in sys.argv[1:]:
        counts_table()
        raise SystemExit
    macros, table_cells = strata()
    for k, v in macros:
        print(k, v)
    for k, v in table_cells.items():
        print("%-28s %s" % (NAMES[k], v))
