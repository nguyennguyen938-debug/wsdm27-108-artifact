"""Post-hoc, single-attribute-family reversions of synthetic AX mismatches.
Diagnostic only: never modifies the frozen calibration or measured outcomes.
One deterministic first failing seed per route, with all changed families tested.
"""
import copy
from collections import Counter
import difflib
import gzip
import json

from axtree import AXEngine
from capture_reprobreak import OUT,ROOT
from calibrate_release_edits import DEST
import pages
import views


def main():
    rows=[json.loads(l) for l in (ROOT/"results/reprobreak_calibrated_rows.jsonl").read_text().splitlines()]
    first={}
    for r in sorted(rows,key=lambda r:(r["route"],r["seed"])):
        if not r["frontier"]:first.setdefault(r["route"],r)
    results=[];engine=AXEngine(viewport={"width":1200,"height":1020})
    try:
        for route,r in first.items():
            record=json.load(gzip.open(OUT/(route[1:]+".json.gz"),"rt"))
            oldhtml=gzip.open(OUT/record["versions"]["old"]["file"],"rt").read()
            old=pages.parse(oldhtml);oldmarks=pages.by_mid(old)
            html=gzip.open(DEST/f"{route[1:]}_seed{r['seed']}.html.gz","rt").read()
            root=pages.parse(html)
            base=record["versions"]["old"]["frozen_ax"]
            current=views.ax_view(engine.ax(html))
            differences=Counter()
            for mark,el in pages.by_mid(root).items():
                original=oldmarks[mark]
                for attr in set(el.attrib)|set(original.attrib):
                    if el.get(attr)!=original.get(attr):differences[attr]+=1
            result={"route":route,"seed":r["seed"],"original_nodes":len(base),"synthetic_nodes":len(current),
                    "changed_attributes":dict(differences),"single_family_reversions":{}}
            a=[json.dumps(n,sort_keys=True) for n in base];b=[json.dumps(n,sort_keys=True) for n in current]
            result["first_diff_opcodes"]=[list(x) for x in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if x[0]!="equal"][:8]
            for attr in sorted(differences):
                restored=copy.deepcopy(root)
                for mark,el in pages.by_mid(restored).items():
                    value=oldmarks[mark].get(attr)
                    if value is None:el.attrib.pop(attr,None)
                    else:el.set(attr,value)
                av=views.ax_view(engine.ax(pages.serialise(restored)))
                result["single_family_reversions"][attr]={"restores_full_ax":views.ax_signature(av)==views.ax_signature(base),"nodes":len(av)}
            results.append(result)
            print(route,r["seed"],result["single_family_reversions"],flush=True)
    finally:
        engine.close()
    output={"scope":"First failing seed per route; post-hoc diagnostic, not calibration tuning",
            "caveat":"Reverting one family tests its conditional contribution in the presence of other edits, not a universal isolated main effect",
            "rows":results}
    (ROOT/"results/reprobreak_calibrated_ax_diagnosis.json").write_text(json.dumps(output,indent=2)+"\n")


if __name__=="__main__":main()
