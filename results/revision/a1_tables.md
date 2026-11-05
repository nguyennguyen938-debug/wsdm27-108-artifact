
### T01 Table 1 denominators (all counts are of the 546 sampled steps or of step-variant pairs, not of the field)

| row | Clean n (steps) | Frontier pairs (Break and dAcc) | Frontier correct before (Break denominator) | Frontier breaks | Composed n (steps) | Composed correct before (Break denominator) | Composed breaks | Label-free Clean n | Label-free All n |
|---|---|---|---|---|---|---|---|---|---|
| Replay: absolute XPath | 546 | 1100 | 1100 | 532 | 546 | 546 | 545 | n/a | n/a |
| Replay: id-anchored XPath | 546 | 1100 | 1100 | 873 | 546 | 546 | 545 | n/a | n/a |
| Replay: attribute locator | 546 | 1100 | 1100 | 636 | 546 | 546 | 523 | n/a | n/a |
| Replay: role + name | 546 | 1100 | 838 | 0 | 546 | 425 | 307 | n/a | n/a |
| Similo (geometry-free) | 546 | 1100 | 1023 | 134 | 546 | 522 | 336 | n/a | n/a |
| Lexical, AX names | 546 | 1100 | 471 | 0 | 546 | 238 | 137 | 535 | 535 |
| MiniLM, MindAct view | 546 | 1100 | 364 | 44 | 546 | 178 | 71 | 535 | 535 |
| MiniLM, AX | 546 | 1100 | 519 | 0 | 546 | 264 | 116 | 535 | 535 |
| LLM, raw DOM | 546 | 1100 | 411 | 97 | 546 | 203 | 99 | 535 | 535 |
| LLM, MindAct view | 546 | 1100 | 503 | 68 | 546 | 248 | 128 | 535 | 535 |
| LLM, AX | 546 | 1100 | 596 | 0 | 546 | 302 | 113 | 535 | 535 |

Frontier pairs = single-operator variants whose AX signature equals the clean page's, pooled over Attr, Wrap, Relabel, Reorder, NavMove (546+518+20+16+0 = 1100). The 12 composed (All) variants that also preserve AX are not in the 1100 (analyze_m2w.py pools OPS[:-1]); with them the uncached re-issue covers 1112 prompts. Label-free columns use the 535 of 546 steps that have a label-free sentence; Relabel applies to 369 of 546 steps (label-quoting) and to 360 of 535 (label-free). Break = wrong after / correct before; its CI in Table 1 is the task-cluster bootstrap stored in the summary.

### T10a Frontier composition by operator (546 sampled steps, 73 tasks, 40 websites)

| operator | applied (of 546) | no-op, not applied | AX kept (in frontier) | share of the 1100 | AX kept / applied [95% CI] | same when hidden markers ignored |
|---|---|---|---|---|---|---|
| Attr | 546 | 0 | 546 | 49.6 | 100.0 [100.0, 100.0] | yes |
| Wrap | 545 | 1 | 518 | 47.1 | 95.0 [91.4, 97.8] | yes |
| Relabel | 369 | 177 | 20 | 1.8 | 5.4 [1.3, 10.8] | yes |
| Reorder | 545 | 1 | 16 | 1.5 | 2.9 [0.0, 7.4] | yes |
| Navmove | 242 | 304 | 0 | 0.0 | 0.0 [0.0, 0.0] | yes |
| All | 546 | 0 | 12 | (composed, outside the 1100) | 2.2 [0.0, 5.8] | yes |

Attr + Wrap = 1064 of 1100 (96.7%). Relabel and Reorder together = 36; NavMove = 0. Applied-but-AX-changed = applied - kept. A no-op (operator did not apply) is the identity and is not in any denominator.

### T10b Selection changes inside the frontier, by grounder and operator (from the summary; changes / AX-kept pairs)

| row | Attr | Wrap | Relabel | Reorder | Navmove | All (composed) |
|---|---|---|---|---|---|---|
| Replay: absolute XPath | 0/546 | 518/518 | 0/20 | 14/16 | - | 12/12 |
| Replay: id-anchored XPath | 496/546 | 364/518 | 0/20 | 13/16 | - | 12/12 |
| Replay: attribute locator | 444/546 | 184/518 | 1/20 | 7/16 | - | 12/12 |
| Replay: role + name | 0/546 | 0/518 | 0/20 | 0/16 | - | 0/12 |
| Similo (geometry-free) | 63/546 | 81/518 | 2/20 | 0/16 | - | 2/12 |
| Lexical, AX names | 0/546 | 0/518 | 0/20 | 0/16 | - | 0/12 |
| MiniLM, MindAct view | 20/546 | 88/518 | 4/20 | 4/16 | - | 3/12 |
| MiniLM, AX | 0/546 | 0/518 | 0/20 | 0/16 | - | 0/12 |
| LLM, raw DOM | 288/546 | 165/518 | 6/20 | 6/16 | - | 10/12 |
| LLM, MindAct view | 35/546 | 118/518 | 6/20 | 4/16 | - | 7/12 |
| LLM, AX | 0/546 | 0/518 | 0/20 | 0/16 | - | 0/12 |

### T10c Breaks inside the frontier, by grounder and operator (wrong after / correct before; local data, counts only)

| row | Attr | Wrap | Relabel | Reorder | Navmove | All (12 composed) | Pooled over the five single operators |
|---|---|---|---|---|---|---|---|
| Replay: absolute XPath | 0/546 (0%) | 518/518 (100%) | 0/20 (0%) | 14/16 (88%) | - | 12/12 (100%) | 532/1100 |
| Replay: id-anchored XPath | 496/546 (91%) | 364/518 (70%) | 0/20 (0%) | 13/16 (81%) | - | 12/12 (100%) | 873/1100 |
| Replay: attribute locator | 444/546 (81%) | 184/518 (36%) | 1/20 (5%) | 7/16 (44%) | - | 12/12 (100%) | 636/1100 |
| Replay: role + name | 0/425 (0%) | 0/410 (0%) | 0/2 (0%) | 0/1 (0%) | - | 0/0 | 0/838 |
| Similo (geometry-free) | 51/522 (10%) | 81/496 (16%) | 2/4 (50%) | 0/1 (0%) | - | 0/0 | 134/1023 |
| Lexical, AX names | 0/238 (0%) | 0/231 (0%) | 0/2 (0%) | 0/0 | - | 0/0 | 0/471 |
| MiniLM, MindAct view | 14/178 (8%) | 26/173 (15%) | 3/8 (38%) | 1/5 (20%) | - | 2/4 (50%) | 44/364 |
| MiniLM, AX | 0/264 (0%) | 0/252 (0%) | 0/2 (0%) | 0/1 (0%) | - | 0/0 | 0/519 |
| LLM, raw DOM | 47/203 (23%) | 44/191 (23%) | 5/11 (45%) | 1/6 (17%) | - | 4/4 (100%) | 97/411 |
| LLM, MindAct view | 18/248 (7%) | 46/238 (19%) | 4/11 (36%) | 0/6 (0%) | - | 3/4 (75%) | 68/503 |
| LLM, AX | 0/302 (0%) | 0/292 (0%) | 0/2 (0%) | 0/0 | - | 0/0 | 0/596 |

Pooled column equals the Table 1 Break numerator and denominator (asserted). Task-cluster bootstrap intervals (2000 draws, seed 7) for each cell are in a1_numbers.json under T10_breaks (break_rate_ci). Cells with few pairs (Relabel 20, Reorder 16, composed 12) rest on very few tasks; do not read them as rates for the field.

### T03 Table 2 Inside column (semantic_rescoring.json groups.inside; no interval, D6 a)

| policy | Inside (10): % (hits) | Inside rank (competition) | All (32) | Retained (22) | hits in the 2 class-level-zero controls |
|---|---|---|---|---|---|
| A | 30.0 (3/10) | 5 | 46.9 (15/32) | 54.5 (12/22) | 2 |
| B | 40.0 (4/10) | 4 | 34.4 (11/32) | 31.8 (7/22) | 2 |
| B2 | 100.0 (10/10) | 1 | 53.1 (17/32) | 31.8 (7/22) | 2 |
| C | 100.0 (10/10) | 1 | 62.5 (20/32) | 45.5 (10/22) | 2 |
| D | 100.0 (10/10) | 1 | 84.4 (27/32) | 77.3 (17/22) | 2 |

Inside + Retained hits equal All hits for every policy (asserted). RESCORE.md says dropping the two class-level-zero controls gives 8/30 inside, so both controls are inside; every policy hit both (All minus all_without_zero_controls = 2 for every policy), so on the 8 non-control inside scenarios the hits are A 1, B 2, B2 8, C 8, D 8. This last line is derived, not stored as such.

### T11a ReproBreak entry funnel (counts of released cases)

| stage | n | note |
|---|---|---|
| released break cases | 449 | 4 repositories: ghiscoding/angular-slickgrid 258, microsoft/playwright 50, nasa/openmct 48, tryghost/koenig 93; 56 commit pairs |
| pair 1 (all cases of one commit pair) | 210 | 46.8% of 449; largest of the 56 pairs (next largest 35, in tryghost/koenig); 17 routes |
| capture failed (both GraphQL-route page versions never loaded rows) | 8 | 2 page captures failed, 32 succeeded |
| screened | 202 | initial-state candidate screen of capture_reprobreak.py (target unique and visible in both versions; tag, text, column, row top equal) |
| failed initial screen | 120 | excluded; reasons below |
| passed screen and validate_reprobreak.py | 82 | old and new unique visible match, equal identity, old selector fails on new release; no later exclusion (identity_mismatch, frozen_replay_mismatch, no_initial_locator_break, frozen_target_not_visible all 0) |
| unique targets after dedup (route, old mark, new mark) | 43 | on 8 routes; all 43 inside the pointed-AX frontier |
| pair 2 (menu probe) | 33 | next largest pair in the same repository; first two cases in source order, IDs 1169, 1170; two targets, outside the frontier |

### T11b Why 120 screened cases were excluded (first failing check, in the order old target, new target, tag, text, column, row top)

| reason | cases (first failing check) | cases (any check, overlapping) |
|---|---|---|
| differs_text | 58 | 58 |
| old_locator_not_resolved | 29 | 29 |
| old_no_match | 11 | 11 |
| old_several_matches | 8 | 8 |
| differs_column | 5 | 51 |
| new_locator_not_resolved | 5 | 34 |
| differs_row_top | 4 | 16 |
| new_no_match (never first) | 0 | 11 |
| new_several_matches (never first) | 0 | 8 |

locator_not_resolved = the old or new locator raised an exception while being parsed or located (reason text not stored here). no_match / several_matches = selector matched 0 or more than 1 element. The saved result file stores only the label failed_initial_screen; this split was recomputed from the local snapshot records and equals the stored 120 (asserted, same case ids).

### T11c Routes of pair 1

| route | cases | capture failed | failed screen | eligible | unique targets | pointed AX equal (old vs new, route level) |
|---|---|---|---|---|---|---|
| /autoheight | 2 | 0 | 2 | 0 | 0 | yes |
| /composite-editor | 49 | 0 | 14 | 35 | 16 | yes |
| /context | 7 | 0 | 0 | 7 | 2 | yes |
| /custom-tooltip | 10 | 0 | 0 | 10 | 10 | yes |
| /draggrouping | 13 | 0 | 13 | 0 | 0 | yes |
| /editor | 31 | 0 | 9 | 22 | 9 | yes |
| /frozen | 24 | 0 | 22 | 2 | 1 | yes |
| /graphql-nopage | 8 | 8 | 0 | 0 | 0 | capture failed |
| /gridstate | 2 | 0 | 0 | 2 | 1 | yes |
| /gridtabs | 4 | 0 | 4 | 0 | 0 | yes |
| /grouping | 12 | 0 | 12 | 0 | 0 | yes |
| /odata | 1 | 0 | 0 | 1 | 1 | yes |
| /resize-by-content | 2 | 0 | 2 | 0 | 0 | yes |
| /rowmove | 6 | 0 | 6 | 0 | 0 | yes |
| /trading | 3 | 0 | 3 | 0 | 0 | no |
| /tree-data-hierarchical | 32 | 0 | 29 | 3 | 3 | yes |
| /tree-data-parent-child | 4 | 0 | 4 | 0 | 0 | no |
