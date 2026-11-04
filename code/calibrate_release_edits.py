"""Leave-one-route-out DOM-edit frequency calibration on the acquired release.

This extends the original synthetic family with empirically observed attribute
edits and CSSOM serialization. It is not the original ATTR scramble operator.
Fit on other routes only, use old DOM attributes to define opportunities, and
never use gold targets or grounding outcomes in fitting/sampling. Route folds
within ONE commit pair do not give independent release-level validation.

Stylesheets, text edits and structural changes are explicitly unmodeled. Only
routes with identical body element paths can supply aligned calibration atoms;
all skipped routes and uncovered edit counts are retained in the manifest.
"""
from collections import Counter, defaultdict
import copy
import gzip
import hashlib
import json
import re

from axtree import AXEngine
from capture_reprobreak import OUT, ROOT
import pages

DEST = ROOT / "data/external/reprobreak_calibrated"
PROTOCOL = "loo-route-attribute-frequency-v1"
SEEDS = [0,1,2,3,4]


def elements(root):
    return {pages.abs_xpath(e):e for e in root.xpath("//body | //body//*") if isinstance(e.tag,str)}


def allowed_attribute(name):
    return name not in pages.META_ATTRS and not name.startswith("_ng") and bool(re.fullmatch(r"[a-zA-Z_:][a-zA-Z0-9_.:-]*",name))


def bucket(tag,attr,value):
    if attr == "style" and value is not None:
        value = re.sub(r"-?\d+(?:\.\d+)?", "NUMBER", value)
    return json.dumps([tag,attr,value],separators=(",",":"))


def action(attr,old,new,cssom):
    if new is None:
        return ["remove"]
    if attr == "style":
        # No style-value changes are silently called harmless serialization.
        if cssom == new:
            return ["cssom"]
        return None
    if attr == "data-key" and re.fullmatch(r"option_\d+",new):
        return ["option_key"]
    if attr == "class" and old is not None:
        # Keep exact ordered replacement as the empirically learned template.
        return ["set",new]
    return ["set",new]


def uniform(*parts):
    h=hashlib.sha256(json.dumps(parts,separators=(",",":")).encode()).digest()
    return int.from_bytes(h[:8],"big")/2**64


def apply(root,route,seed,rates,cssom):
    edits=[]
    attrs=sorted({json.loads(k)[1] for k in rates})
    for path,el in elements(root).items():
        original=dict(el.attrib)
        for attr in attrs:
            key=bucket(el.tag,attr,original.get(attr))
            if key not in rates:
                continue
            choices=rates[key]
            threshold=uniform(PROTOCOL,route,seed,path,attr)
            cumulative=0.
            for a,p in choices:
                cumulative+=p
                if threshold>=cumulative:
                    continue
                previous=el.get(attr)
                if a[0]=="remove":
                    el.attrib.pop(attr,None)
                elif a[0]=="cssom":
                    el.set(attr,cssom[el.get("data-mid")])
                elif a[0]=="option_key":
                    el.set(attr,"option_"+str(int(uniform(route,seed,path,"key")*1000000)))
                elif a[0]=="set":
                    el.set(attr,a[1])
                else:
                    raise ValueError(a)
                if el.get(attr)!=previous:
                    edits.append({"path":path,"attribute":attr,"action":a[0]})
                break
    return edits


def main():
    DEST.mkdir(exist_ok=True)
    manifest_path=ROOT/"results/reprobreak_edit_calibration.json"
    if manifest_path.exists():
        raise FileExistsError("Calibration manifest already frozen; use a new protocol/version instead of overwriting")
    engine=AXEngine(viewport={"width":1200,"height":1020})
    routes={}; exclusions=[]
    try:
        for p in sorted(OUT.glob("*.json.gz")):
            rec=json.load(gzip.open(p,"rt")); route=rec["route"]
            if any("error" in v for v in rec["versions"].values()):
                exclusions.append({"route":route,"reason":"capture_failed"}); continue
            htmls={k:gzip.open(OUT/v["file"],"rt").read() for k,v in rec["versions"].items()}
            roots={k:pages.parse(v) for k,v in htmls.items()}; maps={k:elements(v) for k,v in roots.items()}
            if set(maps["old"])!=set(maps["new"]):
                exclusions.append({"route":route,"reason":"body_path_sets_differ",
                                   "unmatched_paths":len(set(maps["old"])^set(maps["new"]))}); continue
            page=engine.ctx.new_page()
            try:
                page.set_content(htmls["old"],wait_until="domcontentloaded")
                cssom=page.evaluate("() => Object.fromEntries(Array.from(document.querySelectorAll('[data-mid]')).map(e=>[e.getAttribute('data-mid'),e.style.cssText]))")
            finally:
                page.close()
            changed=[]; uncovered=Counter(); counts=Counter()
            for path,old in maps["old"].items():
                new=maps["new"][path]
                if (old.text or "")!=(new.text or "") or (old.tail or "")!=(new.tail or ""):
                    uncovered["text_or_tail_changed"]+=1
                for attr in sorted(set(old.attrib)|set(new.attrib)):
                    if attr in pages.META_ATTRS or attr.startswith("_ng"):
                        continue
                    before,after=old.get(attr),new.get(attr)
                    if before==after:
                        continue
                    counts[attr]+=1
                    if not allowed_attribute(attr):
                        uncovered["unsupported_attribute_name"]+=1;continue
                    a=action(attr,before,after,cssom.get(old.get("data-mid")))
                    if a is None:
                        uncovered["style_value_or_non_cssom_change"]+=1;continue
                    changed.append({"bucket":bucket(old.tag,attr,before),"action":a,"path":path})
            routes[route]={"roots":roots,"html":htmls,"cssom":cssom,"changed":changed,
                           "uncovered":dict(uncovered),"counts":dict(counts),
                           "body_elements":len(maps["old"])}
    finally:
        engine.close()
    # The evaluation target list supplies only which routes to generate, never fitting labels.
    validation=json.loads((ROOT/"results/reprobreak_initial_validation.json").read_text())
    evaluation_routes=sorted({r["route"] for r in validation["targets"]})
    output={"protocol":PROTOCOL,"seeds":SEEDS,"n_commit_pairs":1,
            "unit":"attribute opportunities within tag/old-value buckets, fitted on other routes",
            "retrospective":True,"unmodeled":["stylesheets and external resources","DOM structural changes","text/tail changes","Angular internal _ng attributes"],
            "route_exclusions":exclusions,"measured_routes":{},"folds":{},"synthetic_files":[]}
    for route,r in routes.items():
        output["measured_routes"][route]={"body_elements":r["body_elements"],"attribute_edit_counts":r["counts"],
            "modeled_attribute_edits":len(r["changed"]),"uncovered":r["uncovered"],
            "input_sha256":{k:hashlib.sha256(h.encode()).hexdigest() for k,h in r["html"].items()}}
    for heldout in evaluation_routes:
        if heldout not in routes:
            raise RuntimeError("Evaluation route cannot be structurally aligned: "+heldout)
        donors={k:v for k,v in routes.items() if k!=heldout}
        transitions=defaultdict(Counter)
        for r in donors.values():
            for edit in r["changed"]:
                transitions[edit["bucket"]][json.dumps(edit["action"])]+=1
        opportunities=Counter();attrs=sorted({json.loads(k)[1] for k in transitions})
        for r in donors.values():
            for el in elements(r["roots"]["old"]).values():
                for attr in attrs:
                    opportunities[bucket(el.tag,attr,el.get(attr))]+=1
        rates={k:[[json.loads(a),n/opportunities[k]] for a,n in sorted(v.items())] for k,v in sorted(transitions.items())}
        assert all(sum(p for _,p in x)<=1+1e-12 for x in rates.values())
        output["folds"][heldout]={"donor_routes":sorted(donors),"rates":rates,
            "train_modeled_edits":sum(sum(v.values()) for v in transitions.values()),
            "heldout_edit_buckets_unseen":sum(e["bucket"] not in rates for e in routes[heldout]["changed"])}
        r=routes[heldout]
        for seed in SEEDS:
            root=copy.deepcopy(r["roots"]["old"])
            edits=apply(root,heldout,seed,rates,r["cssom"])
            html=pages.serialise(root);name=f"{heldout.lstrip('/')}_seed{seed}.html.gz"
            with gzip.open(DEST/name,"wt") as f:f.write(html)
            output["synthetic_files"].append({"route":heldout,"seed":seed,"file":name,
                "sha256":hashlib.sha256(html.encode()).hexdigest(),"n_edits":len(edits),
                "edit_counts":dict(Counter(e["attribute"] for e in edits))})
    with manifest_path.open("x") as f:json.dump(output,f,indent=2)
    print(json.dumps({"calibration_routes":len(routes),"excluded_routes":exclusions,
                      "evaluation_routes":len(evaluation_routes),"synthetic_pages":len(output["synthetic_files"]),
                      "real_modeled_edits":sum(len(r["changed"]) for r in routes.values()),
                      "uncovered":dict(sum((Counter(r["uncovered"]) for r in routes.values()),Counter()))},indent=2))


if __name__=="__main__":
    main()
