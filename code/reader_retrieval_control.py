"""Same-reader comparison of MiniLM and cross-encoder candidate retrieval.

All quoted-query steps/applied operators/three views, both retrievers. Rerun both
cells with the same cached MLX Qwen-7B model. Historical AWQ grounding results
are not pooled with this replication. Choices A..O are one token each, avoiding
the unequal token lengths of Qwen's numeric choices 1..15. Predictions are the
argmax of first-token logits restricted to those letters, with no gold in prompts.
"""
import argparse
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sqlite3
import string
import time

import numpy as np
import run_m2w as M
import cross_encoder_rank as CE
from verifier_factorial import MODELS, digest, text_digest

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL="quoted-retrieval-reader-mlx-letters-v2"
MANIFEST=ROOT/"results/reader_retrieval_manifest.json"
JOBS=ROOT/"results/reader_retrieval_jobs.jsonl"
EMBED_NAME="sentence-transformers/all-MiniLM-L6-v2"
EMBED_REV="1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
LETTERS=string.ascii_uppercase[:15]


def model_path(name,revision):
    path=Path.home()/".cache/huggingface/hub"/("models--"+name.replace("/","--"))/"snapshots"/revision
    if not path.is_dir():raise FileNotFoundError(path)
    return path


def reader_prompt(task,query,reps):
    elements="\n".join(f"{LETTERS[i]}. {rep[:300]}" for i,rep in enumerate(reps))
    return (f"You are operating a web page. Choose the element to act on for the current step.\n"
            f"Task: {task}\nStep: {query}\nElements:\n{elements}\n"
            "Reply with the letter of the single best element.")


def ce_shortlist(db,query,pool,repkey,record):
    """Recover candidate *indices* when several AX nodes share a DOM marker.
    A DOM marker is not a unique AX representation. Re-rank the saved scores
    instead of collapsing candidates in a marker-keyed dictionary.
    """
    if len({c["mark"] for c in pool})==len(pool):
        bymark={c["mark"]:c for c in pool}
        return [bymark[m] for m in record["shortlist_marks"]]
    scores=[]
    for c in pool:
        key=text_digest(json.dumps([CE.MODEL,CE.REVISION,"mps","fp32",512,query,c[repkey]]))
        saved=db.execute("SELECT score FROM scores WHERE key=?",(key,)).fetchone()
        if saved is None:raise RuntimeError("Missing cross-encoder score for duplicate-marker pool")
        scores.append(saved[0])
    order=sorted(range(len(pool)),key=lambda i:(-scores[i],i))[:15]
    short=[pool[i] for i in sorted(order)]
    if [c["mark"] for c in short]!=record["shortlist_marks"]:
        raise RuntimeError("Reconstructed CE shortlist does not match recorded order")
    return short


class Embedder:
    def __init__(self):
        import torch
        from transformers import AutoModel,AutoTokenizer
        self.torch=torch;self.device="mps";torch.set_num_threads(2);torch.manual_seed(0)
        path=model_path(EMBED_NAME,EMBED_REV)
        self.tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        self.model=AutoModel.from_pretrained(path,local_files_only=True,trust_remote_code=False,use_safetensors=True).to(self.device).eval()
        self.cache={}
        self.db=sqlite3.connect(ROOT/"results/reader_retrieval_embeddings.sqlite")
        self.db.execute("CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, value BLOB NOT NULL)")

    def encode(self,texts):
        torch=self.torch
        keys=[text_digest(json.dumps([EMBED_NAME,EMBED_REV,"mps-fp32-mean256",t])) for t in texts]
        missing={}
        for key,text in zip(keys,texts):
            if key in self.cache:continue
            row=self.db.execute("SELECT value FROM embeddings WHERE key=?",(key,)).fetchone()
            if row:self.cache[key]=np.frombuffer(row[0],dtype=np.float32)
            else:missing[key]=text
        items=list(missing.items())
        for start in range(0,len(items),64):
            batch=items[start:start+64]
            features=self.tok([t for _,t in batch],padding=True,truncation=True,max_length=256,return_tensors="pt").to(self.device)
            with torch.inference_mode():
                hidden=self.model(**features).last_hidden_state
                mask=features["attention_mask"].unsqueeze(-1).float()
                values=torch.nn.functional.normalize((hidden*mask).sum(1)/mask.sum(1).clamp(min=1e-9),dim=-1).cpu().numpy()
            for (key,_),value in zip(batch,values):
                self.cache[key]=value
                self.db.execute("INSERT OR REPLACE INTO embeddings VALUES (?,?)",(key,value.tobytes()))
            self.db.commit()
        values=np.stack([self.cache[k] for k in keys])
        if len(self.cache)>100000:self.cache.clear()
        return values

    def shortlist(self,query,pool,repkey):
        if not pool:return []
        embeddings=self.encode([query]+[c[repkey] for c in pool])
        scores=embeddings[1:]@embeddings[0]
        order=sorted(range(len(pool)),key=lambda i:(-float(scores[i]),i))[:15]
        return [pool[i] for i in sorted(order)]


def prepare():
    inputs=["results/cross_encoder_quoted_mps.jsonl","results/m2w_compiled.jsonl","data/m2w_index.jsonl"]
    hashes={p:digest(ROOT/p) for p in inputs}
    if MANIFEST.exists():
        manifest=json.loads(MANIFEST.read_text())
        if manifest["inputs"]!=hashes or manifest["jobs_sha256"]!=digest(JOBS):
            raise RuntimeError("Frozen reader inputs changed")
        return manifest
    ce={(r["sid"],r["op"]):r for r in M.load_jsonl(str(ROOT/inputs[0]))}
    comp={r["sid"]:r["query"] for r in M.load_jsonl(str(ROOT/inputs[1])) if r.get("query")}
    idx={r["sid"]:r for r in M.index()}
    paths={p.name[:-8]:p for p in (ROOT/"data/m2w_views").glob("*.json.gz") if p.name[:-8] in comp}
    view_hashes={sid:digest(path) for sid,path in paths.items()}
    prep_path=ROOT/"results/reader_retrieval_preparation.json"
    prep={"protocol":PROTOCOL,"inputs":hashes,"view_file_sha256":view_hashes,"code_sha256":digest(__file__)}
    if prep_path.exists():
        if json.loads(prep_path.read_text())!=prep:raise RuntimeError("Preparation provenance changed")
    else:
        if JOBS.exists():raise FileExistsError("Untracked incomplete preparation; inspect before resuming")
        with prep_path.open("x") as out:json.dump(prep,out,indent=2)
    previous=M.load_jsonl(str(JOBS));done={r["key"] for r in previous}
    if len(done)!=len(previous):raise RuntimeError("Duplicate prepared jobs")
    embedder=Embedder();count=len(done);expected=set()
    ce_db=sqlite3.connect(f"file:{ROOT/'results/cross_encoder_scores.sqlite'}?mode=ro",uri=True)
    try:
        with JOBS.open("a") as out:
            for i,(sid,path) in enumerate(sorted(paths.items())):
                rec=json.load(gzip.open(path,"rt"))
                for op,v in rec["variants"].items():
                    if op!="BASE" and not any(v["applied"].values()):continue
                    expected.add((sid,op))
                    if (sid,op) not in ce:raise RuntimeError("Cross-encoder incomplete")
                    for view in ("ax","mindact","rawdom"):
                        jobkeys={r:"|".join([sid,op,view,r]) for r in ("minilm","cross_encoder")}
                        if all(k in done for k in jobkeys.values()):continue
                        pool,repkey=(v["ax"],"rep") if view=="ax" else (v["dom"],view)
                        ce_short=ce_shortlist(ce_db,comp[sid],pool,repkey,ce[(sid,op)]["g"][view])
                        shortlists={"minilm":embedder.shortlist(comp[sid],pool,repkey),"cross_encoder":ce_short}
                        for retriever,short in shortlists.items():
                            if jobkeys[retriever] in done:continue
                            prompt=reader_prompt(idx[sid]["task"],comp[sid],[c[repkey] for c in short])
                            row={"key":"|".join([sid,op,view,retriever]),"sid":sid,"op":op,"view":view,"retriever":retriever,
                                 "task_id":idx[sid]["task_id"],"frontier":v["ax_sig"]==rec["variants"]["BASE"]["ax_sig"],
                                 "prompt":prompt,"prompt_sha256":text_digest(prompt),"n_cands":len(pool),
                                 "shortlist":[{k:c[k] for k in ("mark","hit","unit")} for c in short],
                                 "gold_in_topk":any(c["hit"] for c in short)}
                            out.write(json.dumps(row)+"\n");count+=1
                out.flush()
                print(f"prepared {i+1}/{len(paths)} steps, {count} reader jobs",flush=True)
    finally:
        embedder.db.close()
        ce_db.close()
    if expected!=set(ce):raise RuntimeError("Unexpected cross-encoder rows")
    manifest={"protocol":PROTOCOL,"inputs":hashes,"view_file_sha256":view_hashes,"jobs_sha256":digest(JOBS),
              "n_jobs":count,"n_steps":len(paths),"reader":MODELS["7b"],"embedding_model":[EMBED_NAME,EMBED_REV],
              "embedding_backend":"MPS fp32, mean pooling, length256, normalized",
              "choice_protocol":"single-token A..O argmax; same prompt/backend for both retrieval conditions",
              "scope":"all applied quoted-query operators, all three views, same pools, top15 document order",
              "max_tokens":8192,"prefill_chunk":512,"not_preregistered":True}
    with MANIFEST.open("x") as out:json.dump(manifest,out,indent=2)
    return manifest


def run(limit=0):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.models.cache import make_prompt_cache
    manifest=json.loads(MANIFEST.read_text());sha=digest(MANIFEST)
    if manifest["jobs_sha256"]!=digest(JOBS):raise RuntimeError("Job manifest checksum mismatch")
    name,revision=MODELS["7b"];path=model_path(name,revision)
    hashes={p.name:digest(p) for p in sorted(path.iterdir()) if p.suffix in (".json",".safetensors",".jinja")}
    provenance={"protocol":PROTOCOL,"model":name,"revision":revision,"model_files_sha256":hashes,"manifest_sha256":sha,
                "code_sha256":digest(__file__),"packages":{k:importlib.metadata.version(k) for k in ("mlx","mlx-lm","transformers","torch")}}
    provpath=ROOT/"results/reader_retrieval_provenance.json"
    if provpath.exists():
        if json.loads(provpath.read_text())!=provenance:raise RuntimeError("Provenance changed")
    else:
        with provpath.open("x") as out:json.dump(provenance,out,indent=2)
    model,tokenizer=load(str(path),tokenizer_config={"local_files_only":True},trust_remote_code=False)
    mx.random.seed(0)
    ids=[tokenizer.encode(c,add_special_tokens=False) for c in LETTERS]
    if any(len(t)!=1 for t in ids):raise RuntimeError("Choice labels not single-token")
    ids=[t[0] for t in ids]
    output=ROOT/"results/reader_retrieval_control.jsonl"
    prior=M.load_jsonl(str(output))
    if any(r["manifest_sha256"]!=sha for r in prior):raise RuntimeError("Prior rows from another manifest")
    done={r["key"] for r in prior}
    if len(done)!=len(prior):raise RuntimeError("Duplicate rows")
    cache=sqlite3.connect(ROOT/"results/reader_retrieval_predictions.sqlite")
    cache.execute("CREATE TABLE IF NOT EXISTS picks (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    started=time.monotonic()
    try:
        with JOBS.open() as source,output.open("a") as out:
            for i,line in enumerate(source):
                if limit and i>=limit:break
                job=json.loads(line)
                if job["key"] in done:continue
                row={k:v for k,v in job.items() if k not in ("prompt","shortlist")}
                row["manifest_sha256"]=sha
                short=job["shortlist"]
                if not short:
                    row.update(mark=None,unit=None,hit=False,n_tokens=0,empty_pool=True)
                else:
                    cachekey=text_digest(json.dumps([name,revision,PROTOCOL,job["prompt_sha256"],len(short)]))
                    saved=cache.execute("SELECT value FROM picks WHERE key=?",(cachekey,)).fetchone()
                    if saved:answer=json.loads(saved[0])
                    else:
                        tokens=tokenizer.apply_chat_template([{"role":"user","content":job["prompt"]}],tokenize=True,add_generation_prompt=True)
                        if len(tokens)>manifest["max_tokens"]:raise RuntimeError("Context too long; no truncation allowed")
                        kv=make_prompt_cache(model);seq=mx.array(tokens)
                        while seq.size>1:
                            n=min(manifest["prefill_chunk"],seq.size-1)
                            model(seq[:n][None],cache=kv);mx.eval([c.state for c in kv]);seq=seq[n:]
                        logits=model(seq[None],cache=kv)[0,-1].astype(mx.float32)
                        allowed=logits[mx.array(ids[:len(short)])]
                        pick=int(mx.argmax(allowed))
                        mass=mx.exp(mx.logsumexp(allowed)-mx.logsumexp(logits));mx.eval(mass)
                        answer={"choice_index":pick,"n_tokens":len(tokens),"choice_mass":float(mass)}
                        cache.execute("INSERT INTO picks VALUES (?,?)",(cachekey,json.dumps(answer)));cache.commit()
                        del kv,seq,logits,allowed,mass;mx.clear_cache()
                    chosen=short[answer["choice_index"]]
                    row.update(answer,mark=chosen["mark"],unit=chosen["unit"],hit=chosen["hit"],cache_hit=bool(saved))
                out.write(json.dumps(row)+"\n");out.flush()
                if i%20==0:print(f"reader {i+1}/{manifest['n_jobs']} elapsed={time.monotonic()-started:.1f}s",flush=True)
    finally:
        cache.close()


if __name__=="__main__":
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--prepare",action="store_true");p.add_argument("--limit",type=int,default=0)
    args=p.parse_args()
    if args.prepare:
        manifest=prepare();print(json.dumps({k:v for k,v in manifest.items() if k!="view_file_sha256"},indent=2))
    else:run(args.limit)
