"""A1 helpers that read the local restricted data (artifact/data/), aggregate counts only.
Nothing here prints or stores page text. Read-only on the repository: run with python -B.
Used by revision_a1_numbers.py (D3 a: Analyst may read artifact/data/ on this machine, exports totals only)."""
import collections, gzip, json, os, random, sys, types
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]   # repository root (artifact/code/ -> ../..)
ART = REPO / "artifact"
FRONTIER_OPS = ["ATTR", "WRAP", "RELABEL", "REORDER", "NAVMOVE"]   # OPS[:-1] of operators.OPS; ALL is the composed variant
ROWS = ["xpath", "idxpath", "attr", "rolename", "similo", "lex_ax", "emb_mindact", "emb_ax",
        "llm_rawdom", "llm_mindact", "llm_ax"]                      # the 11 rows of Table 1, same order as make_tables.ROWS


def load_m2w():
    """artifact/code/analyze_m2w.load(), unchanged (needs RapidFuzz from requirements.txt, imported by views.py)."""
    sys.argv = ["analyze_m2w.py", "_q7"]
    sys.path.insert(0, str(ART / "code"))
    import analyze_m2w as A
    return A.load()


def boot_ratio(cell_by_task, B=2000, seed=7):
    """task-cluster bootstrap 95% interval of sum(num)/sum(den); cell_by_task: task -> [num, den]"""
    tasks = [t for t in cell_by_task if cell_by_task[t][1] > 0]
    if not tasks:
        return None
    rng = random.Random(seed)
    est = sum(cell_by_task[t][0] for t in tasks) / sum(cell_by_task[t][1] for t in tasks)
    bs = []
    for _ in range(B):
        s = [cell_by_task[t] for t in rng.choices(tasks, k=len(tasks))]
        d = sum(x[1] for x in s)
        if d:
            bs.append(sum(x[0] for x in s) / d)
    bs.sort()
    return [est, bs[int(0.025 * len(bs))], bs[int(0.975 * len(bs)) - 1]]


def operator_break():
    """Per (grounder, operator) inside the AX frontier: pairs, correct-before, breaks, selection changes.
    Frontier = applicable operator instance whose AX signature equals the clean page's (meta.ax_same)."""
    idx, rows, meta, _ = load_m2w()
    sids = sorted({s for s, _ in rows})
    out = {}
    for g in ROWS:
        out[g] = {}
        for op in FRONTIER_OPS + ["ALL"]:
            n = den = brk = chg = 0
            by_task = collections.defaultdict(lambda: [0, 0])
            tasks = set()
            for s in sids:
                m = meta[(s, op)]
                if not m["applicable"] or not m["ax_same"]:
                    continue
                x, y = rows.get((s, "BASE"), {}).get(g), rows.get((s, op), {}).get(g)
                if x is None or y is None:
                    continue
                n += 1; tasks.add(idx[s]["task_id"]); chg += (x["unit"] != y["unit"])
                if x["hit"]:
                    den += 1; b = int(not y["hit"]); brk += b
                    t = by_task[idx[s]["task_id"]]; t[0] += b; t[1] += 1
            out[g][op] = {"pairs": n, "tasks": len(tasks), "correct_before": den, "breaks": brk, "selection_changes": chg,
                          "break_rate_ci": boot_ratio(by_task) if den else None}
    return out


def screen_reasons():
    """ReproBreak pair 1, initial-state screen of capture_reprobreak.py, reason of each failed case.
    First failing check in the order old target, new target, tag, text, column, row_top; also non-exclusive tallies."""
    d = ART / "data/external/reprobreak_snapshots/initial-state-v2"
    first, any_, per_route, pages = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter), collections.Counter()
    failed_ids, compatible = set(), 0
    for p in sorted(d.glob("*.json.gz")):
        rec = json.load(gzip.open(p, "rt"))
        v = rec["versions"]
        for k, x in v.items():
            pages["error" if "error" in x else "ok"] += 1
        if any("error" in x for x in v.values()):
            continue
        for c in rec["cases"]:
            if c["initial_state_compatible"]:
                compatible += 1
                continue
            i = str(c["id"]); o, n = v["old"]["targets"].get(i, {}), v["new"]["targets"].get(i, {})
            reasons = []
            for side, t in (("old", o), ("new", n)):
                if not t.get("eligible"):
                    if t.get("reason") == "not_unique_in_initial_state":
                        reasons.append("%s_%s" % (side, "no_match" if t.get("count") == 0 else "several_matches"))
                    elif "reason" in t:
                        reasons.append("%s_locator_not_resolved" % side)
                    else:
                        reasons.append("%s_not_visible" % side)
            if o.get("eligible") and n.get("eligible"):
                for k in ("tag", "text", "column", "row_top"):
                    if o.get(k) != n.get(k):
                        reasons.append("differs_" + k)
            assert reasons, "failed screen without a reason: %s" % i
            first[reasons[0]] += 1; failed_ids.add(c["id"])
            per_route[rec["route"]][reasons[0]] += 1
            for r in set(reasons):
                any_[r] += 1
    return {"failed_screen_first_reason": dict(first), "failed_screen_any_reason": dict(any_),
            "failed_screen_total": len(failed_ids), "compatible_cases": compatible, "page_captures": dict(pages),
            "failed_ids": sorted(failed_ids)}
