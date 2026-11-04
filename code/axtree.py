"""Accessibility-tree extraction with a real engine (Chromium via Playwright CDP).

load(html) -> list of AX nodes (non-ignored), each mapped to the DOM element's
correspondence marker (attribute MARK) when the node is backed by an element.
Network is blocked and JavaScript disabled, so the result is a deterministic
function of the HTML string.
"""
import json, time
from playwright.sync_api import sync_playwright

MARK = "data-mid"

class AXEngine:
    def __init__(self, viewport=None):
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=True)
        self.ctx = self.browser.new_context(java_script_enabled=False, viewport=viewport or {"width": 1280, "height": 1080})
        self.ctx.route("**/*", lambda r: r.abort())
        self.version = self.browser.version

    def close(self):
        self.browser.close(); self.pw.stop()

    def ax(self, html, timeout=60000, page=None):
        """Read a restored document, or an explicitly supplied live local-release page.

        Supplying page does not reload or close it. Its caller must enforce the
        network policy and record JavaScript/CSS settings; the default remains
        the original scripts-off, network-off restoration protocol.
        """
        owns_page = page is None
        if owns_page:
            page = self.ctx.new_page()
        cdp = None
        try:
            if owns_page:
                page.set_content(html, wait_until="domcontentloaded", timeout=timeout)
            cdp = page.context.new_cdp_session(page)
            doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})
            b2m = {}
            stack = [(doc["root"], None)]
            while stack:
                n, pm = stack.pop()
                at = n.get("attributes")
                m = None
                if at:
                    d = dict(zip(at[::2], at[1::2]))
                    m = d.get(MARK)
                if m is not None:
                    b2m[n["backendNodeId"]] = m
                elif n.get("nodeType") == 3 and pm is not None:
                    b2m[n["backendNodeId"]] = pm      # text node -> owning element
                for c in n.get("children", []) or []:
                    stack.append((c, m if n.get("nodeType") == 1 else pm))
                for c in n.get("pseudoElements", []) or []:
                    stack.append((c, m))
                if n.get("contentDocument"): stack.append((n["contentDocument"], None))
            cdp.send("Accessibility.enable")
            nodes = cdp.send("Accessibility.getFullAXTree")["nodes"]
            out = []
            for n in nodes:
                props = {p["name"]: p["value"].get("value") for p in n.get("properties", [])}
                out.append({
                    "id": n["nodeId"], "parent": n.get("parentId"), "children": n.get("childIds", []),
                    "ignored": n.get("ignored", False),
                    "role": (n.get("role") or {}).get("value", ""),
                    "name": (n.get("name") or {}).get("value", "") or "",
                    "value": (n.get("value") or {}).get("value", "") if n.get("value") else "",
                    "desc": (n.get("description") or {}).get("value", "") if n.get("description") else "",
                    "props": props, "mark": b2m.get(n.get("backendDOMNodeId")),
                })
            return out
        finally:
            if cdp is not None:
                cdp.detach()
            if owns_page:
                page.close()
