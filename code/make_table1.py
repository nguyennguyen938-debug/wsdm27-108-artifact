"""Rebuild Table 1 using only the two Mind2Web summary files."""
import hashlib,json
from pathlib import Path
from make_tables import ROWS,pm,pct
ROOT=Path(__file__).resolve().parents[1]

def main():
    S=json.loads((ROOT/'results/m2w_summary_q7.json').read_text())
    S2=json.loads((ROOT/'results/m2w_summary_q7_lf2.json').read_text())
    G,F=S['grounders'],S['frontier_accuracy']
    import os
    MS=str(ROOT.parent/'manuscript')
    (Path(MS)/'tables').mkdir(parents=True, exist_ok=True)
    # ---------------- Table 1 (synthetic drift only)
    two = S2 is not None
    L = ["\\begin{tabular}{@{}llrrrrr" + ("rr" if two else "") + "@{}}\\toprule",
         "& & & \\multicolumn{2}{c}{Inside frontier} & \\multicolumn{2}{c}{Composed op.\\ (All)}" + (" & \\multicolumn{2}{c}{Label-free sent.}" if two else "") + " \\\\",
         "\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}" + ("\\cmidrule(lr){8-9}" if two else ""),
         "Grounder & Input & Clean & Break & $\\Delta$acc & Acc. & Break" + (" & Clean & All" if two else "") + " \\\\\\midrule"]
    for key, name, inp in ROWS:
        g = G[key]; f = F[key]
        brk = pct(f["break_rate"]) if not f.get("break_ci") or f["break_rate"] == 0 else pm(f["break_ci"])
        cells = [pm(g["BASE"]["acc"]), brk, "%+.0f" % (100 * f["net_change"]), pm(g["ALL"]["acc"]), pct(g["ALL"]["break_rate"][0])]
        if two:
            if inp == "intent": cells += [pm(S2["grounders"][key]["BASE"]["acc"]), pm(S2["grounders"][key]["ALL"]["acc"])]
            else: cells += ["n/a", "n/a"]   # replay rows never read the step sentence
        L.append("%s & %s & %s\\\\" % (name, inp, " & ".join(cells)))
        if key in ("similo",): L.append("\\addlinespace[2pt]")
    L.append("\\bottomrule\\end{tabular}")
    open(os.path.join(MS, "tables", "tab_main.tex"), "w").write("\n".join(L) + "\n")

    provenance={'inputs':{},'table_sha256':hashlib.sha256((Path(MS)/'tables/tab_main.tex').read_bytes()).hexdigest()}
    for name in ['m2w_summary_q7.json','m2w_summary_q7_lf2.json']:
        provenance['inputs'][name]=hashlib.sha256((ROOT/'results'/name).read_bytes()).hexdigest()
    (ROOT/'results/table1_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print('Table 1 regenerated from the two independent Mind2Web summaries.')

if __name__=='__main__':
    main()
