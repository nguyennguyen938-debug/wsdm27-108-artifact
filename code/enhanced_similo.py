"""Source-based Python port of the released LegacySimilo/VON/Combined variants.

Upstream: ast-fortiss-tum/web-element-localization-using-similo-like-approaches
commit 17dca8de97a1551a2b20a7bddbd9756d9c7bf0bf (MIT; THIRD_PARTY.md).
Browser features use its original six JavaScript extractors, without editing
them. Geometry is freshly rendered, not reused from stale data-bbox metadata.
This is named a reimplementation, not the original Scala executable.

Preserved details: 49-character truncation for >50-unit strings, integer
similarity, bounding-rectangle union (not set union), 0.85 overlap threshold,
top-10 Combined reranking, reverse-document-order ties in locateSorted, and
the release's Option.indexOf("btn") exact-class test for anchor buttons.
"""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
from rapidfuzz.distance.Levenshtein import distance

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/external/enhanced-similo"
REVISION = "17dca8de97a1551a2b20a7bddbd9756d9c7bf0bf"
SCRIPTS = ["attribute_extractor.js", "css_attribute_extractor.js", "xpath_extractor.js",
           "css_selector_extractor.js", "direct_text_extractor.js", "elements_extractor.js"]
PORT_VERSION = "legacy-port-v2-java-whitespace"


def java_words(text):
    """Java String.split(regex) discards trailing empties, but keeps leading ones."""
    if not text:
        return [""]
    words = re.split(r"\s+", text)
    while words and words[-1] == "":
        words.pop()
    return words


def extractor_source():
    rev = subprocess.check_output(["git", "-C", str(SOURCE), "rev-parse", "HEAD"], text=True).strip()
    if rev != REVISION:
        raise RuntimeError("Wrong extractor revision")
    changes = subprocess.check_output(["git", "-C", str(SOURCE), "diff", "--", "similo-thesis/src/main"], text=True)
    if changes:
        raise RuntimeError("Upstream implementation was modified")
    base = SOURCE / "similo-thesis/src/main/resources/javascript"
    return "\n".join((base / name).read_text() for name in SCRIPTS)


def extract(page):
    js = extractor_source()
    raw = json.loads(page.evaluate("() => {\n" + js + "\nreturn elements_extractor();\n}"))
    result = []
    for e in raw:
        a = e["attributes"]
        w, h = e["dimension"]
        tag = e["tag"].lower()
        result.append({"mark": a.get("data-mid"), "tag": e["tag"], "class": a.get("class"),
                       **{k: a.get(k) for k in ("name", "id", "href", "alt")},
                       "xpath": e["xpath"]["selenium"], "idxpath": e["xpath"]["idxpath"],
                       "is_button": tag == "button" or (tag == "a" and a.get("class") == "btn") or
                           (tag == "input" and a.get("type", "").lower() in ("button", "submit", "reset")),
                       "location": e["location"], "dimension": e["dimension"], "area": w*h,
                       "shape": w*100//h if h else 0,
                       "text": next((s for s in (e.get("innerText"), a.get("value"), a.get("placeholder"))
                                     if s is not None and s.strip()), None), "neighbor": None})
    add_neighbors(result)
    return result


def intersects(a, b):
    x,y = a["location"]; w,h = a["dimension"]
    xx,yy = b["location"]; ww,hh = b["dimension"]
    return w > 0 and h > 0 and ww > 0 and hh > 0 and min(x+w,xx+ww) > max(x,xx) and min(y+h,yy+hh) > max(y,yy)


def add_neighbors(elements):
    for e in elements:
        x,y = e["location"]; w,h = e["dimension"]
        if h > 100 or w > 600:
            continue
        expanded = {"location": [x-50,y-50], "dimension": [w+100,h+100]}
        words = {}
        for neighbor in elements:
            if neighbor is e or neighbor["dimension"][1] > 100 or not intersects(expanded, neighbor):
                continue
            if neighbor["text"] is not None:
                for word in java_words(neighbor["text"]):
                    words[word.lower()] = None
        # Match the Java StringBuilder's treatment of an initial empty word.
        text = ""
        for word in words:
            if text:
                text += " "
            text += word
        if text:
            e["neighbor"] = text


def units(s):
    raw = s.encode("utf-16-le", errors="surrogatepass")
    return tuple(int.from_bytes(raw[i:i+2], "little") for i in range(0,len(raw),2))


def truncate(s):
    raw = s.encode("utf-16-le", errors="surrogatepass")
    return (raw[:98] if len(raw) > 100 else raw).decode("utf-16-le", errors="surrogatepass")


@lru_cache(maxsize=200000)
def string_distance(a,b):
    if a is None or b is None:
        return 0.0
    a,b = units(truncate(a).lower()),units(truncate(b).lower())
    n = max(len(a),len(b))
    return ((n-distance(a,b))*100//n)/100 if n else 1.0


def equal(a,b):
    return float(a is not None and b is not None and a.lower() == b.lower())


def integer_distance(a,b):
    m = max(a,b)
    return ((m-abs(a-b))*100//m)/100 if m else 1.0


@lru_cache(maxsize=100000)
def word_similarity(a,b):
    if not a or not b:
        return 0.0
    aa,bb = java_words(a),java_words(b)
    total = sum(len(units(w)) for w in aa if any(v.startswith(w) or v.endswith(w) or w.startswith(v) or w.endswith(v) for v in bb))
    denominator = max(len(units(a))-len(aa)+1, len(units(b))-len(bb)+1)
    return min(total/denominator,1.0) if denominator else 0.0


def score(a,b):
    s = 1.5*equal(a["tag"],b["tag"])
    s += sum(1.5*equal(a[k],b[k]) for k in ("name","id"))
    s += sum(.5*string_distance(a[k],b[k]) for k in ("class","href","alt","xpath","idxpath"))
    s += .5*(a["is_button"] == b["is_button"])
    d = math.isqrt(sum((x-y)**2 for x,y in zip(a["location"],b["location"])))
    s += .5*max(100-d,0)/100
    s += sum(.5*integer_distance(a[k],b[k]) for k in ("area","shape"))
    s += 1.5*string_distance(a["text"],b["text"]) + 1.5*word_similarity(a["neighbor"],b["neighbor"])
    return s


def overlap(a,b,threshold=.85):
    x,y = a["location"]; w,h = a["dimension"]
    xx,yy = b["location"]; ww,hh = b["dimension"]
    if not (w > 0 and h > 0 and x <= xx+ww/2 < x+w and y <= yy+hh/2 < y+h):
        return False
    inter = max(min(x+w,xx+ww)-max(x,xx),0)*max(min(y+h,yy+hh)-max(y,yy),0)
    union = (max(x+w,xx+ww)-min(x,xx))*(max(y+h,yy+hh)-min(y,yy))
    return union > 0 and inter/union >= threshold


def descending(scores):
    # Scala sortBy(...).reverse reverses equal-score input order as well.
    return sorted(range(len(scores)), key=lambda i: (scores[i],i), reverse=True)


def rankings(target, old, new):
    if not new:
        return {k: [] for k in ("similo","von","hybrid")}
    group = [a for a in old if overlap(target,a)] or [target]
    # max over old overlap group, then max over each new overlap group.
    best = [max(score(a,b) for a in group) for b in new]
    von = [max([best[j] for j,b in enumerate(new) if overlap(e,b)] or [best[i]]) for i,e in enumerate(new)]
    similo = [score(target,b) for b in new]
    vo = descending(von)
    top = vo[:10]
    hybrid = [top[i] for i in descending([similo[j] for j in top])] + vo[10:]
    return {"similo": descending(similo), "von": vo, "hybrid": hybrid}


def provenance():
    files = sorted((SOURCE / "similo-thesis/src/main").rglob("*"))
    hashes = {str(p.relative_to(SOURCE)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
    return {"repository": "https://github.com/ast-fortiss-tum/web-element-localization-using-similo-like-approaches",
            "revision": REVISION, "source_sha256": hashes,
            "port_version": PORT_VERSION, "port_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "implementation": "Python reimplementation with original browser extractor; release Legacy variants"}
