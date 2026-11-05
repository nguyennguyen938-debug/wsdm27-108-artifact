"""Copy the revision macros that the manuscript needs into manuscript/revision-numbers.tex.
Inputs: results/revision/a1-numbers.tex (revision_a1_numbers.py), a2-numbers.tex (revision_a2_analysis.py) and
a3-numbers.tex (revision_a3_numbers.py), a5-numbers.tex (revision_a5_flips.py) and h1-numbers.tex (revision_h1_counts.py). Values are copied verbatim, except that site* retention contrasts get
explicit signs like retDiff* in numbers.tex; nothing is typed by hand.
A1 and A2 macros are copied when the manuscript uses them or when they are listed in KEEP (the next edit needs them);
every A3, A5 and H1 macro is copied. A few denominators are read directly from saved summaries in results/ (DERIVED below), as are the Table 2 suite sizes
(semantic_rescoring.json, semantic_uncertainty.json) and the Mind2Web sampling parameters (parsed from code/build_m2w.py).
Run from artifact/:  python code/make_revision_numbers.py"""
import json
import re
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
MS = ART.parent / "manuscript"
OUT = MS / "revision-numbers.tex"
DEF = re.compile(r"^\\newcommand\{\\([A-Za-z]+)\}\{.*\}$")
KEEP = {"siteBreakMind", "siteBreakRaw", "siteDiffAxMind", "siteLosoAxMindMin", "siteLosoAxMindMax",
        "siteRetDiffRelabel", "siteRetDiffAll", "sliceBothFrontierPairs"}

defs, from_a3 = {}, set()
for name in ("a1-numbers.tex", "a2-numbers.tex", "a3-numbers.tex", "a5-numbers.tex", "h1-numbers.tex"):
    for line in (ART / "results/revision" / name).read_text(encoding="utf-8").splitlines():
        m = DEF.match(line)
        if m:
            assert m.group(1) not in defs, "duplicate macro " + m.group(1)
            defs[m.group(1)] = line
            if name in ("a3-numbers.tex", "a5-numbers.tex", "h1-numbers.tex"):
                from_a3.add(m.group(1))
assert KEEP <= set(defs), sorted(KEEP - set(defs))
for n in defs:
    if n.startswith("siteRetDiff"):   # same signed format as retDiff* ("%+.2f [%+.2f, %+.2f]")
        x = [float(v) for v in re.findall(r"-?\d+\.\d+", defs[n].split("}{", 1)[1])]
        defs[n] = "\\newcommand{\\%s}{%+.2f [%+.2f, %+.2f]}" % (n, *x)


def J(name):
    return json.loads((ART / "results" / name).read_text(encoding="utf-8"))


SIM, Q7, RR = J("similo_repro.json"), J("m2w_summary_q7.json"), J("reader_retrieval_cuda_summary.json")
FC = J("frontier_extras_q7.json")["fixed_candidate_set"]
CA = J("composed_frontier_audit.json")   # audit_composed_frontier.py; 05-results.tex prints these counts as words
WORD = {3: "three", 5: "five", 10: "ten"}   # KeyError if a regenerated result no longer matches the printed words
RS, UNC = J("semantic_rescoring.json"), J("semantic_uncertainty.json")   # 05d-benchmark.tex: released-suite re-scoring
BUILD = (ART / "code/build_m2w.py").read_text(encoding="utf-8")        # sampling design is a constant in the code
SEED, PER_SITE = (int(v) for v in re.search(r"^SEED, PER_SITE, MAX_TASKS = (\d+), (\d+),", BUILD, re.M).groups())
TRAIN_FILES = re.findall(r"train_\d+\.json", re.search(r"for f in \(([^)]*)\):", BUILD).group(1))
DERIVED = {"simRepLocNoGeom": SIM["located_no_geometry"]}   # Similo port without geometry, as used in Table 1
for name, F in [("brkDen" + nm, Q7["frontier_accuracy"][g]) for g, nm in
                (("llm_mindact", "Mind"), ("llm_rawdom", "Raw"), ("attr", "Attr"), ("similo", "Similo"))] + \
               [("fixDen" + nm, FC[v]) for v, nm in (("mindact", "Mind"), ("rawdom", "Raw"))]:
    k = F["n"] * F["acc_clean"]                              # break-rate denominator: frontier pairs correct before
    assert abs(k - round(k)) < 1e-6, name
    DERIVED[name] = round(k)
for v, sv in (("mindact", "Ma"), ("rawdom", "Raw")):
    fr = RR["views"][v]["frontier"]["single_operators"]["True"]
    for r, sr in (("minilm", "Mini"), ("cross_encoder", "Ce")):
        DERIVED["retReader" + sv + sr + "Den"] = fr[r]["clean_correct"]
DERIVED.update(RescoreScenariosN=RS["scenarios"], RescoreStatesN=RS["validated_restored_states"],
               RescoreTrialsN=RS["published_trials"], RescoreRetainedN=RS["membership_counts"]["outside"],
               RescorePoliciesWord=WORD[len(RS["groups"]["all"]["hits"])], RescoreRepeatsWord=WORD[RS["sweeps_per_cell"]],
               RescoreBootDraws="{:,}".format(UNC["bootstrap_draws"]),
               mwSampleTrainFiles=len(TRAIN_FILES), mwSamplePerSite=PER_SITE, mwSampleSeed=SEED)
DERIVED["composedNodeN"] = WORD[CA["baseline_and_composed_ax_node_count"]]
DERIVED["composedRelabelN"] = WORD[CA["composed_operator_applied_counts"]["RELABEL"]]
for n, v in DERIVED.items():
    assert n not in defs, "duplicate macro " + n
    defs[n] = "\\newcommand{\\%s}{%s}" % (n, v)
KEEP |= set(DERIVED)
sources = [MS / "main.tex", MS / "supplement.tex"] + sorted(MS.glob("sections/*.tex")) + sorted(MS.glob("tables/*.tex"))
text = "".join(p.read_text(encoding="utf-8") for p in sources)
others = "".join(p.read_text(encoding="utf-8") for p in MS.glob("*.tex") if p != OUT)
clash = [n for n in defs if re.search(r"\\newcommand\{\\%s\}" % n, others)]
assert not clash, "macro already defined elsewhere in manuscript/: %s" % clash
used = [line for n, line in defs.items() if n in KEEP or n in from_a3 or re.search(r"\\%s(?![A-Za-z])" % n, text)]
OUT.write_text("% Generated by artifact/code/make_revision_numbers.py from results/revision/a1-numbers.tex, a2-numbers.tex, a3-numbers.tex, a5-numbers.tex, h1-numbers.tex and results/*.json summaries; do not edit.\n"
               "% Sample numbers: 546 surveyed Mind2Web steps, 449 released ReproBreak cases, 32 designed scenarios.\n"
               + "\n".join(used) + "\n", encoding="utf-8", newline="\n")
print("revision macros copied:", len(used), "of", len(defs))
