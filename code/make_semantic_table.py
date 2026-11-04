"""Render the released-suite re-scoring table from validated aggregate results.
Revision (T03): adds a descriptive Inside (10) column, score and hit count, no interval. `--out DIR` writes DIR/tables/ and DIR/semantic-uncertainty-numbers.tex
instead of manuscript/ (used to test this copy without touching the manuscript). Outside artifact/code/, set
WEBSHAPE_ARTIFACT to the artifact/ directory."""
import argparse,json,os
from pathlib import Path
ROOT=Path(os.environ.get('WEBSHAPE_ARTIFACT') or Path(__file__).resolve().parents[1])
ap=argparse.ArgumentParser(); ap.add_argument('--out',type=Path,default=ROOT.parent/'manuscript'); OUT=ap.parse_args().out
(OUT/'tables').mkdir(parents=True,exist_ok=True)
d=json.loads((ROOT/'results/semantic_rescoring.json').read_text())
u=json.loads((ROOT/'results/semantic_uncertainty.json').read_text())
a,b,i=d['groups']['all'],d['groups']['outside'],d['groups']['inside']
labels={'A':'A: hardcoded','B':'B: structural','B2':'B2: det. repair','C':'C: LLM repair','D':'D: semantic'}
lines=[r'\begin{tabular}{@{}lrrrc@{}}\toprule',r'Policy & All (32) & Inside (10) & Retained (22) & Rank\\\midrule']
for p in labels:
 q=u['policies'][p]
 cell=lambda group: f"{100*q[group]:.1f} [{100*q[group+'_ci'][0]:.1f}, {100*q[group+'_ci'][1]:.1f}]"
 inside=f"{100*i['accuracy'][p]:.1f} ({i['hits'][p]}/{i['n']})"   # descriptive only: 10 scenarios, no interval
 lines.append(f"{labels[p]} & {cell('before')} & {inside} & {cell('after')} & {a['rank'][p]}$\\to${b['rank'][p]} \\\\")
lines.append(r'\bottomrule\end{tabular}')
(OUT/'tables/tab_semantic.tex').write_text('\n'.join(lines)+'\n',newline='\n')
fmt=lambda x:f'{100*x:.1f}'
pair=u['pairs']['A-C'];rank=u['policies']['A']
macros={
 'RescoreACBefore':f"{fmt(pair['before_gap'])} [{fmt(pair['before_gap_ci'][0])}, {fmt(pair['before_gap_ci'][1])}]",
 'RescoreACAfter':f"{fmt(pair['after_gap'])} [{fmt(pair['after_gap_ci'][0])}, {fmt(pair['after_gap_ci'][1])}]",
 'RescoreACShift':f"{fmt(pair['gap_shift'])} [{fmt(pair['gap_shift_ci'][0])}, {fmt(pair['gap_shift_ci'][1])}]",
 'RescoreARankCI':f"[{rank['rank_change_ci'][0]:.0f}, {rank['rank_change_ci'][1]:.0f}]",
 'RescoreAllRankCIs':', '.join(f"{p} [{q['rank_change_ci'][0]:.0f}, {q['rank_change_ci'][1]:.0f}]"
                            for p,q in u['policies'].items())}
(OUT/'semantic-uncertainty-numbers.tex').write_text('\n'.join(
 '\\newcommand{\\'+k+'}{'+v+'}' for k,v in macros.items())+'\n',newline='\n')
