"""A1: numbers for P0 (T01 Table 1 denominators, T03 Inside column inputs, T10 operator composition, T11 ReproBreak funnel).
Writes results/revision/: a1-numbers.tex, a1_numbers.json, a1_tables.md.
Run (from artifact/):  python code/revision_a1_numbers.py
Inputs: artifact/results/{m2w_summary_q7,m2w_summary_q7_lf2,semantic_rescoring,reprobreak_inventory,
reprobreak_initial_validation,reprobreak_menu_states_v2}.json; artifact/data/m2w_views, m2w_index.jsonl and
data/external/reprobreak_snapshots (restricted, read locally, only aggregate counts leave this script)."""
import collections, hashlib, json, re
from pathlib import Path
import revision_a1_data_counts as D

HERE = D.ART / "results/revision"
HERE.mkdir(parents=True, exist_ok=True)
RES, MS = D.ART / "results", D.REPO / "manuscript"
FILES = ["m2w_summary_q7.json", "m2w_summary_q7_lf2.json", "semantic_rescoring.json", "reprobreak_inventory.json",
         "reprobreak_initial_validation.json", "reprobreak_menu_states_v2.json", "table1_provenance.json"]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
J = lambda n: json.loads((RES / n).read_text(encoding="utf-8"))
S, S2, SEM, INV, VAL, MENU = (J(n) for n in FILES[:6])
TAG = {"xpath": "Xpath", "idxpath": "Idxpath", "attr": "Attr", "rolename": "Rolename", "similo": "Similo", "lex_ax": "LexAx",
       "emb_mindact": "EmbMindact", "emb_ax": "EmbAx", "llm_rawdom": "LlmRawdom", "llm_mindact": "LlmMindact", "llm_ax": "LlmAx"}
OPT = {"ATTR": "Attr", "WRAP": "Wrap", "RELABEL": "Relabel", "REORDER": "Reorder", "NAVMOVE": "Navmove", "ALL": "All"}
NAME = {"xpath": "Replay: absolute XPath", "idxpath": "Replay: id-anchored XPath", "attr": "Replay: attribute locator",
        "rolename": "Replay: role + name", "similo": "Similo (geometry-free)", "lex_ax": "Lexical, AX names",
        "emb_mindact": "MiniLM, MindAct view", "emb_ax": "MiniLM, AX", "llm_rawdom": "LLM, raw DOM",
        "llm_mindact": "LLM, MindAct view", "llm_ax": "LLM, AX"}
M, MD, R = {}, [], {}          # macros, markdown lines, json result


def macro(name, val):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    assert name not in M, "duplicate macro " + name
    M[name] = val


def table(title, head, rows, note=None):
    MD.append("\n### " + title + "\n")
    MD.append("| " + " | ".join(head) + " |"); MD.append("|" + "---|" * len(head))
    MD.extend("| " + " | ".join(str(c) for c in r) + " |" for r in rows)
    if note: MD.append("\n" + note)


pc = lambda x, d=1: "%.*f" % (d, 100 * x)
G, GL, F, O = S["grounders"], S2["grounders"], S["frontier_accuracy"], S["operators"]

# ---------------- T01: denominators of every Table 1 cell
t1, rows = {}, []
for g in D.ROWS:
    fr, a, al = F[g], G[g]["BASE"], G[g]["ALL"]
    assert fr["n"] == 1100 and a["n"] == 546 and al["n"] == 546
    fden = round(fr["n"] * fr["acc_clean"]); fbrk = round(fr["break_rate"] * fden)
    assert abs(fden - fr["n"] * fr["acc_clean"]) < 1e-6 and abs(fbrk - fr["break_rate"] * fden) < 1e-6
    cden = round(al["n"] * al["base_acc_same_items"]); cbrk = round(al["break_rate"][0] * cden)
    assert abs(cden - al["n"] * al["base_acc_same_items"]) < 1e-6 and abs(cbrk - al["break_rate"][0] * cden) < 1e-6
    lf = ("n/a", "n/a") if g in ("xpath", "idxpath", "attr", "rolename", "similo") else (GL[g]["BASE"]["n"], GL[g]["ALL"]["n"])
    t1[g] = {"clean_n": a["n"], "frontier_pairs": fr["n"], "frontier_correct_before": fden, "frontier_breaks": fbrk,
             "composed_n": al["n"], "composed_correct_before": cden, "composed_breaks": cbrk, "lf_clean_n": lf[0], "lf_all_n": lf[1]}
    macro("tabFrDen" + TAG[g], fden); macro("tabFrBrk" + TAG[g], fbrk)
    macro("tabCoDen" + TAG[g], cden); macro("tabCoBrk" + TAG[g], cbrk)
    rows.append([NAME[g], a["n"], fr["n"], fden, fbrk, al["n"], cden, cbrk, lf[0], lf[1]])
fd = [t1[g]["frontier_correct_before"] for g in D.ROWS]; cd = [t1[g]["composed_correct_before"] for g in D.ROWS]
macro("tabFrDenMin", min(fd)); macro("tabFrDenMax", max(fd)); macro("tabCoDenMin", min(cd)); macro("tabCoDenMax", max(cd))
single = sum(O[o]["ax_preserved_n"] for o in D.FRONTIER_OPS)
assert single == S["prop1"]["llm_ax"]["n_preserved"] == 1100
macro("tabFrontierComposedN", O["ALL"]["ax_preserved_n"])                        # 12
macro("tabFrontierPlusComposedN", single + O["ALL"]["ax_preserved_n"])            # 1112 = uncached re-issue n
assert single + O["ALL"]["ax_preserved_n"] == json.loads((RES / "frontier_extras_q7.json").read_text())["uncached"]["n"]
R["T01"] = {"rows": t1, "lf_steps": S2["n_llm_steps"], "lf_relabel_applicable": GL["llm_ax"]["RELABEL"]["n"],
            "relabel_applicable": O["RELABEL"]["applicable"]}
table("T01 Table 1 denominators (all counts are of the 546 sampled steps or of step-variant pairs, not of the field)",
      ["row", "Clean n (steps)", "Frontier pairs (Break and dAcc)", "Frontier correct before (Break denominator)", "Frontier breaks",
       "Composed n (steps)", "Composed correct before (Break denominator)", "Composed breaks", "Label-free Clean n", "Label-free All n"],
      rows, "Frontier pairs = single-operator variants whose AX signature equals the clean page's, pooled over Attr, Wrap, Relabel, "
      "Reorder, NavMove (546+518+20+16+0 = 1100). The 12 composed (All) variants that also preserve AX are not in the 1100 "
      "(analyze_m2w.py pools OPS[:-1]); with them the uncached re-issue covers 1112 prompts. Label-free columns use the 535 of 546 "
      "steps that have a label-free sentence; Relabel applies to 369 of 546 steps (label-quoting) and to %d of 535 (label-free). "
      "Break = wrong after / correct before; its CI in Table 1 is the task-cluster bootstrap stored in the summary." % GL["llm_ax"]["RELABEL"]["n"])

# ---------------- T10: composition of the frontier by operator, from the summary
comp, rows = {}, []
for op in D.FRONTIER_OPS + ["ALL"]:
    o = O[op]; kept = o["ax_preserved_n"]
    comp[op] = {"applicable": o["applicable"], "not_applied": S["n_steps"] - o["applicable"], "ax_kept": kept,
                "share_of_1100": kept / 1100 if op != "ALL" else None, "ax_kept_rate_of_applicable": o["ax_preserved"][0],
                "ax_kept_rate_ci": o["ax_preserved"][1:], "ax_kept_ignoring_markers": o["ax_preserved_ignoring_markers"]}
    macro("fopApplicable" + OPT[op], o["applicable"]); macro("fopNotApplied" + OPT[op], S["n_steps"] - o["applicable"])
    macro("fopKept" + OPT[op], kept)
    if op != "ALL": macro("fopShare" + OPT[op], pc(kept / 1100))
    rows.append([op.title(), o["applicable"], S["n_steps"] - o["applicable"], kept,
                 pc(kept / 1100) if op != "ALL" else "(composed, outside the 1100)",
                 "%s [%s, %s]" % (pc(o["ax_preserved"][0]), pc(o["ax_preserved"][1]), pc(o["ax_preserved"][2])),
                 "yes" if abs(o["ax_preserved_ignoring_markers"] - o["ax_preserved"][0]) < 1e-12 else "no"])
aw = comp["ATTR"]["ax_kept"] + comp["WRAP"]["ax_kept"]
macro("fopAttrWrapKept", aw); macro("fopAttrWrapShare", pc(aw / 1100)); macro("fopRelabelReorderKept", comp["RELABEL"]["ax_kept"] + comp["REORDER"]["ax_kept"])
R["T10_composition"] = comp
table("T10a Frontier composition by operator (546 sampled steps, 73 tasks, 40 websites)",
      ["operator", "applied (of 546)", "no-op, not applied", "AX kept (in frontier)", "share of the 1100", "AX kept / applied [95% CI]", "same when hidden markers ignored"],
      rows, "Attr + Wrap = %d of 1100 (%s%%). Relabel and Reorder together = %d; NavMove = 0. Applied-but-AX-changed = applied - kept. "
      "A no-op (operator did not apply) is the identity and is not in any denominator." % (aw, pc(aw / 1100), comp["RELABEL"]["ax_kept"] + comp["REORDER"]["ax_kept"]))

# ---------------- T10: selection changes and breaks inside the frontier, per grounder and operator (summary + local data)
vio, rows = {}, []
for g in D.ROWS:
    vio[g] = {}
    for op in D.FRONTIER_OPS + ["ALL"]:
        t = G[g].get(op)
        vio[g][op] = {"ax_kept": t["n_ax_preserved"], "selection_changes": t["violations_ax_preserved"]} if t else None
    rows.append([NAME[g]] + ["%d/%d" % (vio[g][o]["selection_changes"], vio[g][o]["ax_kept"]) if vio[g][o] and vio[g][o]["ax_kept"] else "-" for o in D.FRONTIER_OPS + ["ALL"]])
table("T10b Selection changes inside the frontier, by grounder and operator (from the summary; changes / AX-kept pairs)",
      ["row"] + [o.title() for o in D.FRONTIER_OPS] + ["All (composed)"], rows)
R["T10_selection_changes"] = vio

BR = D.operator_break()
rows = []
for g in D.ROWS:
    for op in D.FRONTIER_OPS + ["ALL"]:
        c = BR[g][op]
        assert c["selection_changes"] == (vio[g][op]["selection_changes"] if vio[g][op] else 0), (g, op)
        macro("fopDen%s%s" % (TAG[g], OPT[op]), c["correct_before"]); macro("fopBrk%s%s" % (TAG[g], OPT[op]), c["breaks"])
    pooled_den = sum(BR[g][o]["correct_before"] for o in D.FRONTIER_OPS); pooled_brk = sum(BR[g][o]["breaks"] for o in D.FRONTIER_OPS)
    assert pooled_den == t1[g]["frontier_correct_before"] and pooled_brk == t1[g]["frontier_breaks"], g
    cell = lambda c: "-" if not c["pairs"] else ("%d/%d" % (c["breaks"], c["correct_before"]) + (
        " (%s%%)" % pc(c["breaks"] / c["correct_before"], 0) if c["correct_before"] else ""))
    rows.append([NAME[g]] + [cell(BR[g][o]) for o in D.FRONTIER_OPS + ["ALL"]] + ["%d/%d" % (pooled_brk, pooled_den)])
R["T10_breaks"] = BR
table("T10c Breaks inside the frontier, by grounder and operator (wrong after / correct before; local data, counts only)",
      ["row"] + [o.title() for o in D.FRONTIER_OPS] + ["All (12 composed)", "Pooled over the five single operators"], rows,
      "Pooled column equals the Table 1 Break numerator and denominator (asserted). Task-cluster bootstrap intervals (2000 draws, seed 7) "
      "for each cell are in a1_numbers.json under T10_breaks (break_rate_ci). Cells with few pairs "
      "(Relabel 20, Reorder 16, composed 12) rest on very few tasks; do not read them as rates for the field.")

# ---------------- T03: Inside column for Table 2 (D6 a: score and hits only, no interval)
ins, al_, out = SEM["groups"]["inside"], SEM["groups"]["all"], SEM["groups"]["outside"]
nops = SEM["groups"]["all_without_zero_controls"]
macro("RescoreInsideN", ins["n"])
rows = []
for p in ["A", "B", "B2", "C", "D"]:
    t = p.replace("2", "Two")
    assert abs(ins["accuracy"][p] - ins["hits"][p] / ins["n"]) < 1e-12
    macro("RescoreInsideHits" + t, ins["hits"][p]); macro("RescoreInsideAcc" + t, pc(ins["accuracy"][p]))
    rows.append([p, "%s (%d/%d)" % (pc(ins["accuracy"][p]), ins["hits"][p], ins["n"]), ins["rank"][p],
                 "%s (%d/%d)" % (pc(al_["accuracy"][p]), al_["hits"][p], al_["n"]), "%s (%d/%d)" % (pc(out["accuracy"][p]), out["hits"][p], out["n"]),
                 al_["hits"][p] - nops["hits"][p]])
assert all(ins["hits"][p] + out["hits"][p] == al_["hits"][p] for p in al_["hits"]) and ins["n"] + out["n"] == al_["n"]
R["T03"] = {"inside": ins, "all": al_, "outside": out, "hits_in_the_two_zero_controls": {p: al_["hits"][p] - nops["hits"][p] for p in al_["hits"]}}
table("T03 Table 2 Inside column (semantic_rescoring.json groups.inside; no interval, D6 a)",
      ["policy", "Inside (10): % (hits)", "Inside rank (competition)", "All (32)", "Retained (22)", "hits in the 2 class-level-zero controls"], rows,
      "Inside + Retained hits equal All hits for every policy (asserted). RESCORE.md says dropping the two class-level-zero controls gives 8/30 "
      "inside, so both controls are inside; every policy hit both (All minus all_without_zero_controls = 2 for every policy), "
      "so on the 8 non-control inside scenarios the hits are A 1, B 2, B2 8, C 8, D 8. This last line is derived, not stored as such.")

# ---------------- T11: ReproBreak entry and exclusion counts
cases, targets, routes = VAL["cases"], VAL["targets"], VAL["routes"]
reason = collections.Counter(c["reason"] for c in cases)
assert reason["validated_initial_locator_break"] == VAL["eligible_mined_cases"] == 82 and sum(reason.values()) == VAL["case_count"] == 210
pairs = sorted(INV["pairs"], key=lambda p: -p["n"]); by_repo = collections.defaultdict(list)
for p in INV["pairs"]: by_repo[p["repository"]].append(p["n"])
assert pairs[0]["n"] == 210 and sum(p["n"] for p in pairs) == INV["released_break_rows"] == 449
SC = D.screen_reasons()
assert SC["failed_screen_total"] == reason["failed_initial_screen"] == 120 and SC["compatible_cases"] == 82
route_rows, per_route = [], collections.defaultdict(collections.Counter)
for c in cases: per_route[c["route"]][c["reason"]] += 1
tcount = collections.Counter(t["route"] for t in targets); rinfo = {r["route"]: r for r in routes}
for r in sorted(per_route):
    pr = per_route[r]; ri = rinfo.get(r)
    route_rows.append([r, sum(pr.values()), pr["capture_failed"], pr["failed_initial_screen"], pr["validated_initial_locator_break"], tcount.get(r, 0),
                       "capture failed" if ri is None else ("yes" if ri["pointed_ax_equal"] else "no")])
macro("rbRepos", len(INV["repositories"])); macro("rbPairs", INV["release_pairs"])
macro("rbPairOneShare", pc(210 / 449)); macro("rbPairOneRoutes", len(per_route)); macro("rbPairOneRoutesCaptured", len(per_route) - 1)
macro("rbPairNext", pairs[1]["n"]); macro("rbPairTwoCases", MENU["n_pair_mined_cases"])
macro("rbCaptureFailedCases", reason["capture_failed"]); macro("rbCaptureFailedPages", SC["page_captures"]["error"])
macro("rbCapturedPages", SC["page_captures"]["ok"]); macro("rbScreenedCases", VAL["case_count"] - reason["capture_failed"])
macro("rbScreenFailCases", reason["failed_initial_screen"])
for k, v in sorted(SC["failed_screen_first_reason"].items()):
    macro("rbFail" + "".join(w.capitalize() for w in k.split("_")), v)
R["T11"] = {"released": {"cases": INV["released_break_rows"], "repositories": INV["repositories"], "pairs": INV["release_pairs"]},
            "pair1": {"cases": 210, "share_of_released": 210 / 449, "routes": len(per_route), "next_largest_pair_cases": pairs[1]["n"], "next_largest_pair_repo": pairs[1]["repository"]},
            "pair2": {"cases": MENU["n_pair_mined_cases"], "source_case_ids": MENU["source_case_ids"], "repo_pair_sizes_sorted": sorted(by_repo["ghiscoding/angular-slickgrid"], reverse=True)},
            "reasons": dict(reason), "unique_targets": VAL["unique_targets"], "eligible_routes": VAL["eligible_routes"],
            "targets_inside_frontier": VAL["unique_targets_inside_frontier"], "screen": SC, "routes": route_rows}
table("T11a ReproBreak entry funnel (counts of released cases)",
      ["stage", "n", "note"],
      [["released break cases", 449, "4 repositories: " + ", ".join("%s %d" % kv for kv in INV["repositories"].items()) + "; %d commit pairs" % INV["release_pairs"]],
       ["pair 1 (all cases of one commit pair)", 210, "%s%% of 449; largest of the 56 pairs (next largest %d, in %s); %d routes" % (pc(210 / 449), pairs[1]["n"], pairs[1]["repository"], len(per_route))],
       ["capture failed (both GraphQL-route page versions never loaded rows)", reason["capture_failed"], "%d page captures failed, %d succeeded" % (SC["page_captures"]["error"], SC["page_captures"]["ok"])],
       ["screened", 202, "initial-state candidate screen of capture_reprobreak.py (target unique and visible in both versions; tag, text, column, row top equal)"],
       ["failed initial screen", 120, "excluded; reasons below"],
       ["passed screen and validate_reprobreak.py", 82, "old and new unique visible match, equal identity, old selector fails on new release; no later exclusion (identity_mismatch, frozen_replay_mismatch, no_initial_locator_break, frozen_target_not_visible all 0)"],
       ["unique targets after dedup (route, old mark, new mark)", VAL["unique_targets"], "on %d routes; all %d inside the pointed-AX frontier" % (VAL["eligible_routes"], VAL["unique_targets_inside_frontier"])],
       ["pair 2 (menu probe)", MENU["n_pair_mined_cases"], "next largest pair in the same repository; first two cases in source order, IDs %s; two targets, outside the frontier" % ", ".join(map(str, MENU["source_case_ids"]))]])
table("T11b Why 120 screened cases were excluded (first failing check, in the order old target, new target, tag, text, column, row top)",
      ["reason", "cases (first failing check)", "cases (any check, overlapping)"],
      [[k, v, SC["failed_screen_any_reason"].get(k, 0)] for k, v in sorted(SC["failed_screen_first_reason"].items(), key=lambda kv: -kv[1])] +
      [[k + " (never first)", 0, v] for k, v in sorted(SC["failed_screen_any_reason"].items()) if k not in SC["failed_screen_first_reason"]],
      "locator_not_resolved = the old or new locator raised an exception while being parsed or located (reason text not stored here). "
      "no_match / several_matches = selector matched 0 or more than 1 element. The saved result file stores only the label failed_initial_screen; "
      "this split was recomputed from the local snapshot records and equals the stored 120 (asserted, same case ids).")
table("T11c Routes of pair 1", ["route", "cases", "capture failed", "failed screen", "eligible", "unique targets", "pointed AX equal (old vs new, route level)"], route_rows)

# ---------------- write
inputs = {n: sha(RES / n) for n in FILES}
inputs["frontier_extras_q7.json"] = sha(RES / "frontier_extras_q7.json")
inputs["data/m2w_views (546 files, not hashed)"] = None
existing = set(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}", "".join(p.read_text(encoding="utf-8") for p in MS.glob("*.tex") if p.name != "revision-numbers.tex")))
clash = sorted(existing & set(M)); assert not clash, "macro name already in manuscript: %s" % clash
tex = ["% Generated by artifact/code/revision_a1_numbers.py (run from artifact/). Used macros are copied to manuscript/revision-numbers.tex by make_revision_numbers.py.",
       "% Numbers are of the 546 sampled Mind2Web steps, the 449 released ReproBreak cases and the 32 designed scenarios, not of the field."]
tex += ["\\newcommand{\\%s}{%s}" % kv for kv in M.items()]
(HERE / "a1-numbers.tex").write_text("\n".join(tex) + "\n", encoding="utf-8", newline="\n")
(HERE / "a1_numbers.json").write_text(json.dumps({"inputs_sha256": inputs, "macros": M, "results": R}, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
(HERE / "a1_tables.md").write_text("\n".join(MD) + "\n", encoding="utf-8", newline="\n")
print("macros:", len(M), " tables:", sum(l.startswith("### ") for l in MD), " inputs:", len(inputs))
