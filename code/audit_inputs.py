"""Measure snapshot restoration coverage and both label-information channels.

Capture-time boxes are a reference, NOT a paired full-resource browser replay.
Discrepancies cannot be causally attributed solely to missing CSS or JavaScript.
No model calls; all rendering is offline with JavaScript and network disabled.
"""
from collections import Counter
import gzip
import hashlib
import json
import re
from pathlib import Path

from axtree import AXEngine
import labelfree as LF
import pages
import run_m2w as M
import views

ROOT = Path(__file__).resolve().parents[1]


def has_capture_box(element):
    if element is None or not element.get("data-bbox"):
        return None
    try:
        x, y, w, h = map(float, element.get("data-bbox").split(","))
        return w > 0 and h > 0
    except ValueError:
        return None


def main():
    engine = AXEngine()
    compiled = {r["sid"]: r for r in M.load_jsonl(str(ROOT / "results/m2w_compiled.jsonl"))}
    lf = {r["sid"]: r for r in M.load_jsonl(str(ROOT / "results/m2w_compiled_lf2.jsonl"))}
    rows = []
    try:
        for i, r in enumerate(M.index()):
            path = ROOT / "data/m2w_pages" / r["page"]
            html = path.read_text()
            if hashlib.sha256(html.encode()).hexdigest() != r["sha256"]:
                raise ValueError(f"Normalized page differs from index: {r['sid']}")
            root = pages.parse(html)
            marks = pages.by_mid(root)
            boxes = [has_capture_box(marks.get(m)) for m in r["pos"]]
            present = [m for m in r["pos"] if m in marks]
            page = engine.ctx.new_page()
            try:
                page.set_content(html, wait_until="domcontentloaded")
                rendered = page.evaluate('''mids => Array.from(document.querySelectorAll('[data-mid]'))
                    .filter(e => mids.includes(e.getAttribute('data-mid'))).map(e => {
                        const b=e.getBoundingClientRect(), s=getComputedStyle(e);
                        return {mark:e.getAttribute('data-mid'), visible:b.width>0 && b.height>0 &&
                            s.visibility!=='hidden' && s.visibility!=='collapse' && s.display!=='none'};
                    })''', r["pos"])
            finally:
                page.close()
            ax = views.ax_view(engine.ax(html))
            ax_cands = views.ax_candidates(ax)
            recorded_label = re.sub(r"^\[[^\]]*\]\s*", "", r["action_repr"]).split("->")[0].strip()
            names = [c["name"] for c in ax_cands if views.hit(root, c["mark"], r["pos"], marks)][:2]
            label_words = LF.words(" ".join([recorded_label] + names))
            new_words = LF.words(compiled.get(r["sid"], {}).get("new_label"))
            banned = sorted(set(label_words) | set(new_words))
            intent = lf.get(r["sid"], {}).get("query")
            row = {"sid": r["sid"], "task_id": r["task_id"], "website": r["website"],
                   "in_saved_view_cohort": (ROOT / "data/m2w_views" / (r["sid"] + ".json.gz")).exists(),
                   "capture_any_positive_box": any(b is True for b in boxes),
                   "capture_all_boxes_known": all(b is not None for b in boxes),
                   "normalized_gold_absent": not present,
                   "browser_gold_absent": not rendered,
                   "restored_gold_visible": any(e["visible"] for e in rendered),
                   "gold_mark_in_pruned_ax": any(n["mark"] in r["pos"] for n in ax),
                   "gold_action_reachable_in_ax_candidates": any(views.hit(root, c["mark"], r["pos"], marks) for c in ax_cands),
                   "lf2_available": bool(intent), "has_label_content_words": bool(banned),
                   "task_old_label_overlap": LF.quotes(r["task"], label_words),
                   "task_new_label_overlap": LF.quotes(r["task"], new_words),
                   "task_any_label_overlap": LF.quotes(r["task"], banned),
                   "lf2_any_label_overlap": LF.quotes(intent, banned) if intent else None}
            rows.append(row)
            if (i + 1) % 50 == 0:
                print("audited", i + 1, flush=True)
    finally:
        engine.close()
    counters = {k: sum(bool(x[k]) for x in rows) for k in rows[0] if isinstance(rows[0][k], bool)}
    capture_visible = [r for r in rows if r["capture_any_positive_box"]]
    eligible = [r for r in rows if r["lf2_available"]]
    strata = Counter((r["lf2_any_label_overlap"], r["task_any_label_overlap"]) for r in eligible)
    result = {"n": len(rows), "chromium": engine.version, "counts": counters,
              "saved_view_cohort_n": sum(r["in_saved_view_cohort"] for r in rows),
              "capture_visible_n": len(capture_visible),
              "capture_visible_but_restored_not_visible": sum(not r["restored_gold_visible"] for r in capture_visible),
              "capture_visible_but_no_reachable_ax_candidate": sum(not r["gold_action_reachable_in_ax_candidates"] for r in capture_visible),
              "lf2_n": len(eligible),
              "label_channel_strata": [{"sentence_overlap": s, "task_overlap": t, "n": n} for (s, t), n in sorted(strata.items())],
              "interpretation": "Recorded-box/restored-browser discrepancy; not a causal estimate of CSS/script removal. Label overlap is a lexical proxy, not proof of semantic leakage.",
              "source_index_sha256": hashlib.sha256((ROOT / "data/m2w_index.jsonl").read_bytes()).hexdigest()}
    (ROOT / "results/input_audit_rows.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (ROOT / "results/input_audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
