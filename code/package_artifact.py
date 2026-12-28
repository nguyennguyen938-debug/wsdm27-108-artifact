"""Build a fail-closed staging bundle of code plus numeric result files, never the whole working directory.

This is not the complete paper reproduction release (no snapshots, no model text). The only files
under results/ and results_public/ are the exact paths in export_public_results.PUBLIC_RESULTS:
numbers, ids, flags and hashes, each re-checked by `export_public_results.scan_bytes` when the
bundle is built. Unknown files and all other data/results/caches are excluded, including newly
created derivatives.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import export_public_results as pub

ROOT = Path(__file__).resolve().parents[1]
ALLOW = (
    # documents and pins
    "README.md", "DATA.md", "RIGHTS.md", "PROOFS.md", "THIRD_PARTY.md", "requirements.txt",
    "REPRODUCE.md", "MODEL-DIGESTS.json", "RESCORE.md", "LINEAGE.json", "supplement.pdf", "LICENSE", "STRATA_COUNTS.md",
    # page, operator, AX tree and view code
    "code/pages.py", "code/operators.py", "code/axtree.py", "code/views.py",
    # Mind2Web build, generation and grounding runs (Table 1)
    "code/build_m2w.py", "code/run_m2w.py", "code/llm.py", "code/embpick.py", "code/labelfree.py",
    "code/verify_table1_inputs.py", "code/analyze_m2w.py", "code/sim_bound.py",
    "code/build_fixedset.py", "code/frontier_extras.py", "code/analyze_frontier.py",
    "code/analyze_reader.py", "code/analyze_sentences.py", "code/analyze_repair.py",
    "code/verify_ctx.py", "code/determinism.py", "code/similo_repro.py",
    # retrieval and reader controls, verifier factorial, task channel
    "code/cross_encoder_rank.py", "code/analyze_cross_encoder.py",
    "code/reader_retrieval_control.py", "code/reader_retrieval_server.py",
    "code/analyze_reader_retrieval.py", "code/verifier_factorial.py",
    "code/analyze_verifier_factorial.py", "code/analyze_task_channel.py",
    # input audits and snapshot restoration
    "code/audit_inputs.py", "code/summarize_input_audit.py", "code/audit_snapshot_resources.py",
    "code/audit_release_restoration.py",
    # ReproBreak release checks and the Enhanced Similo port
    "code/acquire_reprobreak.py", "code/reprobreak_inventory.py", "code/capture_reprobreak.py",
    "code/validate_reprobreak.py", "code/evaluate_reprobreak.py", "code/calibrate_release_edits.py",
    "code/evaluate_calibrated_release.py", "code/diagnose_calibrated_ax.py",
    "code/probe_reprobreak_menu_states.py", "code/diagnose_menu_prefix.py",
    "code/evaluate_menu_states.py", "code/enhanced_similo.py", "code/summarize_revision_controls.py",
    # Table 2 re-scoring
    "code/rescore_semantic_benchmark.py", "code/analyze_semantic_uncertainty.py",
    "code/audit_composed_frontier.py", "code/make_semantic_table.py",
    # tables, figures and macros of the manuscript
    "code/paperfig.py", "code/make_tables.py", "code/make_table1.py", "code/make_wording_table.py",
    "code/revision_a1_data_counts.py", "code/revision_a1_numbers.py", "code/revision_a2_run_audit.py",
    "code/revision_a2_analysis.py", "code/revision_a3_numbers.py", "code/revision_a5_flips.py", "code/revision_h1_counts.py", "code/make_revision_numbers.py",
    "code/revision_a1_make_lineage.py",
    # packaging and rights gate
    "code/package_artifact.py", "code/inventory_distribution_rights.py",
    # numeric result files and the scripts that write and re-use them
    "code/export_public_results.py", "code/recompute_public.py",
    "code/stratum_breaks.py", "code/camera_ready_tables.py",
    # tests
    "tests/test_frontier.py", "tests/test_packaging.py", "tests/test_semantic_uncertainty.py",
    "tests/test_enhanced_similo.py", "tests/test_menu_mapping.py", "tests/test_ranking.py",
    "tests/test_reader_analysis.py", "tests/test_reader_retrieval.py", "tests/test_reprobreak.py",
    "tests/test_revision_analysis.py", "tests/test_rights_inventory.py",
    "tests/test_snapshot_resources.py", "tests/test_verifier_factorial.py", "tests/test_public_results.py",
) + pub.PUBLIC_RESULTS
POLICY = {
    "data/": "Excluded: all snapshots, third-party datasets, normalized views and indexes.",
    "results/": "Excluded except the exact files in export_public_results.COPIED (numbers, ids, flags, hashes; no prompt, "
                "sentence, paraphrase, candidate text, page text or model reply). Caches, prompts, generated labels and "
                "every other output stay out.",
    "results_public/": "Only the files written by export_public_results.py from an explicit field whitelist: step ids, "
                       "operator, grounder, hit flags and node ids.",
    "logs/": "Excluded: operational logs can contain prompts or identifying information.",
    "venv/": "Excluded: dependencies are installed independently.",
    "default": "Excluded unless the exact relative path is in ALLOW; no wildcard inclusions.",
    "tunnel_lineage": "All Wayback tunnel captures and descendants are excluded, including real_views, real_compiled and *_ship.sqlite.",
}


def payload(root):
    """Read only exact allowlisted regular files; reject symlink traversal."""
    root = Path(root).resolve()
    content = {}
    for rel in ALLOW:
        source = root / rel
        if any(p.is_symlink() for p in [source, *source.parents] if p != root.parent):
            raise ValueError(f"Symlink in included path: {rel}")
        if not source.is_file() or not source.resolve().is_relative_to(root):
            raise ValueError(f"Missing/unsafe included path: {rel}")
        content[rel] = source.read_bytes()
    for rel in pub.PUBLIC_RESULTS:      # fail closed: a numeric result file must still pass the field policy
        problems = pub.scan_bytes(rel, content[rel])
        if problems:
            raise ValueError("Public result file breaks the field policy: %s: %s" % (rel, problems[:3]))
    return content


def build(root, output):
    content = payload(root)
    manifest = {
        "schema": 2, "scope": "code plus numeric result files (numbers, ids, flags); not a complete reproduction package",
        "policy": POLICY, "contains_page_snapshots": False,
        "contains_model_generated_page_derivatives": False, "contains_numeric_result_files": True,
        "files": [{"path": k, "bytes": len(v), "sha256": hashlib.sha256(v).hexdigest()}
                  for k, v in sorted(content.items())],
    }
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for k, v in sorted(content.items()):
            info = zipfile.ZipInfo(k, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, v)
        z.writestr("SHIP-MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
    with zipfile.ZipFile(output) as z:
        assert set(z.namelist()) == set(ALLOW) | {"SHIP-MANIFEST.json"}
        for row in manifest["files"]:
            assert hashlib.sha256(z.read(row["path"])).hexdigest() == row["sha256"]
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New .zip path; existing paths are never overwritten")
    args = parser.parse_args()
    print(json.dumps(build(ROOT, args.output), indent=2))
