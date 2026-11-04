"""Drift operators: metamorphic transforms on a page in the unified format.

Each operator maps (root, target element, rng) -> applicable flag and mutates the lxml tree
in place. Every pre-existing element keeps its data-mid marker, so element correspondence
is known by construction. New elements (wrappers, containers) carry no marker.

  ATTR     scramble id, class, name and data-* identifiers consistently (IDREFs rewritten)
  WRAP     insert neutral <div>/<span> wrappers around the target and 30% of elements
  RELABEL  replace the target's label with a paraphrase
  REORDER  permute the target's sibling group and 20% of other sibling groups
  NAVMOVE  move the target link/button into a new navigation region
  ALL      composition of the applicable operators above
"""
import random, re, string
from lxml import etree
import lxml.html
from pages import META_ATTRS, own_text

OPS = ["ATTR", "WRAP", "RELABEL", "REORDER", "NAVMOVE", "ALL"]
IDREF_ATTRS = ("for", "aria-labelledby", "aria-describedby", "aria-controls", "aria-owns",
               "aria-activedescendant", "aria-details", "aria-flowto", "aria-errormessage", "list", "headers", "form")
PHRASING_ONLY = {"p", "a", "button", "span", "h1", "h2", "h3", "h4", "h5", "h6", "label", "em", "strong", "b", "i",
                 "small", "u", "s", "cite", "q", "abbr", "code", "sub", "sup", "mark", "time", "legend", "summary",
                 "caption", "dt", "option", "pre", "bdi", "bdo", "kbd", "samp", "var", "font", "nobr", "center", "text"}
INLINE = {"a", "span", "button", "input", "img", "select", "label", "svg", "em", "strong", "b", "i", "small",
          "textarea", "abbr", "code", "sub", "sup", "time", "u", "s", "cite", "q", "mark", "font", "picture", "canvas"}
NO_WRAP_PARENT = {"ul", "ol", "dl", "table", "thead", "tbody", "tfoot", "tr", "select", "optgroup", "datalist",
                  "picture", "video", "audio", "details", "fieldset", "head", "html", "map", "colgroup", "menu",
                  "ruby", "svg", "object", "hgroup", "figure", "textarea", "title", "option", "math", "noscript", "template"}
NO_WRAP_SELF = {"html", "head", "body", "li", "tr", "td", "th", "option", "optgroup", "summary", "legend", "caption",
                "col", "colgroup", "source", "track", "dt", "dd", "thead", "tbody", "tfoot", "title", "meta", "link",
                "script", "style", "br", "wbr", "area", "param", "base", "figcaption", "rt", "rp", "noscript", "template"}
NO_REORDER_PARENT = {"html", "head", "tr", "colgroup", "details", "fieldset", "ruby", "table", "svg", "picture",
                     "video", "audio", "figure", "dl", "hgroup", "title", "math"}
INTERACTIVE_TAGS = {"a", "button", "label", "summary", "select", "option"}
INTERACTIVE_ROLES = {"button", "link", "tab", "menuitem", "option", "checkbox", "radio", "switch", "menuitemcheckbox",
                     "menuitemradio", "treeitem"}

def _in_svg(el):
    p = el
    while p is not None:
        if p.tag in ("svg", "math"): return True
        p = p.getparent()
    return False

def _elements(root):
    return [e for e in root.iter() if isinstance(e.tag, str)]

def _rand_token(rng, n=8):
    return rng.choice(string.ascii_lowercase) + "".join(rng.choice(string.ascii_lowercase + string.digits) for _ in range(n - 1))

def interactive_unit(el):
    """nearest ancestor-or-self that is an interactive container (a, button, label, role=...)"""
    p = el
    while p is not None and isinstance(p.tag, str):
        if p.tag in INTERACTIVE_TAGS or (p.get("role") or "") in INTERACTIVE_ROLES:
            return p
        p = p.getparent()
    return None

def op_attr(root, target, rng, **kw):
    idmap, clsmap, namemap = {}, {}, {}
    def m(d, k):
        if k not in d: d[k] = _rand_token(rng)
        return d[k]
    els = _elements(root)
    for e in els:
        if e.get("id"): m(idmap, e.get("id"))
    for e in els:
        a = e.attrib
        if a.get("id"): a["id"] = idmap[a["id"]]
        if a.get("class"): a["class"] = " ".join(m(clsmap, t) for t in a["class"].split())
        if a.get("name") and e.tag != "meta": a["name"] = m(namemap, a["name"])
        for k in list(a.keys()):
            if k.startswith("data-") and k not in META_ATTRS:
                a[k] = _rand_token(rng)
        for k in IDREF_ATTRS:
            if a.get(k):
                a[k] = " ".join(idmap.get(t, t) for t in a[k].split())
        h = a.get("href")
        if h and h.startswith("#") and h[1:] in idmap: a["href"] = "#" + idmap[h[1:]]
    return True

def _can_wrap(e):
    par = e.getparent()
    if par is None or e.tag in NO_WRAP_SELF or par.tag in NO_WRAP_PARENT: return None
    if _in_svg(par) or e.tag in ("script", "style"): return None
    inline = e.tag in INLINE
    if par.tag in PHRASING_ONLY or _has_phrasing_ancestor(par):
        return "span" if inline else None
    return "span" if inline else "div"

def _has_phrasing_ancestor(e):
    p = e
    while p is not None and isinstance(p.tag, str):
        if p.tag in ("a", "button", "label", "p", "h1", "h2", "h3", "h4", "h5", "h6", "span", "summary", "option", "legend"): return True
        p = p.getparent()
    return False

def _wrap(e, tag):
    par = e.getparent()
    w = etree.Element(tag)
    idx = par.index(e)
    tail = e.tail; e.tail = None
    par.insert(idx, w)      # moves nothing yet
    w.append(e)             # removes e from par, places under w
    w.tail = tail

def op_wrap(root, target, rng, p=0.3, **kw):
    body = root.find("body")
    if body is None: return False
    els = [e for e in body.iter() if isinstance(e.tag, str)]
    did_target = False
    for e in els:
        is_t = e is target
        if not is_t and rng.random() >= p: continue
        tag = _can_wrap(e)
        if tag is None: continue
        _wrap(e, tag)
        if is_t: did_target = True
    if not did_target:
        # wrap the closest wrappable ancestor of the target instead
        a = target.getparent()
        while a is not None and isinstance(a.tag, str) and a.tag not in ("body", "html"):
            tag = _can_wrap(a)
            if tag is not None and (a.getparent().tag not in ("div", "span") or a.getparent().get("data-mid")):
                _wrap(a, tag); did_target = True; break
            a = a.getparent()
    return did_target

def label_source(target):
    """Return (kind, holder element, text) for the string that names the target."""
    root = target.getroottree().getroot()
    if (target.get("aria-label") or "").strip():
        return ("aria-label", target, target.get("aria-label").strip())
    texts = [(e, "text") for e in target.iter() if isinstance(e.tag, str) and (e.text or "").strip()] + \
            [(e, "tail") for e in target.iter() if isinstance(e.tag, str) and e is not target and (e.tail or "").strip()]
    if target.tag not in ("select", "input", "textarea") and texts:
        e, where = max(texts, key=lambda x: len((x[0].text if x[1] == "text" else x[0].tail).strip()))
        return (where, e, (e.text if where == "text" else e.tail).strip())
    if target.tag == "input" and (target.get("type") or "").lower() in ("submit", "button", "reset") and (target.get("value") or "").strip():
        return ("value", target, target.get("value").strip())
    tid = target.get("id")
    if tid:
        for lab in root.iter("label"):
            if lab.get("for") == tid and (lab.text or "").strip():
                return ("text", lab, lab.text.strip())
    lab = target.getparent()
    while lab is not None and isinstance(lab.tag, str):
        if lab.tag == "label" and (lab.text or "").strip():
            return ("text", lab, lab.text.strip())
        lab = lab.getparent()
    for k in ("placeholder", "title", "alt"):
        if (target.get(k) or "").strip():
            return (k, target, target.get(k).strip())
    for img in target.iter("img"):
        if (img.get("alt") or "").strip(): return ("alt", img, img.get("alt").strip())
    for e in target.iter():
        if isinstance(e.tag, str) and (e.get("aria-label") or e.get("title") or "").strip():
            k = "aria-label" if (e.get("aria-label") or "").strip() else "title"
            return (k, e, e.get(k).strip())
    return None

def op_relabel(root, target, rng, new_label=None, **kw):
    src = label_source(target)
    if src is None or not new_label: return False
    kind, holder, old = src
    if re.sub(r"\W+", "", new_label.lower()) == re.sub(r"\W+", "", old.lower()): return False
    if kind == "text": holder.text = new_label
    elif kind == "tail": holder.tail = new_label
    else:
        holder.set(kind, new_label)
        # keep redundant naming attributes consistent with the new label
    for k in ("title", "aria-label", "alt"):
        if holder is not None and (target.get(k) or "").strip().lower() == old.lower(): target.set(k, new_label)
    return True

def _shuffle_children(par, rng, must_move=None):
    kids = [c for c in par if isinstance(c.tag, str)]
    if len(kids) < 2 or len(kids) != len(list(par)): return False
    order = kids[:]
    for _ in range(8):
        rng.shuffle(order)
        if order != kids and (must_move is None or order.index(must_move) != kids.index(must_move)): break
    else:
        order = kids[1:] + kids[:1]
    if order == kids: return False
    lead = par.text
    for c in kids: par.remove(c)
    par.text = lead
    for c in order: par.append(c)
    return True

def op_reorder(root, target, rng, p=0.2, **kw):
    body = root.find("body")
    if body is None: return False
    done = False
    x = target
    while x is not None and x.tag not in ("body", "html"):
        par = x.getparent()
        if par is not None and par.tag not in NO_REORDER_PARENT and not _in_svg(par):
            if _shuffle_children(par, rng, must_move=x): done = True; break
        x = par
    if not done: return False
    moved_parent = x.getparent()
    for e in [e for e in body.iter() if isinstance(e.tag, str)]:
        if e is moved_parent or e.tag in NO_REORDER_PARENT or _in_svg(e): continue
        if rng.random() < p: _shuffle_children(e, rng)
    return True

def op_navmove(root, target, rng, **kw):
    body = root.find("body")
    if body is None: return False
    u = interactive_unit(target)
    if u is None or u.tag in ("label", "option", "select", "summary"): return False
    role = u.get("role") or ""
    if not (u.tag in ("a", "button") or role in ("button", "link", "menuitem", "tab")): return False
    p = u
    while p is not None and isinstance(p.tag, str):
        if p.tag in ("form", "table", "select", "fieldset", "dialog") or (p.get("role") or "") in ("dialog", "listbox", "grid", "radiogroup"): return False
        p = p.getparent()
    if u.tag == "button" and (u.get("type") or "").lower() == "submit": return False
    unit = u
    if u.getparent() is not None and u.getparent().tag == "li" and len([c for c in u.getparent() if isinstance(c.tag, str)]) == 1:
        unit = u.getparent()
    nav = etree.Element("nav"); nav.set("aria-label", "More")
    ul = etree.SubElement(nav, "ul")
    par = unit.getparent()
    tail = unit.tail; unit.tail = None
    idx = par.index(unit)
    par.remove(unit)
    if tail:
        if idx == 0: par.text = (par.text or "") + tail
        else: par[idx - 1].tail = (par[idx - 1].tail or "") + tail
    if unit.tag == "li": ul.append(unit)
    else:
        li = etree.SubElement(ul, "li"); li.append(unit)
    if rng.random() < 0.5: body.insert(0, nav)
    else: body.append(nav)
    return True

FUNCS = {"ATTR": op_attr, "WRAP": op_wrap, "RELABEL": op_relabel, "REORDER": op_reorder, "NAVMOVE": op_navmove}

def apply(op, root, target, seed, new_label=None):
    """Apply operator; returns dict of applied atomic operators (empty = not applicable)."""
    applied = {}
    names = ["RELABEL", "NAVMOVE", "REORDER", "WRAP", "ATTR"] if op == "ALL" else [op]
    for n in names:
        rng = random.Random("%s|%s" % (seed, n))
        applied[n] = bool(FUNCS[n](root, target, rng, new_label=new_label))
    return applied
