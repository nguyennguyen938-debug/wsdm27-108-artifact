"""A1 / T06 (D7 a): draft LINEAGE.json. For every manuscript/*-numbers.tex, manuscript/numbers.tex and manuscript/tables/*.tex:
the script that writes it, the saved result files it reads (with SHA-256 now), local data it reads (single files hashed,
directories only counted), and which of those inputs are absent from this tree. Read-only on the repository.
The map below was read off the scripts by hand (their open/read calls), not guessed from file names.
Run (from artifact/):  python code/revision_a1_make_lineage.py   ->  LINEAGE.json (template: results/table1_provenance.json)"""
import hashlib, json, os, re
from pathlib import Path

from camera_ready_tables import OUTPUTS

REPO = Path(__file__).resolve().parents[2]   # repository root (artifact/code/ -> ../..)
MS = REPO / "manuscript"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
R = lambda *n: ["artifact/results/" + x for x in n]
CODE = lambda n: "artifact/code/" + n
Q = ("m2w_summary_q7.json", "m2w_summary_q7_lf2.json")

# output -> (script, saved results read, local data read, notes)
E = {
 "manuscript/numbers.tex": (CODE("make_tables.py"),
    R("m2w_summary_q7.json", "m2w_summary_q7_lf.json", "m2w_summary_q7_lf2.json", "m2w_summary_l8.json", "repair_summary_q7.json",
      "repair_summary_q7_lf2.json", "repair_prediction_q7.json", "frontier_extras_q7.json", "intent_quote_audit.json", "similo_repro.json",
      "reader_q32.json", "reader_retrieval_cuda_summary.json", "sentence_retention.json"), [],
    "Also writes tables/tab_main.tex and figures/fig_repair.pdf. reader_retrieval_summary.json is an optional fallback of reader_retrieval_cuda_summary.json. "
    "results/intent_quote_audit.json (labelfree.py audit) was regenerated on 2026-11-04; without it the script would silently drop ten numbers.tex macros (nLfTwoDrop and nTaskLabel among them)."),
 "manuscript/tables/tab_main.tex": (CODE("make_table1.py"), R(*Q), [],
    "make_tables.py also writes this file from the same rows; make_table1.py is the one with a provenance record (results/table1_provenance.json)."),
 "manuscript/wording-numbers.tex": (CODE("make_wording_table.py"), R(*Q), [], "Same script writes tables/tab_wording.tex."),
 "manuscript/tables/tab_wording.tex": (CODE("make_wording_table.py"), R(*Q), [], "Same script writes wording-numbers.tex."),
 "manuscript/tables/tab_semantic.tex": (CODE("make_semantic_table.py"), R("semantic_rescoring.json", "semantic_uncertainty.json"), [],
    "Same script writes semantic-uncertainty-numbers.tex. The Inside column is descriptive (score and hits, no interval). semantic_uncertainty.json is made by analyze_semantic_uncertainty.py from semantic_rescoring.json plus data/external/semantic-escalation-bench and semantic-rescoring/membership.json."),
 "manuscript/semantic-uncertainty-numbers.tex": (CODE("make_semantic_table.py"), R("semantic_rescoring.json", "semantic_uncertainty.json"), [],
    "Same script writes tables/tab_semantic.tex."),
 "manuscript/cross-encoder-numbers.tex": (CODE("analyze_cross_encoder.py") + " --intents quoted",
    R("cross_encoder_quoted_mps.jsonl", "m2w_compiled.jsonl", "m2w_llm_ground_q7.jsonl"), ["artifact/data/m2w_views/"],
    "Also writes results/cross_encoder_summary_quoted.json (the macros are computed from that summary's contents)."),
 "manuscript/cross-encoder-lf-numbers.tex": (CODE("analyze_cross_encoder.py") + " --intents lf2",
    R("cross_encoder_lf2_mps.jsonl", "m2w_compiled_lf2.jsonl", "m2w_llm_ground_q7_lf2.jsonl"), ["artifact/data/m2w_views/"],
    "Also writes results/cross_encoder_summary_lf2.json."),
 "manuscript/factorial-numbers.tex": (CODE("analyze_verifier_factorial.py"),
    R("verifier_factorial_manifest.json", "verifier_factorial_7b.jsonl", "verifier_factorial_32b.jsonl",
      "verifier_factorial_7b_provenance.json", "verifier_factorial_32b_provenance.json"), [CODE("verifier_factorial.py")],
    "Also writes results/verifier_factorial_summary.json. The manifest lists further input files with their own SHA-256 (checked by the script)."),
 "manuscript/external-control-numbers.tex": (CODE("summarize_revision_controls.py"),
    R("reprobreak_edit_calibration.json", "reprobreak_calibrated_summary.json", "reprobreak_initial_baselines.json",
      "reprobreak_calibrated_rows.jsonl", "reprobreak_restoration_audit.json", "reprobreak_calibrated_ax_diagnosis.json"), [],
    "Also writes results/revision_controls_summary.json. reprobreak_restoration_audit.json comes from audit_release_restoration.py."),
 "manuscript/input-audit-numbers.tex": (CODE("summarize_input_audit.py"), R("input_audit_rows.jsonl"),
    ["artifact/data/m2w_index.jsonl", "artifact/data/mind2web/train_0.json", "artifact/data/mind2web/train_10.json"],
    "Also writes results/input_audit_summary.json. input_audit_rows.jsonl and input_audit.json come from audit_inputs.py (Chromium offline, no LLM), rerun with Chromium 151.0.7922.34, not the historical 153.0.8010.12. "
    "auditAbsentNorm is the number of steps whose gold is absent after normalization, auditAbsentRaw those also absent from the raw HTML."),
 "manuscript/task-channel-numbers.tex": (CODE("analyze_task_channel.py"),
    R("input_audit_rows.jsonl", "m2w_llm_ground_q7.jsonl", "m2w_llm_ground_q7_lf2.jsonl"), ["artifact/data/m2w_views/"],
    "Also writes results/task_channel_strata.json."),
 "manuscript/menu-probe-numbers.tex": (CODE("evaluate_menu_states.py"), R("reprobreak_menu_states_v2.json"),
    ["artifact/data/external/reprobreak_menu_states_v2/"],
    "Also writes results/reprobreak_menu_baselines_v2.json and refuses to overwrite it. Needs Chromium and the pinned enhanced-similo checkout under data/external/."),
 "manuscript/revision-numbers.tex": (CODE("make_revision_numbers.py"), R("revision/a1-numbers.tex", "revision/a2-numbers.tex", "revision/a3-numbers.tex", "revision/a5-numbers.tex",
      "revision/h1-numbers.tex", "revision/h1_counts.json", "reprobreak_initial_baselines.json", "m2w_llm_ground_q7.jsonl",
      "reader_retrieval_jobs.jsonl", "reader_retrieval_control_cuda.jsonl", "composed_frontier_audit.json", "semantic_rescoring.json", "semantic_uncertainty.json", "similo_repro.json", "m2w_summary_q7.json",
      "frontier_extras_q7.json", "reader_retrieval_cuda_summary.json"), [CODE("build_m2w.py"), CODE("revision_h1_counts.py"),
      "artifact/data/m2w_views/", "artifact/data/external/reprobreak_snapshots/initial-state-v2/",
      "artifact/data/external/semantic-escalation-bench/data/phase2a/scenario-suite.json",
      "artifact/data/external/semantic-escalation-bench/evidence/phase2a/runs/",
      "artifact/data/external/semantic-rescoring/membership.json"],
    "Copies only the macros the manuscript uses. a1-numbers.tex comes from revision_a1_numbers.py (summaries, ReproBreak results, data/m2w_views, data/m2w_index.jsonl, "
    "data/external/reprobreak_snapshots); a2-numbers.tex from revision_a2_analysis.py (saved Mind2Web outcome rows, data/m2w_index.jsonl and "
    "results/revision/input_audit_rows.jsonl, which revision_a2_run_audit.py regenerates with Chromium 151, not the historical 153); "
    "a3-numbers.tex comes from revision_a3_numbers.py (m2w_summary_q7.json, m2w_summary_q7_lf2.json, reprobreak_menu_states_v2.json, reprobreak_inventory.json, the saved LLM rows and data/m2w_views); "
    "a5-numbers.tex from revision_a5_flips.py (the saved LLM and MiniLM rows, data/m2w_views, m2w_summary_q7.json, reprobreak_initial_baselines.json). "
    "h1-numbers.tex and h1_counts.json come from revision_h1_counts.py (the Table 1 and reader-run rows, the initial-state-v2 snapshots for the role+name replay, data/m2w_views for gold absent from the AX candidates, "
    "and the Semantic Escalation Bench scenario suite, its 25 published run files and semantic-rescoring/membership.json for the same-seed scenario pairs; h1_counts.json records the input digests). "
    "The Table 2 suite sizes and the Mind2Web sampling parameters (build_m2w.py) are read directly by make_revision_numbers.py."),
 "manuscript/release-numbers.tex": (CODE("evaluate_reprobreak.py"), R("reprobreak_initial_validation.json"),
    ["artifact/data/external/reprobreak_snapshots/", "artifact/data/external/reprobreak_features/"],
    "Also writes results/reprobreak_initial_baselines.json. reprobreak_initial_validation.json comes from validate_reprobreak.py."),
}
# macros per input file that the working copy once lacked (hand-listed from the scripts); reported only while the file is absent
MACROS_NEEDING = {
 "artifact/results/intent_quote_audit.json": ["nLfLeak", "nLfLeakN", "nLfLeakRate", "nLfMtwDrop", "nLfMtwN", "nLfTwoDrop", "nLfTwoEmpty", "nLfTwoLeak", "nQuoteMtw", "nTaskLabel"],
 "artifact/results/input_audit_rows.jsonl": ["auditIndexed", "auditAbsentNorm", "auditAbsentNormPct", "auditAbsentRaw", "auditNotVisible", "auditNoAX", "auditVisibleDenom", "auditLfN", "auditTaskLeak",
                                            "auditBothClear", "auditAbsentRawPct", "auditNotVisiblePct", "auditNoAXPct", "channelNRELABEL", "channelNALL"],
 "artifact/results/reprobreak_restoration_audit.json": ["cssDenom", "cssLoss", "cssAbsent", "cssLossPct"],
}


def entry(out, spec):
    script, results, data, note = spec
    inputs = []
    for p in results:
        f = REPO / p
        inputs.append({"path": p, "exists": f.exists(), "sha256": sha(f) if f.exists() else None})
    ldata = []
    for p in data:
        f = REPO / p
        d = {"path": p, "exists": f.exists()}
        if f.is_file(): d["sha256"] = sha(f)
        elif f.is_dir(): d.update(kind="directory, restricted data, not hashed", files=sum(1 for x in f.rglob("*") if x.is_file()))
        ldata.append(d)
    sp = REPO / script.split(" --")[0]
    o = REPO / out
    return {"output": out, "output_sha256": sha(o), "script": script, "script_sha256": sha(sp),
            "result_inputs": inputs, "local_data_inputs": ldata,
            "missing_result_inputs": [i["path"] for i in inputs if not i["exists"]], "note": note}


def main():
    present = {p.relative_to(REPO).as_posix() for p in list(MS.glob("*-numbers.tex")) + [MS / "numbers.tex"] + list(MS.glob("tables/*.tex"))}
    later = {"manuscript/" + o for o in OUTPUTS}   # written and recorded by camera_ready_tables.py OUT --lineage, run it after this script
    present -= later
    for o in later: E.pop(o, None)
    assert present == set(E), "manuscript files not covered: %s / extra: %s" % (sorted(present - set(E)), sorted(set(E) - present))
    entries = [entry(o, E[o]) for o in sorted(E)]
    text = "".join(p.read_text(encoding="utf-8", errors="replace") for p in [MS / "main.tex", MS / "supplement.tex"] + sorted((MS / "sections").glob("*.tex")))
    need = {k: {"macros": v, "used_in_paper_text": [m for m in v if re.search(r"\\%s(?![A-Za-z])" % m, text)]}
            for k, v in MACROS_NEEDING.items() if not (REPO / k).exists()}   # empty once the files are present
    prov = json.loads((REPO / "artifact/results/table1_provenance.json").read_text())
    check = {"recorded_in": "artifact/results/table1_provenance.json",
             "inputs_match": {n: prov["inputs"][n] == sha(REPO / "artifact/results" / n) for n in prov["inputs"]},
             }
    out = {"_about": "Which script writes each manuscript number and table file, from which inputs. Template: results/table1_provenance.json. SHA-256 are of the files in the authors' working copy at generation time; data/ is not in the package, and of results/ only the numeric files listed in README.md (What the package contains) are.",
           "repo": "WSDM-08-WebShape (zip of 2026-11-02, no git)", "entries": entries,
           "inputs_absent_from_this_tree": sorted({m for e in entries for m in e["missing_result_inputs"]}),
           "macros_depending_on_absent_inputs": need, "table1_provenance_check": check}
    (REPO / "artifact/LINEAGE.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("entries", len(entries), "| absent inputs", out["inputs_absent_from_this_tree"], "| table1 check", check)


if __name__ == "__main__":
    main()
