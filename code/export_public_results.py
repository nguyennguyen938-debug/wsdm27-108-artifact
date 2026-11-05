"""Publish only the result files that carry numbers, ids and flags, never page text or model output.

Two kinds of public result file:

* COPIED   files in results/ that were audited field by field and are shipped byte for byte;
* GENERATED files written to results_public/ by `export`, built from an explicit field
  whitelist (a field that is not listed cannot reach the output) from the per-step Mind2Web
  outcome rows, which in their raw form also hold shortlist text and model replies.

`scan_file` is the backstop for both kinds: it rejects banned field names, any string that is
not an id, hash, number, short token or a known prose note, and anything that looks like a
local path, an e-mail address or an account name. The packaging gate calls it on every
public result file, so a new or edited file cannot ship unless it passes.

usage (authors' working copy, needs data/ and results/):  python code/export_public_results.py
"""
import gzip
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PUBLIC = ROOT / "results_public"

# --- class A: audited, shipped unchanged (path relative to artifact/) -------------------------
COPIED = (
    # Mind2Web synthetic drift: summaries, frontier extras, repair, task channel, label-free
    "results/m2w_summary.json", "results/m2w_summary_q7.json", "results/m2w_summary_q7_lf.json",
    "results/m2w_summary_q7_lf2.json", "results/m2w_summary_l8.json", "results/m2w_summary_llama.json",
    "results/m2w_summary_vllm.json", "results/table1_provenance.json",
    "results/frontier_extras_q7.json", "results/frontier_uncached_q7.jsonl", "results/fixedset_q7.jsonl",
    "results/composed_frontier_audit.json", "results/sim_bound.json", "results/similo_repro.json",
    "results/sentence_retention.json", "results/intent_quote_audit.json",
    "results/repair_prediction_q7.json", "results/repair_prediction_q7_lf.json",
    "results/repair_prediction_q7_lf2.json", "results/repair_summary_q7.json",
    "results/repair_summary_q7_lf.json", "results/repair_summary_q7_lf2.json",
    "results/task_channel_strata.json",
    "results/verify_ctx_m2w_q7.jsonl", "results/verify_ctx_m2w_q7_lf.jsonl",
    "results/verify_ctx_m2w_q7_lf2.jsonl",
    # input audits
    "results/input_audit.json", "results/input_audit_summary.json", "results/input_audit_rows.jsonl",
    "results/snapshot_resource_inventory.json",
    # retrieval, reader and verifier controls
    "results/cross_encoder_summary_lf2.json", "results/cross_encoder_summary_quoted.json",
    "results/cross_encoder_reconstruction.json", "results/cross_encoder_lf2_mps.jsonl",
    "results/cross_encoder_quoted_mps.jsonl", "results/reader_q32.json",
    "results/reader_retrieval_cuda_summary.json", "results/reader_retrieval_cuda_provenance.json",
    "results/reader_retrieval_provenance.json", "results/reader_retrieval_manifest.json",
    "results/reader_retrieval_preparation.json",
    "results/verifier_factorial_summary.json", "results/verifier_factorial_32b.jsonl",
    "results/verifier_factorial_7b.jsonl", "results/verifier_factorial_32b_provenance.json",
    "results/verifier_factorial_7b_provenance.json",
    # Table 2 (Semantic Escalation Bench) and release checks
    "results/semantic_rescoring.json", "results/semantic_uncertainty.json",
    "results/revision_controls_summary.json", "results/reprobreak_inventory.json",
    "results/reprobreak_capture_probe.json", "results/reprobreak_restoration_audit.json",
    "results/reprobreak_initial_baselines.json", "results/reprobreak_calibrated_rows.jsonl",
    "results/reprobreak_calibrated_summary.json", "results/reprobreak_calibrated_ax_diagnosis.json",
    "results/reprobreak_menu_prefix_geometry.json",
    # revision analyses
    "results/revision/a1-numbers.tex", "results/revision/a1_numbers.json", "results/revision/a1_tables.md",
    "results/revision/a2-numbers.tex", "results/revision/a2_inputs_sha256.json",
    "results/revision/a2_results.json", "results/revision/a2_tables.md",
    "results/revision/a3-numbers.tex", "results/revision/a3_numbers.json",
    "results/revision/a5-numbers.tex", "results/revision/a5_flips.json", "results/revision/a5_tables.md",
    "results/revision/h1-numbers.tex", "results/revision/h1_counts.json",
)

# --- class C: generated into results_public/ -------------------------------------------------
LLM_RUNS = ("q7", "q7_lf", "q7_lf2", "l8", "q32")
GENERATED = tuple("results_public/" + n for n in (
    "m2w_steps.jsonl", "m2w_flags.jsonl", "m2w_outcomes_replay.jsonl",
    "m2w_outcomes_embpick.jsonl", "m2w_outcomes_embpick_lf.jsonl", "m2w_outcomes_embpick_lf2.jsonl",
    *("m2w_outcomes_llm_%s.jsonl" % r for r in LLM_RUNS),
    "reader_retrieval_control_cuda.jsonl", "semantic_membership.json", "server_determinism_vllm.json",
    "forecast_record.json",
))
PUBLIC_RESULTS = COPIED + GENERATED

# Fields a generated row may carry (a row key outside this list is a bug the tests catch).
ROW_KEYS = {
    "m2w_steps.jsonl": {"sid", "task_id", "website", "domain", "step", "n_steps", "action", "analysed"},
    "m2w_flags.jsonl": {"sid", "op", "applicable", "applied", "ax_same", "ax_same_nomark", "gold_in_ax", "n_ax",
                        "n_dom", "frontier"},
    "reader_retrieval_control_cuda.jsonl": {"sid", "task_id", "op", "view", "retriever", "frontier", "n_cands",
                                            "gold_in_topk", "empty_pool", "choice_index", "mark", "unit", "hit",
                                            "n_tokens"},
}
for _n in ("m2w_outcomes_replay", "m2w_outcomes_embpick", "m2w_outcomes_embpick_lf", "m2w_outcomes_embpick_lf2",
           *("m2w_outcomes_llm_%s" % r for r in LLM_RUNS)):
    ROW_KEYS[_n + ".jsonl"] = {"sid", "op", "g"}
CELL_KEYS = {"hit", "unit", "gold_in_cands", "gold_in_topk", "n_cands", "parse_fail", "attempts"}
ATTEMPT_KEYS = {"accept", "hit", "unit", "p_yes"}

# --- the policy the scanner enforces ----------------------------------------------------------
# Field names that hold page text, model output or sentences. Never allowed, at any depth.
BANNED_KEYS = frozenset("""rep text name label query intent prompt reply new_label shortlist sentence html
title task value paraphrase candidate candidates banned label_kind choice_text selector outerhtml
examples cached replay""".split())
# A banned name may still appear where its value is a fixed run tag, never page text.
ENUM_OK = {"intent": {"quoted", "lf2", "lf"}}
# Free-text strings are accepted only under these keys (the authors' own notes and protocols).
PROSE_KEYS = frozenset("""caveat interpretation scope limits limitations note warning bootstrap design method what
inputs definition selection_change_scope frontier_pool source interval choice_protocol embedding_backend implementation ranking_after_filter repository""".split())
OK_STRINGS = frozenset({"n/a", "yes", "no", "capture failed",
                        "scenario; policies and before/after masks paired within resample"})
# Id-like fields must have exactly this shape.
DIGITS = re.compile(r"\d*|__unmarked__")   # a node id, or the sentinel for an element with no node id
SID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(_\d+)?")
ID_KEYS = {k: DIGITS for k in (
    "mark", "old_mark", "new_mark", "clean", "clean_unit", "drift_uncached", "drift_unit", "top1_mark",
    "unit", "shortlist_marks", "new_on_new", "old_on_old")}
ID_KEYS.update({"sid": SID, "task_id": SID})
NUMERIC = re.compile(r"[-+0-9.,\[\] %]+")
# a drive or home-directory path, an e-mail address, or a time stamp that carries the authors' UTC offset
IDENTITY = re.compile(r"[A-Za-z]:[\\/]+Users|/Users/|/home/\w|[\w.+-]+@[\w-]+\.[a-z]{2,}|T\d\d:\d\d:\d\d[+-]\d{4}\b", re.I)


def _walk(obj, key=""):
    """Yield (kind, key, value): 'key' for every dict key with its value, 'str' for every string leaf."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield "key", k, v
            yield from _walk(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v, key)
    elif isinstance(obj, str):
        yield "str", key, obj


def _no_strings(v):
    """True for numbers, flags and containers of them: a value that cannot carry text."""
    if isinstance(v, dict):
        return all(_no_strings(x) for x in v.values())
    if isinstance(v, list):
        return all(_no_strings(x) for x in v)
    return not isinstance(v, str)


def violations(obj):
    """Return a sorted list of the policy violations in one parsed JSON value."""
    found = set()
    for kind, key, val in _walk(obj):
        low = key.lower()
        if kind == "key":
            # a banned name is harmless only where it is a counter or flag (an HTML attribute name
            # used as a key of a count table), never where it can hold a string or a structure
            numeric = _no_strings(val)
            if low in BANNED_KEYS and low not in ENUM_OK and not numeric:
                found.add("banned field name: %s" % key)
            continue
        if low in ENUM_OK:
            if val not in ENUM_OK[low]:
                found.add("value of %s outside its tag set" % key)
            continue
        if low in ID_KEYS:
            if not ID_KEYS[low].fullmatch(val) and val not in OK_STRINGS:
                found.add("id field %s holds a non-id string" % key)
            continue
        if low in PROSE_KEYS or val in OK_STRINGS or NUMERIC.fullmatch(val):
            continue
        if len(val) > 80 or re.search(r"\s", val):
            found.add("free text under field %s" % key)
    return sorted(found)


def scan_bytes(name, data):
    """Violations of one public result file given by name and content."""
    out = []
    text = data.decode("utf-8")
    if IDENTITY.search(text):
        out.append("identity or machine path in " + name)
    if name.endswith(".jsonl"):
        for i, line in enumerate(text.splitlines()):
            if line.strip():
                out += ["line %d: %s" % (i + 1, v) for v in violations(json.loads(line))[:3]]
                if len(out) > 20:
                    break
    elif name.endswith(".json"):
        out += violations(json.loads(text))
    return out


def scan_file(path):
    return scan_bytes(str(path), Path(path).read_bytes())


# --- generation --------------------------------------------------------------------------------
def _stub_rapidfuzz():
    """analyze_m2w imports views, which imports RapidFuzz; use a plain Levenshtein if it is missing."""
    try:
        import rapidfuzz.distance.Levenshtein  # noqa: F401
        return
    except ImportError:
        import types

        def distance(a, b):
            prev = list(range(len(b) + 1))
            for i, x in enumerate(a, 1):
                cur = [i]
                for j, y in enumerate(b, 1):
                    cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
                prev = cur
            return prev[-1]
        mods = {n: types.ModuleType(n) for n in ("rapidfuzz", "rapidfuzz.distance", "rapidfuzz.distance.Levenshtein")}
        mods["rapidfuzz.distance.Levenshtein"].distance = distance
        sys.modules.update(mods)


def _unit(v):
    if v is None:
        return None
    if not isinstance(v, str) or not DIGITS.fullmatch(v):
        raise ValueError("unit is not a node id: %r" % (v,))
    return v


def _dump(rows):
    return "".join(json.dumps(r, separators=(",", ":"), ensure_ascii=True) + "\n" for r in rows).encode("utf-8")


def _jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _order(ops):
    return {o: i for i, o in enumerate(ops)}


def _emb_files(results, suffix):
    """The MiniLM/lexical files behind one intent set, in the order analyze_m2w reads them (later rows win).

    For the original sentences that is the three shards and then the full file. The label-free sets are
    one exact file each: the glob in analyze_m2w.py for `_lf` also matches `_lf2` files, which would mix
    the two sets, and m2w_summary_q7_lf.json was built from the `_lf` file alone.
    """
    import glob
    if suffix:
        return [os.path.join(results, "server_m2w_embpick%s.jsonl" % suffix)]
    files = sorted(glob.glob(os.path.join(results, "server_m2w_embpick*.jsonl")))
    return [f for f in files if "_lf" not in os.path.basename(f)]


def _utc_forecasts(path):
    """forecast_record.json with every time stamp converted to UTC, so the files do not carry the authors' offset."""
    import datetime

    def utc(v):
        t = datetime.datetime.strptime(v, "%Y-%m-%dT%H:%M:%S%z").astimezone(datetime.timezone.utc)
        return t.strftime("%Y-%m-%dT%H:%M:%SZ")
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    for f in d["forecasts"]:
        for k in ("forecast_created", "measurement_created", "recorded_in_this_file_at",
                  "drifted_verifier_scores_last_modified_on_server"):
            if k in f:
                f[k] = utc(f[k])
    return (json.dumps(d, indent=1) + "\n").encode("utf-8")


def build_outcomes(root):
    """Return {public path: bytes} for every generated step-level file. Needs data/ and results/."""
    root = Path(root)
    code = str(root / "code")
    sys.path.insert(0, code)
    _stub_rapidfuzz()
    saved = sys.argv
    sys.argv = ["export_public_results", "_q7"]
    try:
        import analyze_m2w as A
    finally:
        sys.argv = saved
    idx, rows, meta, _ = A.load()
    ops = A.M.VARIANTS
    rank = _order(ops)
    keys = sorted(rows, key=lambda k: (k[0], rank[k[1]]))
    out = {}
    analysed = {sid for sid, _ in rows}
    out["results_public/m2w_steps.jsonl"] = _dump({
        "sid": r["sid"], "task_id": r["task_id"], "website": r["website"], "domain": r["domain"],
        "step": r["step"], "n_steps": r["n_steps"], "action": r["op"]["original_op"],
        "analysed": r["sid"] in analysed} for r in sorted(idx.values(), key=lambda r: r["sid"]))
    flags = []
    for sid, op in keys:
        m = meta[(sid, op)]
        flags.append({"sid": sid, "op": op, "applicable": bool(m["applicable"]),
                      "applied": {k: bool(v) for k, v in m["applied"].items()},
                      "ax_same": bool(m["ax_same"]), "ax_same_nomark": bool(m["ax_same_nomark"]),
                      "gold_in_ax": bool(m["gold_in_ax"]), "n_ax": int(m["n_ax"]), "n_dom": int(m["n_dom"]),
                      "frontier": bool(op != "BASE" and m["applicable"] and m["ax_same"])})
    out["results_public/m2w_flags.jsonl"] = _dump(flags)
    replay = ("xpath", "idxpath", "attr", "similo", "rolename")
    out["results_public/m2w_outcomes_replay.jsonl"] = _dump(
        {"sid": sid, "op": op, "g": {g: {"hit": bool(rows[(sid, op)][g]["hit"]), "unit": _unit(rows[(sid, op)][g]["unit"])}
                                      for g in replay}} for sid, op in keys)
    res = str(root / "results")
    for suffix, name in (("", "m2w_outcomes_embpick.jsonl"), ("_lf", "m2w_outcomes_embpick_lf.jsonl"),
                         ("_lf2", "m2w_outcomes_embpick_lf2.jsonl")):
        merged = {}
        for f in _emb_files(res, suffix):
            for r in _jsonl(f):
                for op, g in r["ops"].items():
                    cell = merged.setdefault((r["sid"], op), {})
                    for gname, v in g.items():
                        cell[gname] = {"hit": bool(v["hit"]), "unit": _unit(v["unit"])}
        out["results_public/" + name] = _dump(
            {"sid": s, "op": o, "g": merged[(s, o)]} for s, o in sorted(merged, key=lambda k: (k[0], rank[k[1]])))
    for run in LLM_RUNS:
        got = {}
        for r in _jsonl(os.path.join(res, "m2w_llm_ground_%s.jsonl" % run)):
            cell = {}
            for view in ("ax", "mindact", "rawdom"):
                v = r["g"][view]
                d = {"hit": bool(v["hit"]), "unit": _unit(v["unit"]), "gold_in_cands": bool(v.get("gold_in_cands")),
                     "gold_in_topk": bool(v["gold_in_topk"]), "n_cands": int(v["n_cands"])}
                if "parse_fail" in v:
                    d["parse_fail"] = bool(v["parse_fail"])
                if v.get("attempts"):
                    d["attempts"] = [{"accept": bool(a["accept"]), "hit": bool(a["hit"]), "unit": _unit(a["unit"]),
                                      "p_yes": float(a["p_yes"])} for a in v["attempts"]]
                cell[view] = d
            got[(r["sid"], r["op"])] = cell
        out["results_public/m2w_outcomes_llm_%s.jsonl" % run] = _dump(
            {"sid": s, "op": o, "g": got[(s, o)]} for s, o in sorted(got, key=lambda k: (k[0], rank[k[1]])))
    keep = ("sid", "task_id", "op", "view", "retriever", "frontier", "n_cands", "gold_in_topk", "empty_pool",
            "choice_index", "mark", "unit", "hit", "n_tokens")
    rr = []
    for r in _jsonl(os.path.join(res, "reader_retrieval_control_cuda.jsonl")):
        d = {k: r[k] for k in keep}
        d["mark"], d["unit"] = _unit(d["mark"]), _unit(d["unit"])
        rr.append(d)
    out["results_public/reader_retrieval_control_cuda.jsonl"] = _dump(rr)
    ext = root / "data" / "external" / "semantic-rescoring" / "membership.json"
    out["results_public/semantic_membership.json"] = ext.read_bytes()
    det = json.loads((root / "results" / "server_determinism_vllm.json").read_text(encoding="utf-8"))
    det = {k: det[k] for k in ("model", "backend", "n", "n_different", "rate")}
    out["results_public/forecast_record.json"] = _utc_forecasts(root / "results" / "forecast_record.json")
    out["results_public/server_determinism_vllm.json"] = (json.dumps(det, indent=1) + "\n").encode("utf-8")
    return out


def main(root=ROOT, dest=None):
    """Write the generated files under `dest` (default: `root`) and scan every public file."""
    root = Path(root)
    dest = Path(dest or root)
    out = build_outcomes(root)
    bad = {n: scan_bytes(n, b) for n, b in out.items() if scan_bytes(n, b)}
    if bad:
        raise SystemExit("policy violations, nothing written: %s" % json.dumps(bad, indent=1))
    for n in COPIED:
        v = scan_file(root / n)
        if v:
            raise SystemExit("%s: %s" % (n, v))
    for n, b in out.items():
        target = dest / n
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b)
        print("%9d bytes  %s" % (len(b), n))
    print("scan ok: %d generated + %d copied files" % (len(out), len(COPIED)))


if __name__ == "__main__":
    main()
