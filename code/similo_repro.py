"""Check the Similo-style reimplementation against the released Similo benchmark attribute
files (Nass et al.): locate each old target among the new page's candidate widgets and
compare the number of located elements with the authors' published per-site table."""
import glob, json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import views
B = os.path.join(os.path.dirname(__file__), "..", "data", "real", "similo_benchmark")

def props(path):
    d = {}
    for line in open(path, encoding="utf-8", errors="ignore"):
        line = line.rstrip("\n")
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); d[k] = v.replace("\\:", ":").replace("\\=", "=").replace("\\#", "#").replace("\\!", "!").replace("\\ ", " ")
    return d

def conv(p):
    """released attribute files are not lower-cased; apply addMetadata's lower-casing and isValidText"""
    q = {k: (p.get(k).lower() if isinstance(p.get(k), str) and p.get(k) else None) for k in ("tag", "class", "name", "id", "href", "alt", "xpath", "idxpath", "is_button", "neighbor_text", "area", "shape")}
    t = views.similo_text(p.get("text"))
    q["visible_text"] = t or (p.get("value") or "").strip().lower() or (p.get("placeholder") or "").strip().lower() or None
    for k, kk in (("x", "x"), ("y", "y")):
        try: q[kk] = int(p[k])
        except Exception: pass
    return q

def published():
    out, app = {}, None
    for line in open(os.path.join(B, "FinalResultsTable.txt")):
        m = re.match(r"##### Application: (\S+)", line)
        if m: app = m.group(1); out[app] = {}
        elif re.match(r"^\w[\w+ ]*:\s+\d+\s+\d+\s+\d+\s*$", line) and app:
            k, v = line.split(":"); out[app][k.strip()] = [int(x) for x in v.split()]
    return out

def main():
    pub = published(); rows = []; tot = collections.Counter()
    for app in sorted(os.listdir(os.path.join(B, "apps"))):
        d = os.path.join(B, "apps", app)
        tg = {}
        for f in glob.glob(os.path.join(d, "target_widgets", "*.properties")):
            p = props(f); tg[p.get("xpath")] = conv(p)
        cands = [conv(props(f)) for f in glob.glob(os.path.join(d, "candidate_widgets", "*.properties"))]
        ok = n = 0; ok_ng = 0
        for f in glob.glob(os.path.join(d, "[0-9]*.properties")):
            p = props(f); t = tg.get(p["old_xpath"])
            if t is None: continue
            n += 1
            for geom in (True, False):
                best = max(cands, key=lambda c: views.similo_score(t, c, use_geom=geom))
                if best["xpath"] == p["new_xpath"].lower():
                    if geom: ok += 1
                    else: ok_ng += 1
        ps = pub.get(app, {}).get("Similo", [None, None, None])
        rows.append({"app": app, "pairs": n, "located": ok, "located_no_geometry": ok_ng, "published_located": ps[0], "published_total": sum(ps) if ps[0] is not None else None})
        tot["pairs"] += n; tot["located"] += ok; tot["ng"] += ok_ng; tot["pub"] += ps[0] or 0; tot["pubn"] += sum(ps) if ps[0] is not None else 0
    res = {"per_app": rows, "pairs": tot["pairs"], "located": tot["located"], "located_no_geometry": tot["ng"],
           "published_located": tot["pub"], "published_total": tot["pubn"],
           "apps_exact_match": sum(1 for r in rows if r["located"] == r["published_located"])}
    json.dump(res, open(os.path.join(B, "..", "..", "..", "results", "similo_repro.json"), "w"), indent=1)
    print({k: v for k, v in res.items() if k != "per_app"})

if __name__ == "__main__":
    main()
