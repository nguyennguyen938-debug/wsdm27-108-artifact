"""Grounder-facing views of a page variant and the non-LLM grounders.

  ax_view        pruned Chromium accessibility tree (the object the invariance result is about)
  ax_candidates  candidate AX nodes with a text representation built from AX data only
  dom_candidates candidate DOM elements with two text representations
                   mindact : salient attributes + text + ancestor tag chain (MindAct-style)
                   rawdom  : full opening tag with all attributes + text + parent tag
  locators / replay, Similo-style scoring, lexical text match
"""
import hashlib, json, re
from rapidfuzz.distance.Levenshtein import distance as _rf_distance
from pages import META_ATTRS, full_text, own_text, abs_xpath, is_hidden, by_mid
from operators import interactive_unit, INTERACTIVE_TAGS, INTERACTIVE_ROLES

DROP_ROLES = {"generic", "none", "InlineTextBox", "LineBreak", "ListMarker", "presentation", ""}
INTERACTIVE_AX = {"link", "button", "textbox", "searchbox", "combobox", "checkbox", "radio", "option", "menuitem",
                  "menuitemcheckbox", "menuitemradio", "tab", "switch", "slider", "spinbutton", "treeitem",
                  "DisclosureTriangle", "PopUpButton", "ComboBoxSelect", "MenuListPopup", "MenuListOption", "ColorWell",
                  "Date", "DateTime", "InputTime", "listbox", "ToggleButton"}
EXTRA_AX = {"image", "heading", "gridcell", "cell", "LabelText", "columnheader", "rowheader", "SvgRoot", "img", "graphics-document"}
CONTEXT_AX = {"navigation", "banner", "main", "contentinfo", "complementary", "region", "form", "search", "dialog",
              "menu", "menubar", "tablist", "toolbar", "group", "radiogroup", "listbox", "table", "grid", "row",
              "article", "list", "listitem", "heading", "alertdialog", "combobox", "tabpanel", "figure"}
STATE_KEYS = ("checked", "expanded", "selected", "disabled", "pressed", "required", "invalid", "level")
SALIENT = ("alt", "aria-description", "aria-label", "role", "value", "name", "placeholder", "title", "type", "label")

def ax_view(nodes):
    """Prune the raw AX node list. Returns list of view nodes in pre-order with depth/parent links."""
    byid = {n["id"]: n for n in nodes}
    roots = [n for n in nodes if n.get("parent") is None or n["parent"] not in byid]
    out = []
    def keep(n):
        return (not n["ignored"]) and n["role"] not in DROP_ROLES
    def rec(n, parent_idx, depth):
        me = parent_idx
        d = depth
        if keep(n):
            st = {k: n["props"][k] for k in STATE_KEYS if k in n["props"] and n["props"][k] not in (None, False, "false", "")}
            out.append({"role": n["role"], "name": re.sub(r"\s+", " ", n["name"]).strip(), "value": str(n["value"] or ""),
                        "states": st, "mark": n["mark"], "parent": parent_idx, "depth": depth})
            me = len(out) - 1; d = depth + 1
        for c in n["children"]:
            if c in byid: rec(byid[c], me, d)
    import sys
    sys.setrecursionlimit(20000)
    for r in roots: rec(r, None, 0)
    return out

def ax_signature(view, with_marks=True):
    """Hash of the pruned tree as a pointed structure (roles, names, values, states, shape, markers)."""
    h = hashlib.sha256()
    for v in view:
        h.update(json.dumps([v["depth"], v["role"], v["name"], v["value"], sorted(v["states"].items()),
                             v["mark"] if with_marks else None], sort_keys=True).encode())
    return h.hexdigest()

def _ax_context(view, i):
    ctx = []
    p = view[i]["parent"]
    while p is not None and len(ctx) < 2:
        v = view[p]
        if v["role"] in CONTEXT_AX and (v["name"] or v["role"] not in ("list", "listitem", "group", "row")):
            ctx.append(v["role"] + (' "%s"' % v["name"][:40] if v["name"] else ""))
        p = v["parent"]
    return ctx

def ax_candidates(view):
    cands = []
    for i, v in enumerate(view):
        if not v["mark"]: continue
        r = v["role"]
        ok = r in INTERACTIVE_AX or r in EXTRA_AX
        if r == "StaticText":
            # orphan text: no interactive ancestor in the view
            p = v["parent"]; ok = bool(v["name"])
            while p is not None:
                if view[p]["role"] in INTERACTIVE_AX or view[p]["role"] in ("heading", "LabelText", "gridcell", "cell", "columnheader"): ok = False; break
                p = view[p]["parent"]
        if not ok: continue
        if r in ("image", "heading", "gridcell", "cell", "LabelText", "columnheader", "rowheader") and not v["name"]: continue
        rep = "[%s] \"%s\"" % (r if r != "StaticText" else "text", v["name"][:100])
        if v["value"]: rep += " value=\"%s\"" % v["value"][:40]
        for k, val in v["states"].items(): rep += " %s=%s" % (k, val)
        ctx = _ax_context(view, i)
        if ctx: rep += " | in " + " < ".join(ctx)
        cands.append({"mark": v["mark"], "rep": rep, "role": r, "name": v["name"]})
    return cands

def _attrs_str(el, keys=None, limit=160):
    parts = []
    for k, v in el.attrib.items():
        if k in META_ATTRS or k == "style": continue
        if k == "href" and v == "#": continue
        if keys is not None and k not in keys: continue
        parts.append('%s="%s"' % (k, v[:60]))
    return (" " + " ".join(parts))[:limit] if parts else ""

def dom_candidates(root, cand_rule=None):
    cands = []
    for el in root.iter():
        if not isinstance(el.tag, str) or not el.get("data-mid"): continue
        if cand_rule is None:
            if el.get("data-cand") != "1": continue
        elif not cand_rule(el): continue
        txt = full_text(el, 100)
        anc, p = [], el.getparent()
        while p is not None and isinstance(p.tag, str) and len(anc) < 3:
            anc.append("<%s%s>" % (p.tag, _attrs_str(p, SALIENT, 60))); p = p.getparent()
        mind = "<%s%s> %s </%s> | ancestors: %s" % (el.tag, _attrs_str(el, SALIENT), txt, el.tag, " ".join(anc))
        par = el.getparent()
        raw = "<%s%s> %s </%s> | parent: <%s%s>" % (el.tag, _attrs_str(el, None, 220), txt, el.tag,
                                                    par.tag if par is not None else "", _attrs_str(par, None, 120) if par is not None else "")
        cands.append({"mark": el.get("data-mid"), "mindact": mind, "rawdom": raw, "text": txt})
    return cands

# ---------- correspondence oracle ----------
def hit(root, chosen_mid, pos_mids, mids=None):
    """True if operating the chosen element reaches the gold element: same element, a descendant
    of it, or its enclosing interactive unit (link, button, label, option, role=...)."""
    if chosen_mid is None: return False
    pos = set(pos_mids)
    if chosen_mid in pos: return True
    mids = mids or by_mid(root)
    c = mids.get(chosen_mid)
    if c is None: return False
    p = c.getparent()
    while p is not None and isinstance(p.tag, str):
        if p.get("data-mid") in pos: return True
        p = p.getparent()
    for g in pos:
        ge = mids.get(g)
        if ge is None: continue
        u = interactive_unit(ge)
        if u is not None and u is c: return True
    return False

def same_unit(root, a, b, mids=None):
    """Metamorphic relation between two chosen markers: identical, or one reaches the other."""
    if a == b: return True
    if a is None or b is None: return False
    return hit(root, a, [b], mids) or hit(root, b, [a], mids)

# ---------- locator record / replay ----------
_IDS = {}
def id_counts(root):
    k = id(root)
    if k not in _IDS:
        _IDS.clear()
        ids = {}
        for x in root.iter():
            if isinstance(x.tag, str) and x.get("id"): ids[x.get("id")] = ids.get(x.get("id"), 0) + 1
        _IDS[k] = ids
    return _IDS[k]

def id_xpath(el, root):
    segs, e = [], el
    ids = id_counts(root)
    while e is not None and isinstance(e.tag, str):
        if e.get("id") and ids.get(e.get("id")) == 1 and "'" not in e.get("id"):
            return "//*[@id='%s']" % e.get("id") + ("/" + "/".join(reversed(segs)) if segs else "")
        idx = 1 + sum(1 for s in e.itersiblings(preceding=True) if s.tag == e.tag)
        segs.append("%s[%d]" % (e.tag, idx)); e = e.getparent()
    return "/" + "/".join(reversed(segs))

def record_locators(root, el):
    """Locators recorded on the old page. Attribute locator follows the Selenium-IDE priority
    id > link text > name > css(tag.classes) > id-anchored XPath."""
    loc = {"xpath": abs_xpath(el), "idxpath": id_xpath(el, root)}
    els = [e for e in root.iter() if isinstance(e.tag, str)]
    attr = None
    if el.get("id") and sum(1 for e in els if e.get("id") == el.get("id")) == 1:
        attr = ("id", el.get("id"))
    if attr is None and el.tag == "a":
        t = full_text(el, 200)
        if t and sum(1 for e in els if e.tag == "a" and full_text(e, 200) == t) == 1: attr = ("linktext", t)
    if attr is None and el.get("name") and sum(1 for e in els if e.get("name") == el.get("name")) == 1:
        attr = ("name", el.get("name"))
    if attr is None and el.get("class"):
        cls = tuple(sorted(el.get("class").split()))
        if sum(1 for e in els if e.tag == el.tag and tuple(sorted((e.get("class") or "").split())) == cls) == 1:
            attr = ("css", [el.tag, list(cls)])
    if attr is None: attr = ("idxpath", loc["idxpath"])
    loc["attr"] = attr
    return loc

def _xp(root, xp):
    try:
        r = root.xpath(xp)
    except Exception:
        return None
    r = [e for e in r if hasattr(e, "tag") and isinstance(e.tag, str)]
    return r[0].get("data-mid") or "__unmarked__" if r else None

def replay(root, loc, kind):
    if kind in ("xpath", "idxpath"): return _xp(root, loc[kind])
    k, v = loc["attr"]
    els = [e for e in root.iter() if isinstance(e.tag, str)]
    if k == "id": m = [e for e in els if e.get("id") == v]
    elif k == "linktext": m = [e for e in els if e.tag == "a" and full_text(e, 200) == v]
    elif k == "name": m = [e for e in els if e.get("name") == v]
    elif k == "css": m = [e for e in els if e.tag == v[0] and tuple(sorted((e.get("class") or "").split())) == tuple(v[1])]
    else: return _xp(root, v)
    return (m[0].get("data-mid") or "__unmarked__") if m else None

# ---------- Similo-style scoring (reimplementation of Nass et al., weights and functions from the released Java source) ----------
SIMILO = [("tag", 1.5, 0), ("class", 0.5, 1), ("name", 1.5, 0), ("id", 1.5, 0), ("href", 0.5, 1), ("alt", 0.5, 1),
          ("xpath", 0.5, 1), ("idxpath", 0.5, 1), ("is_button", 0.5, 0), ("location", 0.5, 3), ("area", 0.5, 2),
          ("shape", 0.5, 2), ("visible_text", 1.5, 1), ("neighbor_text", 1.5, 4)]
GEOM = {"location", "area", "shape", "neighbor_text"}

def _strip(s): return "".join(c for c in s if c.isalnum())

def _lev(a, b):
    a, b = _strip(a), _strip(b)
    if a == b: return 0
    if not a: return len(b)
    if not b: return len(a)
    if len(a) > 400 or len(b) > 400: a, b = a[:400], b[:400]
    return _rf_distance(a, b)

def _str_sim(s1, s2):
    if not s1 or not s2: return 0.0
    if s1 == s2: return 1.0
    if len(s1) < len(s2): s1, s2 = s2, s1
    return int((len(s1) - _lev(s1, s2)) * 100 / len(s1)) / 100.0

def _int_sim(a, b):
    try: a, b = int(float(a)), int(float(b))
    except Exception: return 0.0
    mx = max(a, b)
    if mx == 0: return 0.0
    return int((mx - abs(a - b)) * 100 / mx) / 100.0

def _contains_word(w, words):
    for x in words:
        if len(w) < len(x) and (x.startswith(w) or x.endswith(w)): return True
        if len(x) < len(w) and (w.startswith(x) or w.endswith(x)): return True
        if w == x: return True
    return False

def _nb_sim(t1, t2):
    if not t1 or not t2: return 0.0
    w1, w2 = t1.split(), t2.split()
    wc = max(len(t1) - len(w1) + 1, len(t2) - len(w2) + 1)
    ex = sum(len(w) for w in w1 if _contains_word(w, w2))
    return min(int(ex * 100 / wc), 100) / 100.0 if wc > 0 else 0.0

def similo_score(t, c, use_geom=True):
    s = 0.0
    for name, w, fn in SIMILO:
        if not use_geom and name in GEOM: continue
        if name == "location":
            if t.get("x") is None or c.get("x") is None: continue
            d = int(((t["x"] - c["x"]) ** 2 + (t["y"] - c["y"]) ** 2) ** 0.5)
            s += w * max(100 - d, 0) / 100.0; continue
        tv, cv = t.get(name), c.get(name)
        if tv is None or cv is None or tv == "" or cv == "": continue
        if fn == 0: sim = 1.0 if str(tv).lower() == str(cv).lower() else 0.0
        elif fn == 1: sim = _str_sim(str(tv), str(cv))
        elif fn == 2: sim = _int_sim(tv, cv)
        else: sim = _nb_sim(str(tv), str(cv))
        s += w * sim
    return s

SIMILO_TAGS = {"input", "textarea", "button", "select", "a", "h1", "h2", "h3", "h4", "h5", "li", "span", "div", "p",
               "th", "tr", "td", "label", "svg"}            # elementsToExtract in the released Similo source

def similo_text(raw):
    """isValidText + lower-casing of the released source: textContent trimmed, 3..50 chars, no newline or tab."""
    if raw is None: return None
    t = raw.strip()
    if len(t) < 3 or len(t) > 50 or "\n" in t or "\t" in t: return None
    return t.lower()

def _low(v):
    return v.strip().lower() if isinstance(v, str) and v.strip() else None

def similo_props(root, el, idx_fn=None):
    """Attributes as the released Similo extractor records them (addMetadata lower-cases every value)."""
    a = el.attrib
    tag = el.tag.lower()
    text = similo_text("".join(el.itertext()))
    vis = text or _low(a.get("value")) or _low(a.get("placeholder"))
    typ = (a.get("type") or "").lower(); cls = a.get("class")
    is_btn = (tag == "a" and cls is not None and "btn" in cls) or tag == "button" or (tag == "input" and typ in ("button", "submit", "reset"))
    p = {"tag": tag, "class": _low(cls), "name": _low(a.get("name")), "id": _low(a.get("id")),
         "href": _low(a.get("href")) if a.get("href") not in (None, "#") else None, "alt": _low(a.get("alt")),
         "xpath": abs_xpath(el).lower(), "idxpath": (idx_fn or id_xpath)(el, root).lower(), "is_button": "yes" if is_btn else "no",
         "visible_text": vis}
    bb = a.get("data-bbox")
    if bb:
        try:
            x, y, w, h = [float(v) for v in bb.split(",")]
            if w > 0 and h > 0:
                p.update({"x": int(x), "y": int(y), "w": int(w), "h": int(h), "area": int(w) * int(h), "shape": int(w) * 100 // max(int(h), 1)})
        except Exception: pass
    return p

def similo_candidates(root):
    """Visible elements of the extracted tag set with a non-empty box (Similo's candidate set)."""
    out = []
    for el in root.iter():
        if not isinstance(el.tag, str) or el.tag.lower() not in SIMILO_TAGS or not el.get("data-mid") or is_hidden(el): continue
        bb = el.get("data-bbox")
        try:
            x, y, w, h = [float(v) for v in bb.split(",")]
        except Exception:
            continue
        if w > 0 and h > 0: out.append(el)
    return out

def add_neighbor_text(props_list):
    """Similo neighbor text: words of visible texts of elements intersecting the box grown by 50px."""
    boxes = [(p, (p["x"], p["y"], p["w"], p["h"])) for p in props_list if "x" in p]
    for p, (x, y, w, h) in boxes:
        if h > 100 or w > 600: continue
        X0, Y0, X1, Y1 = x - 50, y - 50, x + w + 50, y + h + 50
        words, seen = [], set()
        for q, (qx, qy, qw, qh) in boxes:
            if q is p or qh > 100: continue
            if qx < X1 and qx + qw > X0 and qy < Y1 and qy + qh > Y0 and q.get("visible_text"):
                for wd in q["visible_text"].lower().split():
                    if wd not in seen: seen.add(wd); words.append(wd)
        if words: p["neighbor_text"] = " ".join(words)

def tok(s): return re.findall(r"[a-z0-9]+", (s or "").lower())

def lexical_best(query, cands, key):
    q = set(tok(query)); best, bs = None, -1.0
    for c in cands:
        t = set(tok(c[key]))
        if not t: continue
        inter = len(q & t)
        s = 2 * inter / (len(q) + len(t)) if inter else 0.0
        if s > bs: bs, best = s, c
    return best["mark"] if best is not None else None


def _nm(x): return re.sub(r"\s+", " ", (x or "")).strip().lower()

def rolename_replay(old_ax, old_hits, new_ax):
    """getByRole-style replay: (role, accessible name) of the old target's AX node, matched case-insensitively
    and exactly against the new page's AX candidates in document order. Returns the matched mark or None."""
    tgt = next((c for c in old_ax if c["mark"] in old_hits), None)
    if tgt is None or not _nm(tgt["name"]): return None
    for c in new_ax:
        if c["role"] == tgt["role"] and _nm(c["name"]) == _nm(tgt["name"]): return c["mark"]
    return None
