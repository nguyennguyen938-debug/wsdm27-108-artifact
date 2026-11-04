"""Paired task-cluster analysis of all four matched verifier cells.
Reject incomplete or duplicate results; save no confirmatory forecast claims.
"""
import json
from pathlib import Path
import numpy as np
from scipy.stats import rankdata
from verifier_factorial import MANIFEST, MODELS, digest, prompt, text_digest

ROOT = Path(__file__).resolve().parents[1]
CELLS = [(size,context) for size in ("7b","32b") for context in ("chosen","full")]


def auc(y,p):
    npos = int(y.sum()); nneg = len(y)-npos
    if not npos or not nneg:
        return float("nan")
    return float((rankdata(p)[y].sum()-npos*(npos+1)/2)/(npos*nneg))


def metrics(y,p):
    return np.array([auc(y,p), np.mean((p>=.5)==y), np.mean((p-y)**2),
                     np.mean(p[y]<.5) if y.any() else np.nan,
                     np.mean(p[~y]>=.5) if (~y).any() else np.nan])


def interval(point, samples):
    finite = samples[np.isfinite(samples)]
    return [float(point) if np.isfinite(point) else None,
            *([float(x) for x in np.percentile(finite,[2.5,97.5])] if len(finite) else [None,None])]


def main():
    manifest = json.loads(MANIFEST.read_text()); sha = digest(MANIFEST)
    keys = {j["key"] for j in manifest["jobs"]}
    if len(keys) != len(manifest["jobs"]):
        raise RuntimeError("Duplicate manifest jobs")
    for path, checksum in manifest["inputs"].items():
        if digest(ROOT/path) != checksum:
            raise RuntimeError("Source input changed")
    jobs_by_key = {j["key"]: j for j in manifest["jobs"]}
    provenance = {}
    cells = {}
    for size in ("7b","32b"):
        provenance[size] = json.loads((ROOT/f"results/verifier_factorial_{size}_provenance.json").read_text())
        prov = provenance[size]
        if prov["manifest_sha256"] != sha or prov["source_sha256"] != digest(ROOT/"code/verifier_factorial.py"):
            raise RuntimeError("Runner provenance mismatch")
        records = [json.loads(l) for l in (ROOT/f"results/verifier_factorial_{size}.jsonl").read_text().splitlines()]
        pairs = {(r["key"],r["context"]) for r in records}
        expected = {(k,c) for k in keys for c in ("chosen","full")}
        if len(pairs)!=len(records) or pairs!=expected:
            raise RuntimeError(f"Incomplete or duplicate {size} run: {len(pairs)} of {len(expected)}")
        if any(r["manifest_sha256"]!=sha or r.get("error") for r in records):
            raise RuntimeError("Manifest mismatch or failed prompts; report/diagnose before analysis")
        for r in records:
            job = jobs_by_key[r["key"]]
            if (r["model"], r["revision"]) != MODELS[size] or r["size"] != size:
                raise RuntimeError("Model identity mismatch")
            if any(r[f] != job[f] for f in ("task_id", "op", "hit")):
                raise RuntimeError("Input/oracle mismatch")
            if r["prompt_sha256"] != text_digest(prompt(job, r["context"])):
                raise RuntimeError("Prompt checksum mismatch")
            values = [r[k] for k in ("p_yes", "yes_mass", "no_mass")]
            if not all(np.isfinite(v) and 0 <= v <= 1.00001 for v in values):
                raise RuntimeError("Invalid probability mass")
            mass = r["yes_mass"] + r["no_mass"]
            if not 0 < mass <= 1.00001 or abs(r["p_yes"] - r["yes_mass"]/mass) > 1e-6:
                raise RuntimeError("Inconsistent normalized answer mass")
            if not 0 < r["n_tokens"] <= manifest["max_tokens"]:
                raise RuntimeError("Invalid token count")
        for context in ("chosen","full"):
            cells[(size,context)]={r["key"]:r for r in records if r["context"]==context}
    for job in manifest["jobs"]:
        if any(r[job["key"]]["hit"]!=job["hit"] for r in cells.values()):
            raise RuntimeError("Oracle mismatch")
    output = {"protocol":manifest["protocol"],"manifest_sha256":sha,
              "source_results_sha256":{size:digest(ROOT/f"results/verifier_factorial_{size}.jsonl") for size in ("7b","32b")},
              "model_provenance":provenance,
              "design":"All 1092 saved first proposals, BASE/ALL; matched local MLX 4-bit backend and prompt stem",
              "bootstrap":"2000 shared task-cluster resamples, seed 20261008",
              "caveat":"Retrospective discrimination study, not repair-policy evaluation or externally committed forecasting", "groups":{}}
    labels = ("auc","accuracy_t05","brier","false_rejection_t05","false_acceptance_t05")
    for group in ("pooled","BASE","ALL"):
        jobs=[j for j in manifest["jobs"] if group=="pooled" or j["op"]==group]
        y=np.array([j["hit"] for j in jobs],dtype=bool)
        predictions=np.array([[cells[c][j["key"]]["p_yes"] for j in jobs] for c in CELLS])
        tasks=sorted({j["task_id"] for j in jobs})
        groups=[np.array([i for i,j in enumerate(jobs) if j["task_id"]==task]) for task in tasks]
        point=np.array([metrics(y,p) for p in predictions])
        rng=np.random.default_rng(20261008); boots=[]
        for _ in range(2000):
            ix=np.concatenate([groups[k] for k in rng.integers(len(tasks),size=len(tasks))])
            boots.append([metrics(y[ix],p[ix]) for p in predictions])
        boots=np.array(boots)
        result={"n":len(jobs),"n_tasks":len(tasks),"correct_proposals":int(y.sum()),"cells":{},"auc_contrasts":{}}
        for i,c in enumerate(CELLS):
            masses=[cells[c][j["key"]]["yes_mass"]+cells[c][j["key"]]["no_mass"] for j in jobs]
            result["cells"]["_".join(c)]={**{name:interval(point[i,k],boots[:,i,k]) for k,name in enumerate(labels)},
                "answer_mass_p05_p50_p95":np.percentile(masses,[5,50,95]).tolist()}
        for name,weights in {"context_at_7b":[-1,1,0,0],"context_at_32b":[0,0,-1,1],
                             "size_chosen":[-1,0,1,0],"size_full":[0,-1,0,1],
                             "size_context_interaction":[1,-1,-1,1]}.items():
            weights=np.array(weights)
            result["auc_contrasts"][name]=interval(point[:,0]@weights,boots[:,:,0]@weights)
        output["groups"][group]=result
    (ROOT/"results/verifier_factorial_summary.json").write_text(json.dumps(output,indent=2)+"\n")
    macros=[]
    for name,short in (("7b_chosen","SevenChosen"),("7b_full","SevenFull"),("32b_chosen","LargeChosen"),("32b_full","LargeFull")):
        p,lo,hi=output["groups"]["pooled"]["cells"][name]["auc"]
        macros.append("\\newcommand{\\fact%s}{%.2f [%.2f, %.2f]}\n" % (short,p,lo,hi))
        macros.append("\\newcommand{\\fact%sPoint}{%.3f}\n" % (short,p))
    p,lo,hi=output["groups"]["pooled"]["auc_contrasts"]["size_context_interaction"]
    macros.append("\\newcommand{\\factInteraction}{%.3f [%.3f, %.3f]}\n" % (p,lo,hi))
    macros.append("\\newcommand{\\factN}{%d}\n" % output["groups"]["pooled"]["n"])
    (ROOT.parent/"manuscript/factorial-numbers.tex").write_text("% Generated by analyze_verifier_factorial.py\n"+"".join(macros))
    print(json.dumps(output["groups"]["pooled"],indent=2))


if __name__=="__main__":
    main()
