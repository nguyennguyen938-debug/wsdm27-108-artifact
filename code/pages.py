"""Unified page format and Mind2Web snapshot normalisation.

Unified format: real HTML where every element carries
  data-mid   correspondence marker (never shown to any grounder)
  data-bbox  rendered box "x,y,w,h" recorded at capture time
  data-cand  "1" for candidate elements (Mind2Web pos+neg candidates)
Elements that were not rendered at capture time carry style="display:none".

Mind2Web's `raw_html` field is a DOM-snapshot dump, not browser-ready HTML: text nodes are
<text> elements, ARIA attributes use underscores, href is stripped. normalise_mind2web()
restores browser-ready HTML (documented approximation, see DATA.md).
"""
import json, re
import lxml.html
from lxml import etree

META_ATTRS = ("data-mid", "data-bbox", "data-cand", "data-target", "data-clickable")
UNDERSCORE = {"aria_label": "aria-label", "aria_description": "aria-description", "aria_role": "role"}

def parse(html):
    return lxml.html.document_fromstring(html)

def serialise(root):
    return "<!DOCTYPE html>" + lxml.html.tostring(root, encoding="unicode")

def normalise_mind2web(raw_html, cand_ids):
    root = parse(raw_html)
    cand_ids = set(cand_ids)
    for el in list(root.iter()):
        if not isinstance(el.tag, str):
            continue
        a = el.attrib
        mid = a.pop("backend_node_id", None)
        bbox = a.pop("bounding_box_rect", None)
        for k in list(a.keys()):
            if k.startswith("data_pw_testid"):
                del a[k]
        if el.tag == "text":
            # text node wrapper: unwrap, keep the text
            el.drop_tag()
            continue
        if mid is not None:
            a["data-mid"] = mid
            if mid in cand_ids:
                a["data-cand"] = "1"
        if bbox is not None:
            a["data-bbox"] = bbox
            if bbox.replace(" ", "") == "-1,-1,-1,-1" and el.tag not in ("html", "body", "head"):
                a["style"] = "display:none"
        for k, v in UNDERSCORE.items():
            if k in a:
                a[v] = a.pop(k)
        for k in list(a.keys()):
            if k.startswith("aria_"):
                a[k.replace("_", "-")] = a.pop(k)
        if "is_clickable" in a:
            a["data-clickable"] = "1"; del a["is_clickable"]
        if "input_value" in a:
            v = a.pop("input_value")
            if el.tag in ("input",) and "value" not in a:
                a["value"] = v
            elif el.tag == "textarea" and not (el.text or "").strip():
                el.text = v
        if "input_checked" in a:
            v = a.pop("input_checked")
            if v == "true": a["checked"] = "checked"
        if "option_selected" in a:
            v = a.pop("option_selected")
            if v == "true": a["selected"] = "selected"
        if el.tag == "a" and "href" not in a:
            a["href"] = "#"          # hrefs are stripped in the dump; restore link semantics
    return serialise(root)

def own_text(el):
    t = (el.text or "")
    for c in el:
        t += " " + (c.tail or "")
    return re.sub(r"\s+", " ", t).strip()

def full_text(el, limit=200):
    t = re.sub(r"\s+", " ", " ".join(el.itertext())).strip()
    return t[:limit]

def is_hidden(el):
    while el is not None:
        if "display:none" in (el.get("style") or "").replace(" ", ""):
            return True
        el = el.getparent()
    return False

def abs_xpath(el):
    segs = []
    while el is not None and isinstance(el.tag, str):
        par = el.getparent()
        if par is None:
            segs.append(el.tag + "[1]")
        else:
            idx = 1 + sum(1 for s in el.itersiblings(preceding=True) if s.tag == el.tag)
            segs.append("%s[%d]" % (el.tag, idx))
        el = par
    return "/" + "/".join(reversed(segs))

def by_mid(root):
    return {el.get("data-mid"): el for el in root.iter() if isinstance(el.tag, str) and el.get("data-mid")}
