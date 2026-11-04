"""Record geometry at the failed source-prefix assertion, without relaxing it."""
import json
from urllib.parse import urlsplit
from axtree import AXEngine
from capture_reprobreak import INIT, serve
from probe_reprobreak_menu_states import EXT, ROOT


def main():
    engine = AXEngine(viewport={"width":1200,"height":1020})
    rows = []
    try:
        for version in ("old","new"):
            with serve(EXT/f"angular-slickgrid-release2-{version}/docs") as url:
                ctx = engine.browser.new_context(java_script_enabled=True, viewport={"width":1200,"height":1020})
                allowed = urlsplit(url).netloc
                ctx.route("**/*", lambda r:r.continue_() if urlsplit(r.request.url).netloc == allowed else r.abort())
                ctx.add_init_script(INIT)
                page = ctx.new_page()
                try:
                    page.goto(url+"/#/basic",wait_until="networkidle")
                    for grid in ("grid1","grid2"):
                        loc = page.locator("#slickGridContainer-"+grid+" > .slickgrid-container")
                        rows.append({"version":version,"grid":grid,"geometry":loc.evaluate("""e=>{
                            const s=getComputedStyle(e),b=e.getBoundingClientRect();
                            return {rectHeight:b.height,cssHeight:s.height,boxSizing:s.boxSizing,
                                paddingTop:s.paddingTop,paddingBottom:s.paddingBottom,
                                borderTop:s.borderTopWidth,borderBottom:s.borderBottomWidth};
                        }""")})
                finally:
                    ctx.close()
    finally:
        engine.close()
    with (ROOT/"results/reprobreak_menu_prefix_geometry.json").open("x") as out:
        json.dump(rows,out,indent=2)
    print(json.dumps(rows,indent=2))


if __name__ == "__main__":
    main()
