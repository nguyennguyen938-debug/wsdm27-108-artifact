"""Sample Mind2Web tasks and write normalised base pages.
Sampling: seed 0, at most 2 tasks per website, from train_0.json and train_10.json."""
import json, os, random, hashlib, sys
sys.path.insert(0, os.path.dirname(__file__))
from pages import normalise_mind2web

D = os.path.join(os.path.dirname(__file__), "..", "data")
OUT = os.path.join(D, "m2w_pages")
SEED, PER_SITE, MAX_TASKS = 0, 2, int(os.environ.get("MAX_TASKS", "80"))

def main():
    tasks = []
    for f in ("train_0.json", "train_10.json"):
        tasks += json.load(open(os.path.join(D, "mind2web", f)))
    rng = random.Random(SEED)
    tasks.sort(key=lambda t: t["annotation_id"]); rng.shuffle(tasks)
    seen, chosen = {}, []
    for t in tasks:
        if seen.get(t["website"], 0) >= PER_SITE: continue
        seen[t["website"]] = seen.get(t["website"], 0) + 1
        chosen.append(t)
        if len(chosen) >= MAX_TASKS: break
    os.makedirs(OUT, exist_ok=True)
    idx = []
    for t in chosen:
        for si, (a, rep) in enumerate(zip(t["actions"], t["action_reprs"])):
            pos = [c["backend_node_id"] for c in a["pos_candidates"]]
            if not pos: continue
            cands = pos + [c["backend_node_id"] for c in a["neg_candidates"]]
            html = normalise_mind2web(a["raw_html"], cands)
            name = "%s_%02d.html" % (t["annotation_id"], si)
            open(os.path.join(OUT, name), "w", encoding="utf-8").write(html)
            idx.append({"page": name, "task_id": t["annotation_id"], "step": si, "n_steps": len(t["actions"]),
                        "website": t["website"], "domain": t["domain"], "task": t["confirmed_task"],
                        "action_repr": rep, "prev_reprs": t["action_reprs"][:si], "op": a["operation"],
                        "pos": pos, "n_cand": len(cands), "sha256": hashlib.sha256(html.encode()).hexdigest()})
    with open(os.path.join(D, "m2w_index.jsonl"), "w") as f:
        for r in idx: f.write(json.dumps(r) + "\n")
    print("tasks", len(chosen), "websites", len(seen), "steps", len(idx))

if __name__ == "__main__":
    main()
