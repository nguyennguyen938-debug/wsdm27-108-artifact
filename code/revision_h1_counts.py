"""H1: counts for review items 1, 4 and 6 of the 05/11/2026 revision table. No LLM, no GPU, no network, no browser.
Run (from artifact/):  python code/revision_h1_counts.py
Optional args: ART_ROOT (inputs, default: parent of this script's folder) and OUT_DIR (default ART_ROOT/results/revision).
Writes h1_counts.json (aggregates only) and h1-numbers.tex (copied into manuscript/revision-numbers.tex by
make_revision_numbers.py). All counts are of the 43 released ReproBreak targets, the 546 sampled Mind2Web steps
and the two reader runs on them, not of the field. Restricted per-row inputs are read locally; only counts leave.

A. Role+name replay, transitions on the 43 initial release targets. The replayed locator is the (role, normalised
   accessible name) of the AX candidate that reaches the old target (views.rolename_replay: first old candidate, in
   document order, whose mark reaches the old target under views.hit). It is a locator RECORDED ON THE OLD ELEMENT and
   replayed, not a choice made from the tree address. Tie-break on the page it is replayed on: the first AX candidate in
   document order with equal role and equal normalised name; no match gives None. States: before = the locator replayed
   on the OLD page; after = replayed on the NEW page (the saved number in reprobreak_initial_baselines.json).
   Exact: chosen mark equals the target mark. Action: views.hit oracle. Cells: correct/wrong before x correct/wrong after.
B. Gold absent from the AX candidates: ReproBreak targets (in the pruned AX view at all, and reachable by some AX
   candidate under views.hit) and Mind2Web steps (candidate that reaches gold in BASE, in frontier pairs, in composed).
C. Table 1 run (_q7, numeric choice labels) versus the matched reader run (CUDA, letters A to O), MiniLM shortlists:
   whether the shortlists differ and how many picks differ on equal shortlists.
D. Same-seed scenario pairs of the Semantic Escalation Bench Phase 2A suite (the evidence for "A and B depend on inputs
   outside the checked trees"). Reference = the class-drift level-0 scenario of a seed (byte-identical to the unperturbed
   page); counterpart = a level 1..4 scenario of the same seed. All 10 F1 scenarios are 'inside' (reference-state AX tree,
   with markers, equal between clean and drift at the three checkpoints; semantic-rescoring/membership.json), so a
   counterpart keeps the pointed trees of its reference. Pair outcome: policy passes the reference and fails the
   counterpart. Published outcomes only (5 sweeps per scenario and policy, all identical); no agent is run here.
"""
import collections, gzip, hashlib, json, math, re, sys, types
from pathlib import Path

ART = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
HERE = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ART / "results/revision"
sys.path.insert(0, str(ART / "code"))
try:
    import rapidfuzz.distance.Levenshtein  # noqa: F401
except ImportError:                          # only Levenshtein-based Similo scoring needs it, not hit() or role+name
    for n in ("rapidfuzz", "rapidfuzz.distance", "rapidfuzz.distance.Levenshtein"):
        sys.modules[n] = types.ModuleType(n)
    sys.modules["rapidfuzz.distance.Levenshtein"].distance = None
import pages, views

RES = ART / "results"
OUT = ART / "data/external/reprobreak_snapshots/initial-state-v2"
OPS = ("ATTR", "WRAP", "RELABEL", "REORDER", "NAVMOVE")
M, R = {}, {}


def macro(name, val):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    assert name not in M, name
    M[name] = val


sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
BASE_P = RES / "reprobreak_initial_baselines.json"
base = json.loads(BASE_P.read_text(encoding="utf-8"))
rows = base["rows"]
assert len(rows) == 43 == base["n_unique_targets"]

# ---- A and B (ReproBreak part) ----
by_route = collections.defaultdict(list)
for r in rows:
    by_route[r["route"]].append(r)
cells = {k: collections.Counter() for k in ("exact", "action")}
causes, ties_old, ties_new, mism = collections.Counter(), 0, 0, 0
in_view = reach = 0
for route, rs in sorted(by_route.items()):
    rec = json.load(gzip.open(OUT / (route.lstrip("/") + ".json.gz"), "rt", encoding="utf-8"))
    roots, axc, marks = {}, {}, {}
    for v in ("old", "new"):
        roots[v] = pages.parse(gzip.open(OUT / rec["versions"][v]["file"], "rt", encoding="utf-8").read())
        axc[v] = views.ax_candidates(rec["versions"][v]["frozen_ax"])
        marks[v] = {n["mark"] for n in rec["versions"][v]["frozen_ax"] if n["mark"]}
    for r in rs:
        om, nm = r["old_mark"], r["new_mark"]
        in_view += om in marks["old"]
        old_hits = {e["mark"] for e in axc["old"] if views.hit(roots["old"], e["mark"], [om])}
        reach += bool(old_hits)
        tgt = next((c for c in axc["old"] if c["mark"] in old_hits), None)
        key = (tgt["role"], views._nm(tgt["name"])) if tgt else None
        same = lambda cs: [c for c in cs if c["role"] == key[0] and views._nm(c["name"]) == key[1]]
        n_old, n_new = (len(same(axc["old"])), len(same(axc["new"]))) if key else (0, 0)
        ties_old += n_old > 1
        ties_new += n_new > 1
        m_old = views.rolename_replay(axc["old"], old_hits, axc["old"])
        m_new = views.rolename_replay(axc["old"], old_hits, axc["new"])
        res = {}
        for kind in ("exact", "action"):
            b = (m_old == om) if kind == "exact" else views.hit(roots["old"], m_old, [om])
            a = (m_new == nm) if kind == "exact" else views.hit(roots["new"], m_new, [nm])
            cells[kind][(bool(b), bool(a))] += 1
            res[kind] = (bool(b), bool(a))
        saved = r["models"]["ax_rolename"]
        mism += (m_new != saved["mark"]) + (res["exact"][1] != saved["exact_hit"]) + (res["action"][1] != saved["action_hit"])
        # cause of "not exact-correct after" (it is wrong before as well in every case, see the 0 cells)
        if key is None:
            causes["no_old_ax_candidate"] += 1
        elif res["exact"][1]:
            causes["exact"] += 1
        elif not res["action"][1]:
            causes["shared_role_name_first_match_wrong"] += 1
        else:
            causes["action_equivalent_not_exact"] += 1
assert mism == 0, "recomputed new-page replay differs from reprobreak_initial_baselines.json"
bf = base["before_frontier_filter"]["ax_rolename"]
NAME = {(True, True): "CorrectCorrect", (True, False): "CorrectWrong", (False, True): "WrongCorrect", (False, False): "WrongWrong"}
R["rolename_transitions"] = {k: {NAME[s]: c[s] for s in NAME} for k, c in cells.items()}
for k, p in (("exact", "Exact"), ("action", "Action")):
    c = R["rolename_transitions"][k]
    assert sum(c.values()) == 43 and c["CorrectCorrect"] + c["WrongCorrect"] == (bf["exact_hits"] if k == "exact" else bf["action_hits"]), k
    for n, v in c.items():
        macro("rn" + p + n, v)
macro("rnOldTies", ties_old); macro("rnNewTies", ties_new)
macro("rnCauseNoNode", causes["no_old_ax_candidate"]); macro("rnCauseShared", causes["shared_role_name_first_match_wrong"])
macro("rnCauseEquiv", causes["action_equivalent_not_exact"])
R["rolename_wrong_after_causes"] = dict(causes)
R["rolename_ties"] = {"role_name_shared_on_old_page": ties_old, "role_name_shared_on_new_page": ties_new}
macro("goldRbInView", in_view); macro("goldRbReach", reach); macro("goldRbTargets", 43)
R["gold_reprobreak"] = {"targets": 43, "old_target_node_in_pruned_ax_view": in_view, "reached_by_some_ax_candidate": reach,
                        "frontier_flag_true": sum(r["frontier"] for r in rows)}

# ---- B (Mind2Web part): local views, counts only ----
c = collections.Counter()
for p in sorted((ART / "data/m2w_views").glob("*.json.gz")):
    rec = json.loads(gzip.decompress(p.read_bytes()))
    b0 = rec["variants"]["BASE"]
    absent = not any(x["hit"] for x in b0["ax"])
    c["steps"] += 1; c["base_absent"] += absent
    for op in OPS:
        v = rec["variants"].get(op)
        if v is None or not v.get("applied", {}).get(op) or v["ax_sig"] != b0["ax_sig"]:
            continue
        c["frontier_pairs"] += 1; c["frontier_absent"] += absent
    al = rec["variants"].get("ALL")
    if al and any(al.get("applied", {}).values()) and al["ax_sig"] == b0["ax_sig"]:
        c["composed_inside"] += 1; c["composed_absent"] += absent
assert c["steps"] == 546
macro("goldMwSteps", c["steps"]); macro("goldMwAbsent", c["base_absent"])
macro("goldMwFrontierPairs", c["frontier_pairs"]); macro("goldMwFrontierAbsent", c["frontier_absent"])
macro("goldMwComposedInside", c["composed_inside"]); macro("goldMwComposedAbsent", c["composed_absent"])
R["gold_mind2web"] = dict(c)

# ---- C: Table 1 run (_q7) versus the matched CUDA reader run, same MiniLM shortlists ----
q7 = {}
for line in (RES / "m2w_llm_ground_q7.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(line)
    q7[(r["sid"], r["op"])] = r["g"]
jobs = {}
for line in (RES / "reader_retrieval_jobs.jsonl").read_text(encoding="utf-8").splitlines():
    j = json.loads(line)
    jobs[j["key"]] = [x["mark"] for x in j["shortlist"]]
new = {}
for line in (RES / "reader_retrieval_control_cuda.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(line)
    new[r["key"]] = r
VN = {"ax": "Ax", "mindact": "Ma", "rawdom": "Raw"}
cc = collections.Counter()
for (sid, op), g in sorted(q7.items()):
    for view in VN:
        key = "|".join([sid, op, view, "minilm"])
        qg, ng = g[view], new[key]
        for sc in (("All",) if op != "BASE" else ("All", "Base")):
            k = lambda s: (view, sc, s)
            cc[k("n")] += 1
            cc[k("histHit")] += bool(qg["hit"]); cc[k("newHit")] += bool(ng["hit"])
            cc[k("histOnly")] += bool(qg["hit"]) and not ng["hit"]; cc[k("newOnly")] += bool(ng["hit"]) and not qg["hit"]
            cc[k("topkSame")] += bool(qg["gold_in_topk"]) == bool(ng["gold_in_topk"])
            cc[k("markSame")] += qg["mark"] == ng["mark"]
            if view == "ax":
                eq = [x["mark"] for x in qg["shortlist"]] == jobs[key]
                cc[k("shortlistSame")] += eq
                cc[k("pickSameOnSameShortlist")] += eq and qg["mark"] == ng["mark"]
KEEP = {(v, "Base", s) for v in VN for s in ("n", "histHit", "newHit")} | {("rawdom", "Base", "histOnly"), ("rawdom", "Base", "newOnly"),
        ("ax", "All", "n"), ("ax", "All", "shortlistSame"), ("ax", "All", "pickSameOnSameShortlist")} | {(v, "All", "topkSame") for v in VN}
for (view, sc, s), v in sorted(cc.items()):
    if (view, sc, s) in KEEP:     # the full table of counts stays in h1_counts.json
        macro("run%s%s%s" % (VN[view], sc, s[0].upper() + s[1:]), v)
R["run_comparison"] = {"%s|%s|%s" % k: v for k, v in sorted(cc.items())}
assert cc[("rawdom", "Base", "n")] == 546 and cc[("ax", "All", "n")] == 3339


def mcnemar_p(a, b):   # two-sided exact binomial on discordant pairs, p = 0.5
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


for view in VN:
    a, b = cc[(view, "Base", "newOnly")], cc[(view, "Base", "histOnly")]
    R["run_comparison"]["%s|Base|mcnemar_exact_p" % view] = mcnemar_p(a, b)

# ---- D: same-seed scenario pairs (Semantic Escalation Bench Phase 2A), published outcomes only ----
SEB = ART / "data/external/semantic-escalation-bench"
SUITE = SEB / "data/phase2a/scenario-suite.json"
MEMB = ART / "data/external/semantic-rescoring/membership.json"
POL = ("A", "B", "B2", "C", "D")
suite = {x["id"]: x for x in json.loads(SUITE.read_text(encoding="utf-8"))["scenarios"]}
memb = {x["id"]: x["membership"] for x in json.loads(MEMB.read_text(encoding="utf-8"))["rows"]}
assert len(suite) == 32 and set(memb) == set(suite)
passes, run_files, tok = collections.defaultdict(list), [], collections.Counter()
for rp in sorted((SEB / "evidence/phase2a/runs").glob("*/results.json")):
    pol = rp.parent.name.split("-")[-1]
    run_files.append(rp)
    for t in json.loads(rp.read_text(encoding="utf-8"))["trials"]:
        passes[t["scenarioId"], pol].append(t["outcome"] == "pass")
        if pol in ("A", "B"):                     # A records tokens: null; B records tokens.llmCalls
            k = t["tokens"]
            tok[pol + "_trials"] += 1
            tok[pol + "_tokens_null"] += k is None
            tok[pol + "_llmCalls_total"] += 0 if k is None else k["llmCalls"] + k["inputTokens"] + k["outputTokens"]
assert len(run_files) == 25 and len(passes) == 160 and all(len(v) == 5 and len(set(v)) == 1 for v in passes.values())
hits = lambda sid, pol: sum(passes[sid, pol])     # passed sweeps out of 5 (0 or 5)
by_seed = collections.defaultdict(list)
for sid, x in suite.items():
    by_seed[x["seed"]].append(sid)
ref_of = {}                                       # seed -> class-drift level-0 scenario
for sid, x in suite.items():
    if x["params"].get("classDriftLevel") == 0 and not x["chaos"]:
        assert x["seed"] not in ref_of and memb[sid] == "inside"
        ref_of[x["seed"]] = sid
pairs = []
for seed, rid in sorted(ref_of.items()):
    for sid in sorted(by_seed[seed]):
        x = suite[sid]
        if sid != rid and not x["chaos"] and set(x["params"]) == {"classDriftLevel"}:
            assert memb[sid] == "inside" and memb[rid] == "inside"
            pairs.append({"seed": seed, "reference": rid, "counterpart": sid, "class_drift_level": x["params"]["classDriftLevel"],
                          "hits_of_5": {p: {"reference": hits(rid, p), "counterpart": hits(sid, p)} for p in POL}})
assert len(pairs) == 8 == len(ref_of) * 4 and tok["A_trials"] == tok["B_trials"] == 160
assert tok["A_tokens_null"] == 160 and tok["B_llmCalls_total"] == 0 == tok["A_llmCalls_total"]
okpair = lambda q, p: q["hits_of_5"][p]["reference"] == 5 and q["hits_of_5"][p]["counterpart"] == 0
pc = {p: sum(okpair(q, p) for q in pairs) for p in POL}
both = sum(okpair(q, "A") and okpair(q, "B") for q in pairs)
ex = next(q for q in pairs if q["seed"] == 2209 and q["class_drift_level"] == 2)
assert ex["reference"] == "f1-class-l0-a" and ex["counterpart"] == "f1-class-l2-a"
R["scenario_pairs"] = {
    "definition": "same seed; reference = classDriftLevel 0; counterpart = classDriftLevel 1..4 (renames a nested seeded share of class and id tokens, level 4 removes all ids); both 'inside' by reference-state pointed AX equality",
    "pairs": pairs, "pairs_n": len(pairs), "seeds": sorted(ref_of),
    "policy_passes_reference_and_fails_counterpart": pc, "A_and_B_both": both,
    "policies_passing_every_reference": [p for p in POL if all(q["hits_of_5"][p]["reference"] == 5 for q in pairs)],
    "A_B_recorded_model_use": dict(tok),
    "seed_groups": {str(k): [{"id": i, "membership": memb[i], "hits_of_5": {p: hits(i, p) for p in ("A", "B")}} for i in v]
                    for k, v in sorted(by_seed.items()) if len(v) > 1}}
for k, v in (("pairN", len(pairs)), ("pairSeeds", len(ref_of)), ("pairAFail", pc["A"]), ("pairBFail", pc["B"]), ("pairBothFail", both),
             ("pairExSeed", ex["seed"]), ("pairExSweeps", 5),
             ("pairExCleanA", ex["hits_of_5"]["A"]["reference"]), ("pairExCleanB", ex["hits_of_5"]["B"]["reference"]),
             ("pairExDriftA", ex["hits_of_5"]["A"]["counterpart"]), ("pairExDriftB", ex["hits_of_5"]["B"]["counterpart"])):
    macro(k, v)

HERE.mkdir(parents=True, exist_ok=True)
dig = hashlib.sha256()
for rp in run_files:
    dig.update(sha(rp).encode())
out = {"protocol": "h1-counts-v1", "inputs_sha256": {p.name: sha(p) for p in (
    BASE_P, RES / "m2w_llm_ground_q7.jsonl", RES / "reader_retrieval_jobs.jsonl", RES / "reader_retrieval_control_cuda.jsonl",
    SUITE, MEMB)},
    "inputs_digest": {"semantic-escalation-bench/evidence/phase2a/runs/*/results.json (25 files, sorted; sha256 of the concatenated per-file sha256)": dig.hexdigest()},
    "macros": M, "results": R}
(HERE / "h1_counts.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
(HERE / "h1-numbers.tex").write_text(
    "% Generated by artifact/code/revision_h1_counts.py (run from artifact/). Copied to manuscript/revision-numbers.tex by make_revision_numbers.py.\n"
    "% Counts of the 43 released ReproBreak targets and the 546 sampled Mind2Web steps, not of the field.\n"
    + "".join("\\newcommand{\\%s}{%d}\n" % kv for kv in M.items()), encoding="utf-8", newline="\n")
print(json.dumps(R, indent=1))
