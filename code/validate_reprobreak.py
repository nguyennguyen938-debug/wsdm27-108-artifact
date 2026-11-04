"""Validate an explicitly initial-state sub-benchmark, not full Cypress replay.

Cross-version oracle: same absolute DOM path, tag, grid ID, row coordinate,
column, text and form value. Independently replay old and new released selectors
and require the old selector to fail on the new release. No model predictions
enter eligibility. Repeated mined locators for the same target are deduplicated.
The source tests are stateful, so membership here does not reproduce their
later assertions or validate every ReproBreak-mined correspondence.
"""
from collections import Counter
import gzip
import json

from axtree import AXEngine
from capture_reprobreak import OUT, ROOT, locate
import pages
import views


def identity(root, mark):
    el = pages.by_mid(root).get(mark)
    if el is None:
        return None
    parents = [el, *el.iterancestors()]
    row = next((e for e in parents if "slick-row" in (e.get("class") or "").split()), None)
    cell = next((e for e in parents if "slick-cell" in (e.get("class") or "").split()), None)
    grid = next((e for e in parents if (e.get("id") or "").startswith("grid")), None)
    import re
    top = re.search(r"(?:^|;)\s*top\s*:\s*([^;]+)", row.get("style", "")) if row is not None else None
    column = next((c for c in (cell.get("class", "").split() if cell is not None else []) if re.fullmatch(r"l\d+", c)), None)
    return {"path": pages.abs_xpath(el), "tag": el.tag, "text": pages.full_text(el, 10000),
            "value": el.get("value"), "grid": grid.get("id") if grid is not None else None,
            "row_top": top[1].strip() if top else None, "column": column}


def mapping(old, new):
    oldpaths = {pages.abs_xpath(e): e.get("data-mid") for e in old.iter() if isinstance(e.tag, str) and e.get("data-mid")}
    return {e.get("data-mid"): oldpaths.get(pages.abs_xpath(e)) for e in new.iter()
            if isinstance(e.tag, str) and e.get("data-mid")}


def replay(page, selector):
    loc = locate(page, selector)
    return loc.evaluate_all("es => es.map(e=>e.getAttribute('data-mid'))")


def main():
    engine = AXEngine(viewport={"width": 1200, "height": 1020})
    case_rows, unique, route_rows = [], {}, []
    try:
        for p in sorted(OUT.glob("*.json.gz")):
            with gzip.open(p, "rt") as f:
                record = json.load(f)
            ver = record["versions"]
            if any("error" in v for v in ver.values()):
                case_rows.extend({"id": c["id"], "route": record["route"], "eligible": False,
                                  "reason": "capture_failed"} for c in record["cases"])
                continue
            htmls = {k: gzip.open(OUT / v["file"], "rt").read() for k, v in ver.items()}
            roots = {k: pages.parse(h) for k, h in htmls.items()}
            maps = mapping(roots["old"], roots["new"])
            remapped = [{**v, "mark": maps.get(v["mark"], "UNMAPPED:"+v["mark"]) if v["mark"] else None}
                        for v in ver["new"]["frozen_ax"]]
            frontier = views.ax_signature(ver["old"]["frozen_ax"]) == views.ax_signature(remapped)
            route_rows.append({"route": record["route"], "pointed_ax_equal": frontier,
                               "unmapped_new_dom": sum(m is None for m in maps.values())})
            browser_pages = {k: engine.ctx.new_page() for k in ver}
            try:
                for k, page in browser_pages.items():
                    page.set_content(htmls[k], wait_until="domcontentloaded")
                for c in record["cases"]:
                    row = {"id": c["id"], "route": record["route"], "eligible": False}
                    case_rows.append(row)
                    if not c["initial_state_compatible"]:
                        row["reason"] = "failed_initial_screen"
                        continue
                    targets = {k: v["targets"][str(c["id"])] for k, v in ver.items()}
                    identities = {k: identity(roots[k], t["mark"]) for k, t in targets.items()}
                    if identities["old"] != identities["new"]:
                        row["reason"] = "identity_mismatch"
                        row["identity"] = identities
                        continue
                    results = {"old_on_old": replay(browser_pages["old"], targets["old"]["selector"]),
                               "old_on_new": replay(browser_pages["new"], targets["old"]["selector"]),
                               "new_on_new": replay(browser_pages["new"], targets["new"]["selector"])}
                    row["replay"] = results
                    if results["old_on_old"] != [targets["old"]["mark"]] or results["new_on_new"] != [targets["new"]["mark"]]:
                        row["reason"] = "frozen_replay_mismatch"
                        continue
                    if results["old_on_new"] == [targets["new"]["mark"]]:
                        row["reason"] = "no_initial_locator_break"
                        continue
                    if not all(locate(browser_pages[k], t["selector"]).is_visible() for k, t in targets.items()):
                        row["reason"] = "frozen_target_not_visible"
                        continue
                    row.update(eligible=True, reason="validated_initial_locator_break",
                               old_mark=targets["old"]["mark"], new_mark=targets["new"]["mark"],
                               pointed_ax_equal=frontier)
                    key = (record["route"], row["old_mark"], row["new_mark"])
                    if key not in unique:
                        unique[key] = {**row, "source_case_ids": [], "identity": identities["old"],
                                       "old_selector": targets["old"]["selector"], "new_selector": targets["new"]["selector"]}
                    unique[key]["source_case_ids"].append(c["id"])
            finally:
                for page in browser_pages.values():
                    page.close()
    finally:
        engine.close()
    out = {"protocol": "initial-oracle-v1", "source_protocol": "initial-state-v2",
           "full_benchmark_cases": 449, "full_benchmark_commit_pairs": 56,
           "evaluated_commit_pairs": 1, "case_count": len(case_rows),
           "eligible_mined_cases": sum(r["eligible"] for r in case_rows),
           "unique_targets": len(unique), "eligible_routes": len({r["route"] for r in unique.values()}),
           "unique_targets_inside_frontier": sum(r["pointed_ax_equal"] for r in unique.values()),
           "exclusion_counts": dict(Counter(r["reason"] for r in case_rows if not r["eligible"])),
           "scope_warning": "One chosen commit pair, initial states only; not full released Cypress test-state replay. No independent-commit confidence interval is possible.",
           "routes": route_rows, "cases": case_rows, "targets": list(unique.values())}
    (ROOT / "results/reprobreak_initial_validation.json").write_text(json.dumps(out, indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k not in ("routes", "cases", "targets")}, indent=2))


if __name__ == "__main__":
    main()
