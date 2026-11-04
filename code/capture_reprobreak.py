"""Initial-state capture of the released Angular-Slickgrid commit pair.

This is not a replay of whole stateful Cypress tests. The manifest enumerates all
210 mined cases in the selected pair and every exclusion. It is an initial-state
coverage study until test-state replay is separately validated. Only loopback
requests are allowed. No third-party site/archive is contacted by the browser.
"""
import argparse
from collections import defaultdict
from contextlib import ExitStack, contextmanager
from functools import partial
import gzip
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import threading
from urllib.parse import urlsplit

from axtree import AXEngine
import views

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data/external"
OLD = "891007c696c55bd5ec2f85f58761cd8608623092"
NEW = "cb20cf6554c83808b1253928690aac06afd3bb39"
PROTOCOL = "initial-state-v2"
OUT = EXT / "reprobreak_snapshots" / PROTOCOL

INIT = '''(() => {
    let state=123456789;
    Math.random=()=>((state=(Math.imul(1664525,state)+1013904223)>>>0)/4294967296);
    const OriginalDate=Date, timestamp=1700000000000;
    class FixedDate extends OriginalDate {
        constructor(...args) { super(...(args.length ? args : [timestamp])); }
        static now() { return timestamp; }
    }
    window.Date=FixedDate;
})();'''

MARK_AND_FREEZE = r'''() => {
    const sheets=[];
    for (const sheet of document.styleSheets) {
        try { sheets.push(Array.from(sheet.cssRules).map(r=>r.cssText).join('\n')); }
        catch (e) { throw new Error('Unreadable stylesheet: '+sheet.href); }
    }
    for (const [i,e] of Array.from(document.querySelectorAll('*')).entries()) {
        e.setAttribute('data-mid', String(i));
        const b=e.getBoundingClientRect(), s=getComputedStyle(e);
        e.setAttribute('data-bbox', [b.x,b.y,b.width,b.height].join(','));
        if (b.width>0 && b.height>0 && s.visibility!=='hidden' && s.visibility!=='collapse')
            e.setAttribute('data-cand','1');
        if ('value' in e && ['INPUT','TEXTAREA','SELECT'].includes(e.tagName)) {
            if (e.tagName==='INPUT') e.setAttribute('value',e.value);
            if (e.tagName==='TEXTAREA') e.textContent=e.value;
        }
        if (e instanceof HTMLInputElement) {
            if(e.checked) e.setAttribute('checked',''); else e.removeAttribute('checked');
        }
        if (e instanceof HTMLOptionElement) {
            if(e.selected) e.setAttribute('selected',''); else e.removeAttribute('selected');
        }
    }
    const clone=document.documentElement.cloneNode(true);
    clone.querySelectorAll('script,link[rel="stylesheet"],style,base').forEach(e=>e.remove());
    clone.querySelectorAll('*').forEach(e=>{
        for(const a of Array.from(e.attributes)) if(a.name.startsWith('on')) e.removeAttribute(a.name);
    });
    const style=document.createElement('style'); style.textContent=sheets.join('\n');
    clone.querySelector('head').appendChild(style);
    return '<!DOCTYPE html>'+clone.outerHTML;
}'''


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def serve(folder):
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(folder)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def parse_selector(locator, source):
    """Interpret only a literal cy.get selector and one whitelisted row-height expression.
    Never eval mined source. Reject malformed/truncated expressions and chained commands.
    """
    m = re.fullmatch(r"cy\.get\((['\"`])(.*?)\1\)", locator, re.S)
    if not m:
        raise ValueError("unsupported_or_truncated_locator")
    selector = m[2]
    height = re.search(r"const GRID_ROW_HEIGHT\s*=\s*(\d+)\s*;", source)
    def replace(match):
        expr = match[1].strip()
        num = re.fullmatch(r"GRID_ROW_HEIGHT\s*\*\s*(\d+)", expr)
        if not num or not height:
            raise ValueError("unsupported_template_expression")
        return str(int(height[1]) * int(num[1]))
    return re.sub(r"\$\{([^}]+)\}", replace, selector)


def locate(page, selector):
    """Support the jQuery positional :nth(n) extension without executing jQuery code."""
    pieces = re.split(r":nth\((\d+)\)", selector)
    loc = page.locator(pieces[0])
    for i in range(1, len(pieces), 2):
        loc = loc.nth(int(pieces[i]))
        suffix = pieces[i + 1].strip()
        if suffix:
            loc = loc.locator(suffix)
    return loc


def describe_target(page, selector):
    loc = locate(page, selector)
    count = loc.count()
    if count != 1:
        return {"count": count, "eligible": False, "reason": "not_unique_in_initial_state"}
    info = loc.evaluate(r'''e => {
        const cell=e.closest('.slick-cell'), row=e.closest('.slick-row');
        const column=cell ? Array.from(cell.classList).find(x=>/^l[0-9]+$/.test(x)) : null;
        return {mark:e.getAttribute('data-mid'), tag:e.tagName.toLowerCase(),
                text:e.textContent.trim().replace(/\s+/g,' ').slice(0,200),
                role:e.getAttribute('role'), label:e.getAttribute('aria-label'),
                column, row_top:row ? row.style.top : null,
                id:e.id, class:e.className, style:e.getAttribute('style'),
                ancestors:Array.from((function*(n){while(n.parentElement){n=n.parentElement;yield n}})(e)).slice(0,6).map(n=>n.tagName.toLowerCase())};
    }''')
    return {"count": 1, "eligible": loc.is_visible(), **info}


def cases_by_route():
    cases = [json.loads(l) for l in (EXT / "reprobreak/break_cases.jsonl").read_text().splitlines()]
    selected = [c for c in cases if c["commit_sha"] == NEW]
    routes = defaultdict(list)
    for c in selected:
        source = (EXT / "angular-slickgrid-new" / c["test_file_path"]).read_text()
        found = re.findall(r"cy\.visit\(`\$\{Cypress\.config\('baseUrl'\)\}(/[^`]+)`\)", source)
        if len(set(found)) != 1:
            raise ValueError(f"Ambiguous initial route: {c['test_file_path']}")
        routes[found[0]].append(c)
    return routes, len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0, help="Smoke-test route limit; default all selected routes")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    routes, full_n = cases_by_route()
    selected_routes = sorted(routes)
    if args.limit:
        selected_routes = selected_routes[:args.limit]
    engine = AXEngine(viewport={"width": 1200, "height": 1020})
    records = []
    try:
        with ExitStack() as stack:
            urls = {v: stack.enter_context(serve(EXT / f"angular-slickgrid-{v}/docs")) for v in ("old", "new")}
            for route in selected_routes:
                dest = OUT / (route.lstrip("/") + ".json.gz")
                if dest.exists():
                    with gzip.open(dest, "rt") as f:
                        records.append(json.load(f))
                    continue
                record = {"route": route, "protocol": PROTOCOL, "chromium": engine.version,
                          "old_commit": OLD, "new_commit": NEW, "versions": {}, "cases": []}
                for version in ("old", "new"):
                    blocked = set()
                    ctx = engine.browser.new_context(java_script_enabled=True, viewport={"width": 1200, "height": 1020})
                    allowed = urlsplit(urls[version]).netloc
                    def route_request(req):
                        if urlsplit(req.request.url).netloc == allowed:
                            req.continue_()
                        else:
                            blocked.add(urlsplit(req.request.url).netloc)
                            req.abort()
                    ctx.route("**/*", route_request)
                    ctx.add_init_script(INIT)
                    page = ctx.new_page()
                    try:
                        page.goto(urls[version] + "/#" + route, wait_until="networkidle", timeout=45000)
                        page.locator('.slick-row').first.wait_for(state="attached", timeout=15000)
                        html = page.evaluate(MARK_AND_FREEZE)
                        live = views.ax_view(engine.ax("", page=page))
                        frozen = views.ax_view(engine.ax(html))
                        path = OUT / (route.lstrip("/") + "_" + version + ".html.gz")
                        with gzip.open(path, "wt") as f:
                            f.write(html)
                        targets = {}
                        for c in routes[route]:
                            source = (EXT / f"angular-slickgrid-{version}" / c["test_file_path"]).read_text()
                            try:
                                selector = parse_selector(c[version + "_locator"], source)
                                targets[str(c["id"])] = {"selector": selector, **describe_target(page, selector)}
                            except Exception as e:
                                targets[str(c["id"])] = {"eligible": False, "reason": str(e)[:180]}
                        record["versions"][version] = {
                            "html_sha256": hashlib.sha256(html.encode()).hexdigest(), "file": path.name,
                            "live_ax": live, "frozen_ax": frozen, "targets": targets,
                            "live_frozen_equal": views.ax_signature(live) == views.ax_signature(frozen),
                            "blocked_external_hosts": sorted(blocked)}
                    except Exception as e:
                        record["versions"][version] = {"error": str(e)[:400], "blocked_external_hosts": sorted(blocked)}
                    finally:
                        ctx.close()
                old, new = record["versions"]["old"], record["versions"]["new"]
                record["unpointed_ax_equal"] = bool("live_ax" in old and "live_ax" in new and
                    views.ax_signature(old["live_ax"], False) == views.ax_signature(new["live_ax"], False))
                for c in routes[route]:
                    o, n = old.get("targets", {}).get(str(c["id"]), {}), new.get("targets", {}).get(str(c["id"]), {})
                    # Conservative candidate screen, not proof of test-state correspondence.
                    compatible = bool(o.get("eligible") and n.get("eligible") and
                                      all(o.get(k) == n.get(k) for k in ("tag", "text", "column", "row_top")))
                    record["cases"].append({"id": c["id"], "initial_state_compatible": compatible,
                                            "correspondence_validated": False})
                with gzip.open(dest, "wt") as f:
                    json.dump(record, f)
                records.append(record)
                print(route, "compatible", sum(c["initial_state_compatible"] for c in record["cases"]),
                      "/", len(record["cases"]), "AX_equal", record["unpointed_ax_equal"], flush=True)
    finally:
        engine.close()
    summary = {"protocol": PROTOCOL, "benchmark_break_cases": full_n,
               "selected_pair_cases": sum(map(len, routes.values())), "captured_routes": len(records),
               "selected_pair_routes": len(routes), "is_smoke_subset": bool(args.limit),
               "evaluated_initial_cases": sum(len(r["cases"]) for r in records),
               "compatible_initial_cases": sum(c["initial_state_compatible"] for r in records for c in r["cases"]),
               "unpointed_ax_equal_routes": sum(r["unpointed_ax_equal"] for r in records),
               "live_frozen_equal_pages": sum(v.get("live_frozen_equal", False) for r in records for v in r["versions"].values()),
               "failed_pages": sum("error" in v for r in records for v in r["versions"].values()),
               "warning": "Initial-state eligibility only, not full Cypress replay or validated cross-release correspondences."}
    (ROOT / "results/reprobreak_capture_probe.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
