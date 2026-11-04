"""Strict paired analysis of the matched reader/retrieval replications.

The completed CUDA/vLLM run and interrupted local MLX run remain separate; no
historical predictions are pooled. ALL is reported separately from the
single-operator frontier pool. Bootstrap draws resample tasks, not steps.
"""
from collections import defaultdict
import argparse
import json
from pathlib import Path

import numpy as np

from analyze_cross_encoder import ci_mean
from reader_retrieval_control import MANIFEST, JOBS, PROTOCOL, digest, text_digest, model_path
import reader_retrieval_server as SERVER

ROOT = Path(__file__).resolve().parents[1]
VIEWS = ("ax", "mindact", "rawdom")
RETRIEVERS = ("minilm", "cross_encoder")


def validate_provenance(manifest, preparation, provenance, manifest_sha, runner_sha, model_hashes):
    """Bind the analysis to the saved preparation, runner and local model files."""
    if preparation["protocol"] != PROTOCOL or provenance["protocol"] != PROTOCOL:
        raise RuntimeError("Preparation/inference protocol mismatch")
    for field in ("inputs", "view_file_sha256"):
        if preparation[field] != manifest[field]:
            raise RuntimeError("Preparation/manifest mismatch")
    if provenance["manifest_sha256"] != manifest_sha:
        raise RuntimeError("Inference manifest mismatch")
    if preparation["code_sha256"] != runner_sha or provenance["code_sha256"] != runner_sha:
        raise RuntimeError("Preparation/inference runner mismatch")
    if [provenance["model"], provenance["revision"]] != list(manifest["reader"]):
        raise RuntimeError("Reader identity mismatch")
    if not model_hashes or provenance["model_files_sha256"] != model_hashes:
        raise RuntimeError("Reader model/tokenizer files changed")


def index_unique(rows):
    indexed = {r["key"]: r for r in rows}
    if len(indexed) != len(rows):
        raise RuntimeError("Duplicate keys")
    return indexed


def validate_predictions(jobs, rows, manifest_sha):
    """Check complete keys and recompute the oracle from the chosen candidate."""
    indexed = index_unique(rows)
    if set(indexed) != set(jobs):
        raise RuntimeError(f"Incomplete/unexpected predictions: {len(indexed)} of {len(jobs)}")
    for key, job in jobs.items():
        row = indexed[key]
        if row.get("error") or row["manifest_sha256"] != manifest_sha:
            raise RuntimeError("Error or manifest mismatch")
        for field in ("sid", "op", "view", "retriever", "task_id", "frontier",
                      "prompt_sha256", "gold_in_topk", "n_cands"):
            if row[field] != job[field]:
                raise RuntimeError(f"Changed job field: {field}")
        short = job["shortlist"]
        if short:
            choice = row["choice_index"]
            if type(choice) is not int or not 0 <= choice < len(short):
                raise RuntimeError("Choice out of range")
            for field in ("mark", "unit", "hit"):
                if row[field] != short[choice][field]:
                    raise RuntimeError("Choice/oracle mismatch")
            if "choice_mass" in row and (not np.isfinite(row["choice_mass"]) or
                                           not 0 <= row["choice_mass"] <= 1.00001):
                raise RuntimeError("Invalid choice mass")
            if not 0 < row["n_tokens"] <= 8192:
                raise RuntimeError("Invalid token count")
        elif row["hit"] or row["mark"] is not None or row["unit"] is not None:
            raise RuntimeError("Empty shortlist cannot select a target")
    return indexed


def ratio_ci(rows):
    """Rows: task, numerator, denominator; retain zero-denominator tasks."""
    by = defaultdict(lambda: np.zeros(2, dtype=float))
    for task, numerator, denominator in rows:
        by[task] += [numerator, denominator]
    if not by:
        return [None, None, None]
    values = np.array([by[t] for t in sorted(by)])
    total = values.sum(0)
    if total[1] == 0:
        return [None, None, None]
    rng = np.random.default_rng(20261008)
    draws = values[rng.integers(len(values), size=(2000, len(values)))].sum(1)
    valid = draws[:, 1] > 0
    return [float(total[0]/total[1]), *np.percentile(draws[valid, 0]/draws[valid, 1], [2.5, 97.5]).tolist()]


def frontier_metrics(pairs):
    # Denominators are each retriever's own correct BASE outcomes, not the
    # intersection of correct cases across retrievers.
    return {
        "n": len(pairs),
        "n_tasks": len({b["task_id"] for b, _ in pairs}),
        "clean_correct": sum(bool(b["hit"]) for b, _ in pairs),
        "correct_to_wrong": sum(bool(b["hit"] and not d["hit"]) for b, d in pairs),
        "break_rate": ratio_ci([(b["task_id"], int(b["hit"] and not d["hit"]), int(b["hit"])) for b, d in pairs]),
        "accuracy_change": ci_mean([(b["task_id"], int(d["hit"])-int(b["hit"])) for b, d in pairs]),
        "dom_mark_changes": sum(b["mark"] != d["mark"] for b, d in pairs),
        "action_unit_changes": sum(b["unit"] != d["unit"] for b, d in pairs),
    }


def main(backend="mlx"):
    manifest = json.loads(MANIFEST.read_text())
    sha = digest(MANIFEST)
    if manifest["protocol"] != PROTOCOL or digest(JOBS) != manifest["jobs_sha256"]:
        raise RuntimeError("Manifest protocol/jobs mismatch")
    preparation_path = ROOT/"results/reader_retrieval_preparation.json"
    preparation = json.loads(preparation_path.read_text())
    if backend == "mlx":
        provenance_path = ROOT/"results/reader_retrieval_provenance.json"
        provenance = json.loads(provenance_path.read_text())
        model_dir = model_path(*manifest["reader"])
        model_hashes = {p.name: digest(p) for p in sorted(model_dir.iterdir())
                        if p.suffix in (".json", ".safetensors", ".jinja")}
        validate_provenance(manifest, preparation, provenance, sha,
                            digest(ROOT/"code/reader_retrieval_control.py"), model_hashes)
        prediction_path = ROOT/"results/reader_retrieval_control.jsonl"
        summary_path = ROOT/"results/reader_retrieval_summary.json"
        expected_protocol = PROTOCOL
        interpretation = "Matched local MLX 7B, single-token letter choice; separate from historical AWQ replication. No causal model-size comparison."
    else:
        provenance_path = ROOT/"results/reader_retrieval_cuda_provenance.json"
        provenance = json.loads(provenance_path.read_text())
        if preparation["protocol"] != PROTOCOL or preparation["inputs"] != manifest["inputs"] or preparation["view_file_sha256"] != manifest["view_file_sha256"]:
            raise RuntimeError("Preparation/manifest mismatch")
        if (provenance.get("protocol") != SERVER.PROTOCOL or
                provenance.get("manifest_sha256") != sha or
                provenance.get("jobs_sha256") != digest(JOBS) or
                provenance.get("runner_sha256") != digest(ROOT/"code/reader_retrieval_server.py") or
                [provenance.get("model"), provenance.get("revision")] != [SERVER.MODEL, SERVER.REVISION]):
            raise RuntimeError("CUDA inference provenance mismatch")
        prediction_path = ROOT/"results/reader_retrieval_control_cuda.jsonl"
        summary_path = ROOT/"results/reader_retrieval_cuda_summary.json"
        expected_protocol = SERVER.PROTOCOL
        interpretation = "Matched CUDA/vLLM Qwen2.5-7B-AWQ reader with guided single-letter choice; both retrievers use the same frozen jobs, prompt and backend. Separate from the interrupted MLX run."
    for path, expected_sha in manifest["inputs"].items():
        if digest(ROOT/path) != expected_sha:
            raise RuntimeError("Source input changed")
    for sid, expected_sha in manifest["view_file_sha256"].items():
        if digest(ROOT/f"data/m2w_views/{sid}.json.gz") != expected_sha:
            raise RuntimeError("Candidate pool changed")
    jobs = index_unique([json.loads(l) for l in JOBS.read_text().splitlines()])
    ce = [json.loads(l) for l in (ROOT/"results/cross_encoder_quoted_mps.jsonl").read_text().splitlines()]
    expected = {"|".join((r["sid"], r["op"], v, t)) for r in ce for v in VIEWS for t in RETRIEVERS}
    if set(jobs) != expected or len(jobs) != manifest["n_jobs"]:
        raise RuntimeError("Prepared jobs do not cover exactly all CE variants/views/retrievers")
    for key, j in jobs.items():
        if key != "|".join(j[f] for f in ("sid", "op", "view", "retriever")):
            raise RuntimeError("Job key mismatch")
        if j["prompt_sha256"] != text_digest(j["prompt"]):
            raise RuntimeError("Prompt checksum mismatch")
        if j["gold_in_topk"] != any(c["hit"] for c in j["shortlist"]):
            raise RuntimeError("Shortlist oracle mismatch")
    path = prediction_path
    raw_rows = [json.loads(l) for l in path.read_text().splitlines()]
    if any(r.get("protocol", PROTOCOL) != expected_protocol for r in raw_rows):
        raise RuntimeError("Prediction protocol mismatch")
    rows = validate_predictions(jobs, raw_rows, sha)
    by = {(r["sid"], r["op"], r["view"], r["retriever"]): r for r in rows.values()}
    output = {"protocol": expected_protocol, "manifest_sha256": sha, "predictions_sha256": digest(path),
              "preparation_sha256": digest(preparation_path), "provenance_sha256": digest(provenance_path),
              "analysis_code_sha256": digest(__file__), "reader_provenance": provenance,
              "n_jobs": len(rows), "n_steps": manifest["n_steps"], "views": {},
              "bootstrap": "2000 task-cluster replicates; seed 20261008; paired retriever differences",
              "interpretation": interpretation,
              "frontier_pool": "Single applied operators exclude BASE and ALL; ALL reported separately.",
              "selection_change_scope": "DOM marks and action units; shared DOM marks do not uniquely identify AX nodes."}
    ops = sorted({r["op"] for r in rows.values()})
    for view in VIEWS:
        result = {"operators": {}, "frontier": {}}
        for op in ops:
            sids = sorted({r["sid"] for r in rows.values() if r["view"] == view and r["op"] == op})
            record = {"n": len(sids), "retrievers": {}}
            for retriever in RETRIEVERS:
                group = [by[sid, op, view, retriever] for sid in sids]
                record["retrievers"][retriever] = {
                    "accuracy": ci_mean([(r["task_id"], r["hit"]) for r in group]),
                    "recall15": ci_mean([(r["task_id"], r["gold_in_topk"]) for r in group]),
                    "correct": sum(bool(r["hit"]) for r in group),
                    "empty_shortlists": sum(bool(r.get("empty_pool")) for r in group),
                }
            record["paired_ce_minus_minilm"] = {
                name: ci_mean([(by[sid, op, view, "minilm"]["task_id"],
                                int(by[sid, op, view, "cross_encoder"][field])-int(by[sid, op, view, "minilm"][field]))
                               for sid in sids])
                for name, field in (("accuracy", "hit"), ("recall15", "gold_in_topk"))}
            result["operators"][op] = record
        for pool in ("single_operators", "ALL"):
            result["frontier"][pool] = {}
            for state in (True, False):
                result["frontier"][pool][str(state)] = {}
                for retriever in RETRIEVERS:
                    drift = [r for r in rows.values() if r["view"] == view and r["retriever"] == retriever
                             and r["frontier"] == state
                             and (r["op"] == "ALL" if pool == "ALL" else r["op"] not in ("BASE", "ALL"))]
                    result["frontier"][pool][str(state)][retriever] = frontier_metrics(
                        [(by[r["sid"], "BASE", view, retriever], r) for r in drift])
        output["views"][view] = result
    summary_path.write_text(json.dumps(output, indent=2)+"\n")
    print(json.dumps({v: r["operators"]["BASE"] for v, r in output["views"].items()}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("mlx", "cuda"), default="mlx")
    args = parser.parse_args()
    main(args.backend)
