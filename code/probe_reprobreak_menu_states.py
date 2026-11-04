"""Replay two explicit released menu-action chains from a second commit pair.

Selection: next-largest Angular-Slickgrid release pair (33 mined cases), first
two source-order cases in example01 (1169,1170). This is an instrumented
Playwright translation of that source prefix, not execution of all Cypress
tests or reproduction of all 33 cases. The mined locator is an anchor; the
actual action endpoint includes the released children() chain. Both are logged.
No external browser requests are allowed, and no live site is modified.
"""
from contextlib import ExitStack
import copy
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

from axtree import AXEngine
from capture_reprobreak import INIT, MARK_AND_FREEZE, serve
import pages
import views

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT/"data/external"
COMMITS = {"old": "79a6802b75b15effa6f1b9fbce30f57c36dd7559",
           "new": "b779ef14186481ebbd3ff32c1167729989feb3cf"}
OUT = EXT/"reprobreak_menu_states_v2"
RESULT = ROOT/"results/reprobreak_menu_states_v2.json"
SOURCE_FILE = "test/cypress/e2e/example01.cy.ts"
CASES = ((1169, "#slickGridContainer-grid1", 4, "Sort Descending"),
         (1170, "#grid2", 3, "Sort Ascending"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def menu_mapping(old, new):
    """Map same-path/tag/own-text/value nodes after removing the added wrapper.

    The rule is based on the released selector diff, never fitted to AX/model
    outcomes. Only the new slick-menu-command-list wrapper is removed from a
    COPY used to establish correspondence. The actual rendered tree is intact.
    Unmapped new nodes remain distinct, so missing mappings cannot certify AX.
    """
    normalized = copy.deepcopy(new)
    removed = []
    for e in list(normalized.iter()):
        if isinstance(e.tag, str) and "slick-menu-command-list" in e.get("class", "").split():
            removed.append(e.get("data-mid")); e.drop_tag()
    old_by_path = {pages.abs_xpath(e): e for e in old.iter() if isinstance(e.tag, str)}
    mapped = {}
    for e in normalized.iter():
        if not isinstance(e.tag, str) or e.get("data-mid") is None:
            continue
        prior = old_by_path.get(pages.abs_xpath(e))
        equal = prior is not None and (e.tag, pages.own_text(e), e.get("value")) == (prior.tag, pages.own_text(prior), prior.get("value"))
        mapped[e.get("data-mid")] = prior.get("data-mid") if equal else None
    for mark in removed:
        mapped[mark] = None
    actual = [m for m in mapped.values() if m is not None]
    if len(actual) != len(set(actual)):
        raise RuntimeError("Noninjective correspondence")
    return mapped, removed


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    require(not RESULT.exists(), "Output exists; inspect rather than overwrite")
    require(not OUT.exists(), "Partial capture exists; inspect before restarting")
    provenance = {"protocol": "source-prefix-menu-probe-v2-content-height", "code_sha256": sha(__file__),
                  "scope": "Two terminal action targets from first two mined cases in basic-grid source prefix; not full Cypress execution",
                  "selection": "Next-largest case-count pair in same public repository, first source-order example01 cases; no model/frontier outcome selection",
                  "n_pair_mined_cases": 33, "source_case_ids": [c[0] for c in CASES],
                  "mapping_rule": "Path/tag/own-text/value after unwrapping new slick-menu-command-list in correspondence copy only",
                  "versions": {}, "captures": {}}
    cases_path = EXT/"reprobreak/break_cases.jsonl"
    released = [json.loads(line) for line in cases_path.read_text().splitlines()]
    selected = {r["id"]:r for r in released if r["id"] in {c[0] for c in CASES}}
    require(len(selected) == len(CASES), "Missing released case")
    for case in selected.values():
        require(case["previous_sha"] == COMMITS["old"] and case["commit_sha"] == COMMITS["new"]
                and case["test_file_path"] == SOURCE_FILE, "Case/source provenance mismatch")
        require(case["old_locator"] == "cy.get('.slick-header-menu')"
                and case["new_locator"] == "cy.get('.slick-header-menu .slick-menu-command-list')",
                "Released locator differs from translated anchor")
    provenance["released_cases_sha256"] = sha(cases_path)
    provenance["released_cases"] = list(selected.values())
    for version, commit in COMMITS.items():
        folder = EXT/f"angular-slickgrid-release2-{version}"
        actual = subprocess.check_output(["git", "-C", str(folder), "rev-parse", "HEAD"], text=True).strip()
        require(actual == commit, "Wrong source revision")
        source = (folder/SOURCE_FILE).read_text()
        anchor = ".slick-header-menu" + (" .slick-menu-command-list" if version == "new" else "")
        require("cy.get('"+anchor+"')" in source, "Released anchor missing")
        for _, _, n, label in CASES:
            require(".children('.slick-menu-item:nth-of-type(%d)')" % n in source and label in source,
                    "Released action chain changed")
        require((folder/"docs/index.html").is_file(), "Production build missing")
        provenance["versions"][version] = {"commit": commit, "source_file": SOURCE_FILE,
            "source_sha256": sha(folder/SOURCE_FILE), "license_sha256": sha(folder/"LICENSE"),
            "package_sha256": sha(folder/"package.json"), "lock_sha256": sha(folder/"yarn.lock"),
            "build_files_sha256": {p.relative_to(folder/"docs").as_posix(): sha(p)
                for p in sorted((folder/"docs").rglob("*")) if p.is_file()}}
    OUT.mkdir(parents=True)
    engine = AXEngine(viewport={"width":1200,"height":1020})
    provenance["chromium"] = engine.version
    try:
        with ExitStack() as stack:
            urls = {v: stack.enter_context(serve(EXT/f"angular-slickgrid-release2-{v}/docs")) for v in COMMITS}
            for version in COMMITS:
                ctx = engine.browser.new_context(java_script_enabled=True, viewport={"width":1200,"height":1020})
                allowed = urlsplit(urls[version]).netloc; blocked = set()
                def intercept(req):
                    host = urlsplit(req.request.url).netloc
                    if host == allowed:
                        req.continue_()
                    else:
                        blocked.add(host); req.abort()
                ctx.route("**/*", intercept); ctx.add_init_script(INIT)
                page = ctx.new_page()
                try:
                    page.goto(urls[version]+"/#/basic", wait_until="networkidle", timeout=45000)
                    page.locator("#grid1 .slick-row").first.wait_for(state="visible", timeout=15000)
                    require("Example 1: Basic Grids" in page.locator("h2").inner_text(), "Source title assertion failed")
                    for grid in ("grid1", "grid2"):
                        box = page.locator("#slickGridContainer-"+grid).bounding_box()
                        require(box is not None and abs(box["width"]-800) < 1, "Source grid-width assertion failed")
                        # Cypress uses parseInt($el.height()), the content-box
                        # height, not the border-inclusive bounding rectangle.
                        height = page.locator("#slickGridContainer-"+grid+" > .slickgrid-container").evaluate("""e=>{
                            const s=getComputedStyle(e); let h=parseFloat(s.height);
                            if(s.boxSizing==='border-box') h-=parseFloat(s.paddingTop)+parseFloat(s.paddingBottom)+parseFloat(s.borderTopWidth)+parseFloat(s.borderBottomWidth);
                            return Math.trunc(h);
                        }""")
                        require(height == 225, "Source grid-height assertion failed")
                    titles = page.locator("#slickGridContainer-grid1 .slick-header-columns").locator(":scope > *").all_text_contents()
                    require([t.strip() for t in titles] == ["Title", "Duration (days)", "% Complete", "Start", "Finish", "Effort Driven"], "Source header assertion failed")
                    for case_id, grid, n, label in CASES:
                        column = page.locator(grid+" .slick-header-column").first
                        column.dispatch_event("mouseover")
                        button = column.locator(":scope > .slick-header-menu-button")
                        hidden_before_show = not button.is_visible()
                        if case_id == 1169:
                            require(hidden_before_show, "Source be.hidden assertion failed")
                        # Explicit translation of Cypress.$(...).show(), not a
                        # user-like hover. This intervention is logged.
                        button.evaluate("e => {e.style.display='block';}")
                        button.click()
                        anchor = ".slick-header-menu" + (" .slick-menu-command-list" if version == "new" else "")
                        endpoint = anchor+" > .slick-menu-item:nth-of-type(%d) > .slick-menu-content" % n
                        old_endpoint = ".slick-header-menu > .slick-menu-item:nth-of-type(%d) > .slick-menu-content" % n
                        target = page.locator(endpoint)
                        require(target.count() == 1 and target.is_visible() and label in target.inner_text(), "Released target assertion failed")
                        html = page.evaluate(MARK_AND_FREEZE)
                        live = views.ax_view(engine.ax("", page=page))
                        frozen = views.ax_view(engine.ax(html))
                        mark = target.get_attribute("data-mid")
                        name = f"{case_id}_{version}.html.gz"
                        with gzip.open(OUT/name, "wt") as dest:
                            dest.write(html)
                        provenance["captures"][f"{case_id}_{version}"] = {
                            "case_id":case_id, "version":version, "file":name,
                            "html_sha256":hashlib.sha256(html.encode()).hexdigest(),
                            "mark":mark, "tag":target.evaluate("e=>e.tagName.toLowerCase()"),
                            "text":target.inner_text().strip(), "endpoint":endpoint,
                            "old_anchor_count":page.locator(".slick-header-menu").count(),
                            "old_endpoint_count":page.locator(old_endpoint).count(),
                            "button_hidden_before_show":hidden_before_show,
                            "show_translation":"inline display:block after synthetic mouseover",
                            "live_frozen_pointed_ax_equal":views.ax_signature(live)==views.ax_signature(frozen),
                            "frozen_ax":frozen, "blocked_hosts":sorted(blocked)}
                        # Complete the same released action, then check its
                        # result before entering the second source test state.
                        target.click()
                        if case_id == 1169:
                            text = page.locator(".slick-row").first.locator(":scope > .slick-cell").first.inner_text()
                            require("Task 994" in text, "Source descending-sort assertion failed")
                            outcome = text.strip()
                        else:
                            first = page.locator("#grid2 .slick-row").all()
                            outcome = [row.locator(":scope > .slick-cell").first.inner_text().strip() for row in first[:5]]
                            require(outcome == ["Task 0", "Task 1", "Task 10", "Task 100", "Task 101"], "Source ascending-sort assertion failed")
                        provenance["captures"][f"{case_id}_{version}"]["post_action_assertion"] = outcome
                finally:
                    ctx.close()
        comparisons = []
        for case_id, _, _, _ in CASES:
            old, new = (provenance["captures"][f"{case_id}_{v}"] for v in ("old","new"))
            roots = {v:pages.parse(gzip.open(OUT/provenance["captures"][f"{case_id}_{v}"]["file"],"rt").read()) for v in COMMITS}
            correspondence, removed = menu_mapping(roots["old"], roots["new"])
            mapped = [{**r, "mark":correspondence.get(r["mark"]) or "UNMAPPED:"+r["mark"] if r["mark"] else None} for r in new["frozen_ax"]]
            oracle = correspondence.get(new["mark"]) == old["mark"] and (old["tag"],old["text"]) == (new["tag"],new["text"])
            eligible = oracle and all(r["live_frozen_pointed_ax_equal"] for r in (old,new)) and old["old_endpoint_count"] == 1 and new["old_endpoint_count"] == 0
            comparisons.append({"case_id":case_id, "oracle_agrees":oracle, "eligible":eligible,
                "old_mark":old["mark"], "new_mark":new["mark"],
                "pointed_ax_equal":views.ax_signature(old["frozen_ax"])==views.ax_signature(mapped),
                "unpointed_ax_equal":views.ax_signature(old["frozen_ax"],False)==views.ax_signature(new["frozen_ax"],False),
                "unmapped_new_dom":sum(m is None for m in correspondence.values()), "removed_mapping_only_wrappers":removed})
        provenance["comparisons"] = comparisons
        provenance["complete"] = True
    except Exception as error:
        provenance["complete"] = False
        provenance["error"] = type(error).__name__+": "+str(error)
        raise
    finally:
        engine.close()
        with RESULT.open("x") as dest:
            json.dump(provenance,dest,indent=2)
        print(json.dumps({k:v for k,v in provenance.items() if k not in ("captures","versions")},indent=2),flush=True)


if __name__ == "__main__":
    main()
