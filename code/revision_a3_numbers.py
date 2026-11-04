"""A3: small counts the review of the revised draft asked for (L3, N3, N10, N13). No LLM, no GPU, no network.
Writes results/revision/: a3-numbers.tex, a3_numbers.json.
Run (from artifact/):  python code/revision_a3_numbers.py
Inputs: results/{reprobreak_menu_states_v2,reprobreak_inventory,m2w_summary_q7,m2w_summary_q7_lf2}.json, the saved LLM rows
(through analyze_m2w.load) and data/m2w_views (restricted, read locally; only counts leave this script).
All numbers are of the 546 sampled Mind2Web steps and the released ReproBreak cases, not of the field."""
import collections, gzip, hashlib, json, os, re
from pathlib import Path
import revision_a1_data_counts as D

ART = D.ART
RES = ART / "results"
HERE = RES / "revision"
HERE.mkdir(parents=True, exist_ok=True)
J = lambda n: json.loads((RES / n).read_text(encoding="utf-8"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
FILES = ["reprobreak_menu_states_v2.json", "reprobreak_inventory.json", "m2w_summary_q7.json", "m2w_summary_q7_lf2.json"]
MENU, INV, S, S2 = (J(n) for n in FILES)
M, R = {}, {}


def macro(name, val):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    assert name not in M, name
    M[name] = val


# L3: case count of the second commit pair (menu probe). Stored by evaluate_menu_states.py; cross-checked against the inventory.
n2 = MENU["n_pair_mined_cases"]
pairs = sorted((p for p in INV["pairs"]), key=lambda p: -p["n"])
repo1 = pairs[0]["repository"]
same_repo = [p["n"] for p in pairs if p["repository"] == repo1]
assert same_repo[0] == 210 and same_repo[1] == n2, (same_repo[:3], n2)      # next-largest pair of the same repository
macro("menuPairCases", n2)
R["L3"] = {"menu_pair_cases": n2, "same_repository_pair_sizes_top3": same_repo[:3],
           "largest_pairs_overall": [(p["repository"], p["n"]) for p in pairs[:4]],
           "note": "the next-largest pair overall (35 cases) belongs to another repository; the probe takes the next-largest of the same repository"}

# N10: relabeling steps lost with the label-free sentences (summary counts, no data read)
r_main = S["grounders"]["llm_ax"]["RELABEL"]["n"]
r_lf = S2["grounders"]["llm_ax"]["RELABEL"]["n"]
assert r_main == S["operators"]["RELABEL"]["applicable"] == 369
dropped_steps = S["n_steps"] - S2["n_llm_steps"]
assert dropped_steps == 11
ms_num = Path(D.REPO / "manuscript/numbers.tex")
if ms_num.exists():                                                         # \nLfTwoDrop is written by make_tables.py
    m = re.search(r"\\newcommand\{\\nLfTwoDrop\}\{(\d+)\}", ms_num.read_text(encoding="utf-8"))
    assert m is None or int(m.group(1)) == dropped_steps, "nLfTwoDrop disagrees with the summaries"
macro("lfTwoRelabelN", r_lf)
macro("lfTwoRelabelDrop", r_main - r_lf)
R["N10"] = {"steps_dropped_by_label_free": dropped_steps, "label_free_n_llm_steps": S2["n_llm_steps"],
            "relabel_applicable_main": r_main, "relabel_applicable_label_free": r_lf, "relabel_applicable_dropped": r_main - r_lf}

# N3: the steps where no AX candidate contains the gold target (LLM, clean page, step-level hit)
idx, rows, meta, _ = D.load_m2w()
sids = sorted({s for s, _ in rows})
assert len(sids) == 546
noax = [s for s in sids if not rows[(s, "BASE")]["llm_ax"]["gold_in_cands"]]
hits = {g: sum(1 for s in noax if rows[(s, "BASE")][g]["hit"]) for g in ("llm_ax", "llm_mindact", "llm_rawdom")}
assert hits["llm_ax"] == 0                        # a reader cannot pick a gold that is not offered
macro("noAxSteps", len(noax)); macro("noAxMindHit", hits["llm_mindact"]); macro("noAxRawHit", hits["llm_rawdom"])
R["N3"] = {"steps_without_ax_gold_candidate": len(noax), "clean_hits": hits,
           "gold_in_top15_among_them": {g: sum(1 for s in noax if rows[(s, "BASE")][g]["gold_in_topk"]) for g in hits}}

# N13: frontier pairs of Relabel and Reorder (AX signature unchanged): is the edit applied, does the page change elsewhere?
VD = ART / "data/m2w_views"
out = {}
for op, tag in (("RELABEL", "Relabel"), ("REORDER", "Reorder")):
    pairs_op = [s for s in sids if meta[(s, op)]["applicable"] and meta[(s, op)]["ax_same"]]
    st = collections.Counter()
    for s in pairs_op:
        v = json.load(gzip.open(VD / (s + ".json.gz"), "rt"))["variants"]
        b, x = v["BASE"], v[op]
        st["pairs"] += 1
        st["applied_flag"] += bool(x["applied"].get(op))
        st["ax_list_equal"] += (b["ax"] == x["ax"])                       # exposed tree identical, node by node
        key = lambda c: (c["mindact"], c["rawdom"], c["text"])
        st["dom_list_changed"] += ([key(c) for c in b["dom"]] != [key(c) for c in x["dom"]])
        st["dom_content_changed"] += (sorted(map(key, b["dom"])) != sorted(map(key, x["dom"])))
        st["dom_count_changed"] += (len(b["dom"]) != len(x["dom"]))
    out[op] = dict(st)
    assert st["pairs"] == (20 if op == "RELABEL" else 16) and st["applied_flag"] == st["pairs"]
    macro("kept" + tag + "Pairs", st["pairs"]); macro("kept" + tag + "Applied", st["applied_flag"])
    macro("kept" + tag + "DomChanged", st["dom_list_changed"])
R["N13"] = out

inputs = {n: sha(RES / n) for n in FILES}
tex = ["% Generated by artifact/code/revision_a3_numbers.py (run from artifact/). Copied to manuscript/revision-numbers.tex by make_revision_numbers.py.",
       "% Numbers are of the 546 sampled Mind2Web steps and the released ReproBreak cases, not of the field."]
tex += ["\\newcommand{\\%s}{%s}" % kv for kv in M.items()]
(HERE / "a3-numbers.tex").write_text("\n".join(tex) + "\n", encoding="utf-8", newline="\n")
(HERE / "a3_numbers.json").write_text(json.dumps({"inputs_sha256": inputs, "macros": M, "results": R}, indent=1) + "\n", encoding="utf-8", newline="\n")
print("macros:", len(M)); print(json.dumps(R, indent=1))
