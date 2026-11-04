"""CUDA/vLLM matched-reader control for a frozen retrieval job manifest.

This is a fresh replication of both retriever cells on the same server reader;
it never mixes rows with the interrupted local MLX run. The OpenAI-compatible
endpoint must serve the pinned Qwen2.5-7B-Instruct-AWQ model and support
``guided_choice``. Output is resumable and keyed by the frozen job manifest.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import importlib.metadata
import json
from pathlib import Path
import string
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "results/reader_retrieval_jobs.jsonl"
MANIFEST = ROOT / "results/reader_retrieval_manifest.json"
OUTPUT = ROOT / "results/reader_retrieval_control_cuda.jsonl"
PROVENANCE = ROOT / "results/reader_retrieval_cuda_provenance.json"
PROTOCOL = "quoted-retrieval-reader-vllm-awq-letters-v1"
MODEL = "Qwen/Qwen2.5-7B-Instruct-AWQ"
REVISION = "b25037543e9394b818fdfca67ab2a00ecc7dd641"
LETTERS = string.ascii_uppercase[:15]


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def request_one(url, job, manifest_sha):
    short = job["shortlist"]
    row = {k: v for k, v in job.items() if k not in ("prompt", "shortlist")}
    row.update(protocol=PROTOCOL, manifest_sha256=manifest_sha,
               model=MODEL, revision=REVISION)
    if not short:
        row.update(choice_index=None, choice_text=None, mark=None, unit=None,
                   hit=False, n_tokens=0, empty_pool=True)
        return row
    choices = list(LETTERS[:len(short)])
    body = {"model": MODEL, "messages": [{"role": "user", "content": job["prompt"]}],
            "temperature": 0, "seed": 0, "max_tokens": 4,
            "guided_choice": choices}
    last = None
    for attempt in range(6):
        try:
            req = urllib.request.Request(url + "/v1/chat/completions",
                                         data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=900) as response:
                result = json.load(response)
            answer = (result["choices"][0]["message"]["content"] or "").strip()
            if answer not in choices:
                raise RuntimeError("guided choice returned %r" % answer)
            pick = choices.index(answer)
            chosen = short[pick]
            usage = result.get("usage", {})
            row.update(choice_index=pick, choice_text=answer,
                       mark=chosen["mark"], unit=chosen["unit"], hit=chosen["hit"],
                       n_tokens=usage.get("prompt_tokens", 0), empty_pool=False)
            return row
        except Exception as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("request failed for %s: %r" % (job["key"], last))


def main(url, workers, limit):
    manifest = json.loads(MANIFEST.read_text())
    manifest_sha = digest(MANIFEST)
    if digest(JOBS) != manifest["jobs_sha256"]:
        raise RuntimeError("Frozen job manifest mismatch")
    jobs = [json.loads(line) for line in JOBS.read_text().splitlines()]
    if len(jobs) != manifest["n_jobs"] or len({j["key"] for j in jobs}) != len(jobs):
        raise RuntimeError("Incomplete or duplicate frozen jobs")
    if limit:
        jobs = jobs[:limit]
    prior = [json.loads(line) for line in OUTPUT.read_text().splitlines()] if OUTPUT.exists() else []
    if any(r.get("protocol") != PROTOCOL or r.get("manifest_sha256") != manifest_sha for r in prior):
        raise RuntimeError("Prior rows use another protocol or manifest")
    done = {r["key"] for r in prior}
    if len(done) != len(prior):
        raise RuntimeError("Duplicate prior rows")
    todo = [job for job in jobs if job["key"] not in done]
    provenance = {"protocol": PROTOCOL, "model": MODEL, "revision": REVISION,
                  "manifest_sha256": manifest_sha, "jobs_sha256": digest(JOBS),
                  "runner_sha256": digest(__file__), "endpoint": url,
                  "choice_protocol": "vLLM guided_choice A..O",
                  "packages": {name: importlib.metadata.version(name)
                               for name in ("vllm", "torch", "transformers")}}
    if PROVENANCE.exists():
        if json.loads(PROVENANCE.read_text()) != provenance:
            raise RuntimeError("Server provenance changed")
    else:
        PROVENANCE.write_text(json.dumps(provenance, indent=2) + "\n")
    lock = threading.Lock()
    started = time.monotonic()
    completed = len(done)
    with OUTPUT.open("a") as out, ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(request_one, url, job, manifest_sha): job["key"] for job in todo}
        for future in as_completed(futures):
            row = future.result()
            with lock:
                out.write(json.dumps(row) + "\n")
                out.flush()
                completed += 1
                if completed % 100 == 0 or completed == len(jobs):
                    print("reader %d/%d elapsed=%.1fs" %
                          (completed, len(jobs), time.monotonic() - started), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8108")
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    main(args.url, args.workers, args.limit)
