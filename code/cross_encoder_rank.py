"""Paired retrieval sensitivity using a pinned MS MARCO cross-encoder.

The ranker was trained for relevance, not on these Mind2Web training examples.
It is not the trained MindAct ranker and is not claimed to be optimal for HTML.
The query is the same step sentence used by the original MiniLM retriever.
No gold labels enter scoring. Candidate pools, top-k=15, and document ordering
match run_m2w.py. This evaluates retrieval, not downstream LLM grounding.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import time

import run_m2w as M

MODEL = "cross-encoder/ms-marco-MiniLM-L12-v2"
REVISION = "7b0235231ca2674cb8ca8f022859a6eba2b1c968"
ROOT = Path(__file__).resolve().parents[1]


def rank(candidates, scores, k=15):
    order = sorted(range(len(candidates)), key=lambda i: (-scores[i], i))
    short = [candidates[i] for i in sorted(order[:k])]
    top = candidates[order[0]] if order else None
    return {"top1_mark": top["mark"] if top else None,
            "top1_hit": bool(top and top["hit"]),
            "gold_in_topk": any(c["hit"] for c in short),
            "gold_in_cands": any(c["hit"] for c in candidates),
            "n_cands": len(candidates), "shortlist_marks": [c["mark"] for c in short]}


class Scorer:
    def __init__(self, device, batch_size):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch = torch
        torch.manual_seed(0)
        torch.set_num_threads(4)
        self.device, self.batch_size = device, batch_size
        self.tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            MODEL, revision=REVISION, use_safetensors=True, trust_remote_code=False).to(device).eval()
        self.db = sqlite3.connect(ROOT / "results/cross_encoder_scores.sqlite")
        self.db.execute("CREATE TABLE IF NOT EXISTS scores (key TEXT PRIMARY KEY, score REAL NOT NULL)")

    def scores(self, query, texts):
        keys = [hashlib.sha256(json.dumps([MODEL, REVISION, self.device, "fp32", 512, query, t]).encode()).hexdigest() for t in texts]
        found, missing = {}, {}
        for key, text in zip(keys, texts):
            row = self.db.execute("SELECT score FROM scores WHERE key=?", (key,)).fetchone()
            if row is not None:
                found[key] = row[0]
            else:
                missing[key] = text
        items = list(missing.items())
        for start in range(0, len(items), self.batch_size):
            batch = items[start:start + self.batch_size]
            features = self.tok([query] * len(batch), [t for _, t in batch], padding=True,
                                truncation=True, max_length=512, return_tensors="pt").to(self.device)
            with self.torch.inference_mode():
                values = self.model(**features).logits.reshape(-1).cpu().tolist()
            for (key, _), value in zip(batch, values):
                found[key] = float(value)
                self.db.execute("INSERT OR REPLACE INTO scores VALUES (?, ?)", (key, float(value)))
            self.db.commit()
        return [found[key] for key in keys]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intents", choices=["quoted", "lf2"], default="quoted")
    parser.add_argument("--device", choices=["cpu", "mps"], default="mps")
    parser.add_argument("--limit", type=int, default=0, help="Smoke check only; zero means all steps")
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    suffix = "" if args.intents == "quoted" else "_lf2"
    comp = {r["sid"]: r for r in M.load_jsonl(str(ROOT / f"results/m2w_compiled{suffix}.jsonl")) if r.get("query")}
    output = ROOT / f"results/cross_encoder_{args.intents}_{args.device}.jsonl"
    done = {(r["sid"], r["op"]) for r in M.load_jsonl(str(output))}
    scorer = Scorer(args.device, args.batch_size)
    index = [r for r in M.index() if r["sid"] in comp and
             (ROOT / "data/m2w_views" / (r["sid"] + ".json.gz")).exists()]
    print("eligible steps", len(index), "of indexed", len(M.index()), flush=True)
    if args.limit:
        index = index[:args.limit]
    start = time.monotonic()
    with output.open("a") as f:
        for i, r in enumerate(index):
            with gzip.open(ROOT / "data/m2w_views" / (r["sid"] + ".json.gz"), "rt") as src:
                rec = json.load(src)
            for op, v in rec["variants"].items():
                if (r["sid"], op) in done or (op != "BASE" and not any(v["applied"].values())):
                    continue
                grounded = {}
                for view in ["ax", "mindact", "rawdom"]:
                    pool, key = (v["ax"], "rep") if view == "ax" else (v["dom"], view)
                    scores = scorer.scores(comp[r["sid"]]["query"], [c[key] for c in pool])
                    grounded[view] = rank(pool, scores)
                row = {"sid": r["sid"], "task_id": r["task_id"], "op": op,
                       "frontier": v["ax_sig"] == rec["variants"]["BASE"]["ax_sig"],
                       "model": MODEL, "revision": REVISION, "device": args.device,
                       "intents": args.intents, "query_context": "step-only", "g": grounded}
                f.write(json.dumps(row) + "\n")
                f.flush()
            print(f"{i + 1}/{len(index)} steps; elapsed={time.monotonic() - start:.1f}s", flush=True)
    scorer.db.close()


if __name__ == "__main__":
    main()
