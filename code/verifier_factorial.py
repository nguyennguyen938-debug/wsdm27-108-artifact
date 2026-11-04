"""Matched 7B/32B x chosen/full-context verifier replication, local MLX only.

All eligible BASE/ALL first AX proposals from the frozen Qwen-7B run are
included; no correctness-dependent sampling. This evaluates discrimination,
not a new repair chain. Historical AWQ/Ollama cells are not pooled with these
MLX 4-bit cells. The same prompt differs only by the shortlist context block.
No new model downloads, remote code, generation, or external API calls.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import time

import run_m2w as M

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "results/verifier_factorial_manifest.json"
PROTOCOL = "mlx-size-context-first-proposal-v1"
MODELS = {
    "7b": ("mlx-community/Qwen2.5-7B-Instruct-4bit", "c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed"),
    "32b": ("mlx-community/Qwen2.5-32B-Instruct-4bit", "2938092373e5f97b95538884112085364c2da315"),
}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as src:
        for block in iter(lambda: src.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def text_digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def prompt(job, context):
    sl = job["shortlist"]
    extra = ""
    if context == "full":
        extra = "These are the candidate elements on the page:\n" + "\n".join(
            f"{i + 1}. {c['rep']}" for i, c in enumerate(sl)) + "\n"
    elif context != "chosen":
        raise ValueError(context)
    k = job["chosen_index"]
    return (f"A web agent must perform one step on a web page.\nTask: {job['task']}\n"
            f"Step: {job['query']}\n{extra}The agent chose element {k}: {sl[k-1]['rep']}\n"
            f"Is element {k} the right element to act on to perform this step? Answer yes or no.")


def prepare():
    inputs = ["data/m2w_index.jsonl", "results/m2w_compiled.jsonl",
              "results/m2w_llm_ground_q7.jsonl"]
    hashes = {p: digest(ROOT / p) for p in inputs}
    if MANIFEST.exists():
        old = json.loads(MANIFEST.read_text())
        if old["inputs"] != hashes or old["protocol"] != PROTOCOL:
            raise RuntimeError("Frozen input changed: use a new version, never overwrite this manifest")
        return old
    idx = {r["sid"]: r for r in M.index()}
    comp = {r["sid"]: r for r in M.load_jsonl(str(ROOT / inputs[1])) if r.get("query")}
    rows = M.load_jsonl(str(ROOT / inputs[2]))
    jobs, exclusions, seen = [], [], set()
    for r in rows:
        if r["op"] not in ("BASE", "ALL"):
            continue
        key = f"{r['sid']}|{r['op']}"
        if key in seen:
            raise ValueError("Duplicate input key " + key)
        seen.add(key)
        g = r["g"]["ax"]
        sl, attempts = g.get("shortlist") or [], g.get("attempts") or []
        chosen = attempts[0]["mark"] if attempts else None
        positions = [i+1 for i, c in enumerate(sl) if c["mark"] == chosen]
        if r["sid"] not in comp or len(positions) != 1:
            exclusions.append({"key": key, "reason": "missing query or unique first proposal"})
            continue
        k = positions[0]
        if bool(sl[k-1]["hit"]) != bool(attempts[0]["hit"]):
            raise ValueError("Proposal/shortlist oracle mismatch")
        jobs.append({"key": key, "sid": r["sid"], "op": r["op"],
                     "task_id": idx[r["sid"]]["task_id"], "task": idx[r["sid"]]["task"],
                     "query": comp[r["sid"]]["query"], "chosen_index": k,
                     "hit": bool(attempts[0]["hit"]),
                     "shortlist": [{"rep": c["rep"]} for c in sl]})
    jobs.sort(key=lambda r: r["key"])
    obj = {"protocol": PROTOCOL, "inputs": hashes, "models": MODELS,
           "scope": "all eligible first proposals, BASE and ALL; quoted step sentences",
           "not_preregistered": True, "max_tokens": 8192, "prefill_chunk": 512,
           "jobs": jobs, "exclusions": exclusions}
    with MANIFEST.open("x") as f:
        json.dump(obj, f, indent=2)
    return obj


def answer_tokens(tokenizer, word):
    forms = [word.lower(), word.capitalize(), word.upper()]
    forms += [" " + s for s in forms]
    return sorted({ids[0] for s in forms
                   if len(ids := tokenizer.encode(s, add_special_tokens=False)) == 1})


def run(size, limit=0):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.models.cache import make_prompt_cache

    manifest = prepare()
    manifest_sha = digest(MANIFEST)
    name, revision = MODELS[size]
    model_path = Path.home() / ".cache/huggingface/hub" / ("models--" + name.replace("/", "--")) / "snapshots" / revision
    if not model_path.is_dir():
        raise FileNotFoundError("Required cached model missing; no download attempted: " + str(model_path))
    files = sorted(p for p in model_path.iterdir() if p.suffix in (".json", ".safetensors", ".jinja"))
    model_hashes = {p.name: digest(p) for p in files}
    if not any(p.suffix == ".safetensors" for p in files):
        raise RuntimeError("No safetensors model files")
    provenance = {"model": name, "revision": revision, "file_sha256": model_hashes,
                  "packages": {k: importlib.metadata.version(k) for k in ("mlx", "mlx-lm", "transformers")},
                  "manifest_sha256": manifest_sha, "protocol": PROTOCOL,
                  "source_sha256": digest(__file__)}
    prov_path = ROOT / f"results/verifier_factorial_{size}_provenance.json"
    if prov_path.exists():
        if json.loads(prov_path.read_text()) != provenance:
            raise RuntimeError("Provenance changed; use a new version, do not mix cells")
    else:
        with prov_path.open("x") as f:
            json.dump(provenance, f, indent=2)
    mx.random.seed(0)
    model, tokenizer = load(str(model_path), tokenizer_config={"local_files_only": True}, trust_remote_code=False)
    yes, no = answer_tokens(tokenizer, "yes"), answer_tokens(tokenizer, "no")
    assert yes and no and not set(yes) & set(no)
    out = ROOT / f"results/verifier_factorial_{size}.jsonl"
    prior = M.load_jsonl(str(out))
    if any(r["manifest_sha256"] != manifest_sha for r in prior):
        raise RuntimeError("Output manifest mismatch")
    done = {(r["key"], r["context"]) for r in prior}
    jobs = manifest["jobs"][:limit] if limit else manifest["jobs"]
    started = time.monotonic()
    with out.open("a") as dest:
        for i, job in enumerate(jobs):
            for context in ("chosen", "full"):
                if (job["key"], context) in done:
                    continue
                msg = prompt(job, context)
                tokens = tokenizer.apply_chat_template([{"role": "user", "content": msg}],
                                                       tokenize=True, add_generation_prompt=True)
                row = {"key": job["key"], "task_id": job["task_id"], "op": job["op"],
                       "hit": job["hit"], "context": context, "size": size,
                       "model": name, "revision": revision, "manifest_sha256": manifest_sha,
                       "prompt_sha256": text_digest(msg), "n_tokens": len(tokens),
                       "yes_ids": yes, "no_ids": no}
                if len(tokens) > manifest["max_tokens"]:
                    row["error"] = "context_limit_no_truncation"
                else:
                    t0 = time.monotonic()
                    cache = make_prompt_cache(model)
                    seq = mx.array(tokens)
                    while seq.size > 1:
                        n = min(manifest["prefill_chunk"], seq.size - 1)
                        model(seq[:n][None], cache=cache)
                        mx.eval([c.state for c in cache])
                        seq = seq[n:]
                    logits = model(seq[None], cache=cache)[0, -1].astype(mx.float32)
                    logz = mx.logsumexp(logits)
                    py = mx.exp(mx.logsumexp(logits[mx.array(yes)]) - logz)
                    pn = mx.exp(mx.logsumexp(logits[mx.array(no)]) - logz)
                    mx.eval(py, pn)
                    row.update(p_yes=float(py / (py+pn)), yes_mass=float(py), no_mass=float(pn),
                               seconds=time.monotonic()-t0)
                    del cache, logits, seq, py, pn
                    mx.clear_cache()
                dest.write(json.dumps(row) + "\n")
                dest.flush()
                print(f"{size} {i+1}/{len(jobs)} {context}: tokens={len(tokens)} elapsed={time.monotonic()-started:.1f}s", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--model", choices=MODELS, default="7b")
    p.add_argument("--limit", type=int, default=0)
    args = p.parse_args()
    if args.prepare:
        m = prepare()
        print(json.dumps({"jobs": len(m["jobs"]), "exclusions": len(m["exclusions"]), "manifest_sha256": digest(MANIFEST)}))
    else:
        run(args.model, args.limit)
