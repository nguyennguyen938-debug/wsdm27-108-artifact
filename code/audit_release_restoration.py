"""Paired CSS-removal intervention on locally rendered release snapshots.

Separate from the Mind2Web capture/restoration discrepancy audit. Frozen DOMs
contain no executable scripts in either condition. Full capture CSS (embedded
stylesheets and inline styles) is the control; all such CSS is removed in the
intervention. This isolates CSS effects on these initial selector-matched
elements, not script effects, original Mind2Web pages, or later interactions.
"""
import gzip
import json
from collections import Counter

from axtree import AXEngine
from capture_reprobreak import OUT, ROOT
import pages
import views


def main():
    engine=AXEngine(viewport={"width":1200,"height":1020})
    results=[]
    try:
        for p in sorted(OUT.glob("*.json.gz")):
            record=json.load(gzip.open(p,"rt"))
            for version,v in record["versions"].items():
                if "error" in v:continue
                # Unique source-selector matches visible in the live capture.
                marks=sorted({r["mark"] for r in v["targets"].values() if r.get("eligible") and r.get("count")==1})
                if not marks:continue
                html=gzip.open(OUT/v["file"],"rt").read()
                root=pages.parse(html)
                for e in list(root.xpath('//style | //link[@rel="stylesheet"]')):
                    e.getparent().remove(e)
                for e in root.iter():
                    if isinstance(e.tag,str):e.attrib.pop("style",None)
                stripped=pages.serialise(root)
                cells={}
                for condition,source in (("css_preserved",html),("css_removed",stripped)):
                    page=engine.ctx.new_page()
                    try:
                        page.set_content(source,wait_until="domcontentloaded")
                        av=views.ax_view(engine.ax("",page=page)); candidates=views.ax_candidates(av)
                        dom=pages.parse(source)
                        measurements={}
                        for mark in marks:
                            if not mark.isdigit():raise ValueError("Unexpected nonnumeric capture marker")
                            loc=page.locator(f'[data-mid="{mark}"]')
                            measurements[mark]={"dom_absent":loc.count()==0,"visible":loc.count()==1 and loc.is_visible(),
                                "ax_reachable":any(views.hit(dom,c["mark"],[mark]) for c in candidates)}
                        cells[condition]=measurements
                    finally:
                        page.close()
                results.extend({"route":record["route"],"version":version,"mark":mark,
                                **{c:m[mark] for c,m in cells.items()}} for mark in marks)
    finally:
        engine.close()
    transitions=Counter()
    for r in results:
        before,after=r["css_preserved"],r["css_removed"]
        transitions["control_not_visible"]+=not before["visible"]
        transitions["css_removed_not_visible"]+=not after["visible"]
        transitions["visible_to_not_visible"]+=before["visible"] and not after["visible"]
        transitions["css_removed_dom_absent"]+=after["dom_absent"]
        transitions["ax_reachable_to_unreachable"]+=before["ax_reachable"] and not after["ax_reachable"]
        transitions["ax_unreachable_to_reachable"]+=not before["ax_reachable"] and after["ax_reachable"]
    out={"protocol":"release-css-intervention-v1","n_unique_route_version_elements":len(results),
         "n_route_version_pages":len({(r["route"],r["version"]) for r in results}),
         "counts":dict(transitions),"limitations":["One selected commit pair; unique elements are not independent releases",
             "Initial source-selector matches, not all validated cross-version gold pairs",
             "Both conditions freeze DOM and disable scripts; this does not estimate a script-removal effect",
             "This cannot causally explain the separate Mind2Web discrepancies"],"rows":results}
    (ROOT/"results/reprobreak_restoration_audit.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2))


if __name__=="__main__":
    main()
