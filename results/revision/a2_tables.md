### Slice sizes (steps)

| slice | n steps |
|---|---|
| full | 546 |
| ax_reachable | 510 |
| visible | 520 |
| both | 504 |
| visible and not AX-reachable | 16 |
| AX-reachable and not visible | 6 |
| neither | 20 |

### T07 frontier pairs by operator in each slice (pairs = step x single operator, applicable and AX-preserved)

| slice | steps | ATTR | WRAP | RELABEL | REORDER | NAVMOVE | total |
|---|---|---|---|---|---|---|---|
| full | 546 | 546 | 518 | 20 | 16 | 0 | 1100 |
| ax_reachable | 510 | 510 | 485 | 4 | 1 | 0 | 1000 |
| visible | 520 | 520 | 492 | 4 | 1 | 0 | 1017 |
| both | 504 | 504 | 479 | 4 | 1 | 0 | 988 |

### T07 slice 'full': clean acc, frontier break, composed (task-cluster bootstrap, 2000 draws, seed 20261103)

| grounder | n steps | clean acc % | break k/n | break % (frontier) | frontier pairs | dAcc pp | composed n | composed acc % | composed break % |
|---|---|---|---|---|---|---|---|---|---|
| Replay: absolute XPath | 546 | 100.0 [100.0, 100.0] | 532/1100 | 48.4 [47.4, 49.1] | 1100 | -48.4 | 546 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: id-anchored XPath | 546 | 100.0 [100.0, 100.0] | 873/1100 | 79.4 [75.8, 83.3] | 1100 | -79.4 | 546 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: attribute locator | 546 | 100.0 [100.0, 100.0] | 636/1100 | 57.8 [53.9, 61.8] | 1100 | -57.8 | 546 | 4.2 [2.5, 6.3] | 95.8 [93.7, 97.5] |
| Replay: role + name | 546 | 77.8 [72.4, 82.5] | 0/838 | 0.0 [0.0, 0.0] | 1100 | +0.0 | 546 | 22.3 [17.6, 27.3] | 72.2 [66.7, 77.6] |
| Similo (geometry-free) | 546 | 95.6 [91.1, 98.9] | 134/1023 | 13.1 [10.2, 16.1] | 1100 | -12.1 | 546 | 35.0 [29.5, 40.1] | 64.4 [59.2, 70.0] |
| Lexical, AX names | 546 | 43.6 [38.7, 48.4] | 0/471 | 0.0 [0.0, 0.0] | 1100 | +0.0 | 546 | 20.7 [17.0, 24.4] | 57.6 [51.3, 63.6] |
| MiniLM, MindAct view | 546 | 32.6 [28.7, 36.7] | 44/364 | 12.1 [9.0, 14.8] | 1100 | -3.1 | 546 | 22.2 [18.6, 26.1] | 39.9 [32.9, 47.6] |
| MiniLM, AX | 546 | 48.4 [42.2, 54.3] | 0/519 | 0.0 [0.0, 0.0] | 1100 | +0.0 | 546 | 29.3 [24.9, 33.9] | 43.9 [36.8, 51.1] |
| LLM, raw DOM | 546 | 37.2 [31.8, 42.2] | 97/411 | 23.6 [17.8, 29.6] | 1100 | -1.3 | 546 | 26.7 [22.1, 31.6] | 48.8 [40.4, 56.4] |
| LLM, MindAct view | 546 | 45.4 [40.6, 50.0] | 68/503 | 13.5 [10.6, 16.7] | 1100 | -3.9 | 546 | 28.0 [23.7, 32.6] | 51.6 [44.2, 58.5] |
| LLM, AX | 546 | 55.3 [50.3, 60.2] | 0/596 | 0.0 [0.0, 0.0] | 1100 | +0.0 | 546 | 37.7 [32.8, 42.6] | 37.4 [31.4, 44.0] |

### T07 slice 'ax_reachable': clean acc, frontier break, composed (task-cluster bootstrap, 2000 draws, seed 20261103)

| grounder | n steps | clean acc % | break k/n | break % (frontier) | frontier pairs | dAcc pp | composed n | composed acc % | composed break % |
|---|---|---|---|---|---|---|---|---|---|
| Replay: absolute XPath | 510 | 100.0 [100.0, 100.0] | 485/1000 | 48.5 [47.5, 49.2] | 1000 | -48.5 | 510 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: id-anchored XPath | 510 | 100.0 [100.0, 100.0] | 796/1000 | 79.6 [76.0, 83.1] | 1000 | -79.6 | 510 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: attribute locator | 510 | 100.0 [100.0, 100.0] | 575/1000 | 57.5 [53.6, 61.3] | 1000 | -57.5 | 510 | 4.1 [2.5, 6.1] | 95.9 [93.9, 97.5] |
| Replay: role + name | 510 | 83.3 [79.1, 87.7] | 0/838 | 0.0 [0.0, 0.0] | 1000 | +0.0 | 510 | 23.9 [19.5, 28.8] | 72.2 [67.0, 77.0] |
| Similo (geometry-free) | 510 | 99.0 [98.1, 99.8] | 121/991 | 12.2 [9.6, 14.7] | 1000 | -12.0 | 510 | 35.9 [30.4, 41.3] | 63.8 [58.3, 69.3] |
| Lexical, AX names | 510 | 46.7 [42.0, 51.7] | 0/471 | 0.0 [0.0, 0.0] | 1000 | +0.0 | 510 | 21.6 [17.6, 25.7] | 57.6 [51.6, 64.1] |
| MiniLM, MindAct view | 510 | 33.1 [29.2, 37.0] | 38/335 | 11.3 [8.1, 14.5] | 1000 | -2.9 | 510 | 22.5 [18.8, 26.5] | 40.2 [32.8, 48.1] |
| MiniLM, AX | 510 | 51.8 [46.2, 57.9] | 0/519 | 0.0 [0.0, 0.0] | 1000 | +0.0 | 510 | 30.4 [25.8, 35.1] | 43.9 [36.5, 51.4] |
| LLM, raw DOM | 510 | 38.2 [33.3, 43.2] | 89/382 | 23.3 [17.6, 29.5] | 1000 | -0.9 | 510 | 28.2 [23.6, 33.1] | 47.7 [39.7, 55.3] |
| LLM, MindAct view | 510 | 46.5 [42.1, 50.7] | 61/468 | 13.0 [9.9, 16.3] | 1000 | -3.6 | 510 | 29.0 [24.4, 33.5] | 51.5 [43.8, 59.5] |
| LLM, AX | 510 | 59.2 [54.5, 63.7] | 0/596 | 0.0 [0.0, 0.0] | 1000 | +0.0 | 510 | 39.4 [34.1, 44.4] | 37.4 [31.2, 44.4] |

### T07 slice 'visible': clean acc, frontier break, composed (task-cluster bootstrap, 2000 draws, seed 20261103)

| grounder | n steps | clean acc % | break k/n | break % (frontier) | frontier pairs | dAcc pp | composed n | composed acc % | composed break % |
|---|---|---|---|---|---|---|---|---|---|
| Replay: absolute XPath | 520 | 100.0 [100.0, 100.0] | 492/1017 | 48.4 [47.3, 49.2] | 1017 | -48.4 | 520 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: id-anchored XPath | 520 | 100.0 [100.0, 100.0] | 816/1017 | 80.2 [76.9, 83.8] | 1017 | -80.2 | 520 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: attribute locator | 520 | 100.0 [100.0, 100.0] | 597/1017 | 58.7 [54.7, 62.8] | 1017 | -58.7 | 520 | 4.0 [2.4, 6.0] | 96.0 [94.0, 97.6] |
| Replay: role + name | 520 | 80.6 [76.2, 85.0] | 0/826 | 0.0 [0.0, 0.0] | 1017 | +0.0 | 520 | 23.3 [19.0, 28.0] | 72.1 [66.8, 76.9] |
| Similo (geometry-free) | 520 | 99.2 [98.4, 99.8] | 133/1010 | 13.2 [10.3, 16.2] | 1017 | -13.0 | 520 | 35.8 [30.5, 41.0] | 64.0 [58.7, 69.2] |
| Lexical, AX names | 520 | 45.0 [40.3, 50.1] | 0/463 | 0.0 [0.0, 0.0] | 1017 | +0.0 | 520 | 20.6 [16.6, 24.5] | 58.1 [52.1, 64.7] |
| MiniLM, MindAct view | 520 | 32.5 [28.6, 36.4] | 38/335 | 11.3 [8.1, 14.5] | 1017 | -2.9 | 520 | 21.9 [18.1, 25.8] | 40.2 [32.8, 48.1] |
| MiniLM, AX | 520 | 50.0 [44.1, 56.3] | 0/511 | 0.0 [0.0, 0.0] | 1017 | +0.0 | 520 | 29.6 [25.0, 34.5] | 43.5 [35.9, 50.9] |
| LLM, raw DOM | 520 | 37.3 [32.1, 42.5] | 88/380 | 23.2 [17.5, 29.4] | 1017 | -0.9 | 520 | 27.5 [22.9, 32.4] | 47.9 [40.0, 55.6] |
| LLM, MindAct view | 520 | 45.2 [40.5, 49.8] | 62/464 | 13.4 [10.3, 16.7] | 1017 | -3.6 | 520 | 28.1 [23.3, 32.6] | 51.9 [44.4, 59.8] |
| LLM, AX | 520 | 57.5 [52.6, 62.2] | 0/590 | 0.0 [0.0, 0.0] | 1017 | +0.0 | 520 | 38.5 [33.1, 43.4] | 36.8 [30.6, 43.7] |

### T07 slice 'both': clean acc, frontier break, composed (task-cluster bootstrap, 2000 draws, seed 20261103)

| grounder | n steps | clean acc % | break k/n | break % (frontier) | frontier pairs | dAcc pp | composed n | composed acc % | composed break % |
|---|---|---|---|---|---|---|---|---|---|
| Replay: absolute XPath | 504 | 100.0 [100.0, 100.0] | 479/988 | 48.5 [47.5, 49.2] | 988 | -48.5 | 504 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: id-anchored XPath | 504 | 100.0 [100.0, 100.0] | 787/988 | 79.7 [76.2, 83.1] | 988 | -79.7 | 504 | 0.2 [0.0, 0.6] | 99.8 [99.4, 100.0] |
| Replay: attribute locator | 504 | 100.0 [100.0, 100.0] | 568/988 | 57.5 [53.6, 61.3] | 988 | -57.5 | 504 | 4.2 [2.5, 6.1] | 95.8 [93.9, 97.5] |
| Replay: role + name | 504 | 83.1 [78.9, 87.6] | 0/826 | 0.0 [0.0, 0.0] | 988 | +0.0 | 504 | 24.0 [19.6, 28.9] | 72.1 [66.8, 76.9] |
| Similo (geometry-free) | 504 | 99.2 [98.4, 99.8] | 120/981 | 12.2 [9.6, 14.8] | 988 | -12.0 | 504 | 36.3 [30.9, 41.6] | 63.4 [58.1, 68.9] |
| Lexical, AX names | 504 | 46.4 [41.7, 51.4] | 0/463 | 0.0 [0.0, 0.0] | 988 | +0.0 | 504 | 21.2 [17.4, 25.2] | 58.1 [52.1, 64.7] |
| MiniLM, MindAct view | 504 | 33.5 [29.5, 37.4] | 38/335 | 11.3 [8.1, 14.5] | 988 | -3.0 | 504 | 22.6 [18.7, 26.5] | 40.2 [32.8, 48.1] |
| MiniLM, AX | 504 | 51.6 [46.0, 57.9] | 0/511 | 0.0 [0.0, 0.0] | 988 | +0.0 | 504 | 30.6 [25.9, 35.4] | 43.5 [35.9, 50.9] |
| LLM, raw DOM | 504 | 38.5 [33.5, 43.5] | 88/380 | 23.2 [17.5, 29.4] | 988 | -0.9 | 504 | 28.4 [23.7, 33.2] | 47.9 [40.0, 55.6] |
| LLM, MindAct view | 504 | 46.4 [42.1, 50.8] | 61/462 | 13.2 [10.1, 16.6] | 988 | -3.6 | 504 | 29.0 [24.3, 33.4] | 51.7 [44.1, 59.7] |
| LLM, AX | 504 | 59.3 [54.6, 63.9] | 0/590 | 0.0 [0.0, 0.0] | 988 | +0.0 | 504 | 39.7 [34.3, 44.6] | 36.8 [30.6, 43.7] |

### T07 clean-page accuracy difference (percentage points, paired by step, task-cluster bootstrap)

| slice | contrast | n steps | tasks | diff pp [95% CI] | p_boot |
|---|---|---|---|---|---|
| full | ax_minus_mindact | 546 | 73 | 9.9 [5.2, 14.3] | 0.000 |
| full | ax_minus_rawdom | 546 | 73 | 18.1 [12.6, 23.5] | 0.000 |
| ax_reachable | ax_minus_mindact | 510 | 71 | 12.7 [8.4, 17.3] | 0.000 |
| ax_reachable | ax_minus_rawdom | 510 | 71 | 21.0 [15.8, 26.3] | 0.000 |
| visible | ax_minus_mindact | 520 | 71 | 12.3 [8.2, 16.7] | 0.000 |
| visible | ax_minus_rawdom | 520 | 71 | 20.2 [15.2, 25.4] | 0.000 |
| both | ax_minus_mindact | 504 | 71 | 12.9 [8.6, 17.4] | 0.000 |
| both | ax_minus_rawdom | 504 | 71 | 20.8 [15.6, 26.2] | 0.000 |

### T09 slice 'full': break rate inside frontier, task vs website cluster bootstrap, leave-one-site-out range

| grounder | break % [task CI] | tasks | break % [website CI] | websites | LOSO min to max % |
|---|---|---|---|---|---|
| llm_ax | 0.0 [0.0, 0.0] | 73 | 0.0 [0.0, 0.0] | 40 | 0.0 (drop agoda) to 0.0 (drop agoda) |
| llm_mindact | 13.5 [10.6, 16.7] | 73 | 13.5 [10.5, 16.9] | 40 | 12.9 (drop rottentomatoes) to 14.1 (drop exploretock) |
| llm_rawdom | 23.6 [17.8, 29.6] | 73 | 23.6 [18.1, 29.3] | 40 | 21.9 (drop amtrak) to 24.9 (drop exploretock) |
| emb_mindact | 12.1 [9.0, 14.8] | 73 | 12.1 [8.9, 14.8] | 40 | 11.1 (drop exploretock) to 12.5 (drop redbox) |
| emb_rawdom | 17.3 [11.9, 22.5] | 73 | 17.3 [12.4, 22.4] | 40 | 16.4 (drop amazon) to 18.1 (drop kayak) |
| similo | 13.1 [10.2, 16.1] | 73 | 13.1 [9.7, 16.3] | 40 | 12.2 (drop booking) to 13.6 (drop us.megabus) |

### T09 slice 'full': clean-page accuracy difference pp, task vs website cluster bootstrap, leave-one-site-out

| contrast | diff [task CI] | tasks | diff [website CI] | websites | p_boot (website) | LOSO min to max pp | every LOSO diff > 0 |
|---|---|---|---|---|---|---|---|
| ax_minus_mindact | 9.9 [5.2, 14.3] | 73 | 9.9 [4.6, 14.8] | 40 | 0.001 | 9.1 (drop us.megabus) to 11.1 (drop airbnb) | True |
| ax_minus_rawdom | 18.1 [12.6, 23.5] | 73 | 18.1 [12.3, 24.3] | 40 | 0.000 | 16.9 (drop us.megabus) to 19.6 (drop airbnb) | True |

### T09 slice 'ax_reachable': break rate inside frontier, task vs website cluster bootstrap, leave-one-site-out range

| grounder | break % [task CI] | tasks | break % [website CI] | websites | LOSO min to max % |
|---|---|---|---|---|---|
| llm_ax | 0.0 [0.0, 0.0] | 71 | 0.0 [0.0, 0.0] | 39 | 0.0 (drop agoda) to 0.0 (drop agoda) |
| llm_mindact | 13.0 [9.9, 16.3] | 71 | 13.0 [10.0, 16.2] | 39 | 12.5 (drop enterprise) to 13.6 (drop exploretock) |
| llm_rawdom | 23.3 [17.6, 29.5] | 71 | 23.3 [18.0, 29.6] | 39 | 21.4 (drop amtrak) to 24.7 (drop exploretock) |
| emb_mindact | 11.3 [8.1, 14.5] | 71 | 11.3 [8.1, 14.3] | 39 | 10.2 (drop exploretock) to 11.8 (drop redbox) |
| emb_rawdom | 16.7 [11.5, 22.2] | 71 | 16.7 [11.5, 22.3] | 39 | 15.7 (drop amazon) to 17.6 (drop kayak) |
| similo | 12.2 [9.6, 14.7] | 71 | 12.2 [9.3, 15.3] | 39 | 11.5 (drop kohls) to 12.7 (drop us.megabus) |

### T09 slice 'ax_reachable': clean-page accuracy difference pp, task vs website cluster bootstrap, leave-one-site-out

| contrast | diff [task CI] | tasks | diff [website CI] | websites | p_boot (website) | LOSO min to max pp | every LOSO diff > 0 |
|---|---|---|---|---|---|---|---|
| ax_minus_mindact | 12.7 [8.4, 17.3] | 71 | 12.7 [7.5, 17.9] | 39 | 0.000 | 12.0 (drop us.megabus) to 14.0 (drop kayak) | True |
| ax_minus_rawdom | 21.0 [15.8, 26.3] | 71 | 21.0 [15.2, 27.2] | 39 | 0.000 | 19.8 (drop us.megabus) to 22.5 (drop kayak) | True |

### T09 slice 'visible': break rate inside frontier, task vs website cluster bootstrap, leave-one-site-out range

| grounder | break % [task CI] | tasks | break % [website CI] | websites | LOSO min to max % |
|---|---|---|---|---|---|
| llm_ax | 0.0 [0.0, 0.0] | 71 | 0.0 [0.0, 0.0] | 39 | 0.0 (drop agoda) to 0.0 (drop agoda) |
| llm_mindact | 13.4 [10.3, 16.7] | 71 | 13.4 [10.1, 16.5] | 39 | 12.8 (drop enterprise) to 14.0 (drop exploretock) |
| llm_rawdom | 23.2 [17.5, 29.4] | 71 | 23.2 [17.8, 29.5] | 39 | 21.2 (drop amtrak) to 24.6 (drop exploretock) |
| emb_mindact | 11.3 [8.1, 14.5] | 71 | 11.3 [8.1, 14.3] | 39 | 10.2 (drop exploretock) to 11.8 (drop redbox) |
| emb_rawdom | 16.5 [11.3, 21.9] | 71 | 16.5 [11.4, 21.9] | 39 | 15.5 (drop amazon) to 17.4 (drop kayak) |
| similo | 13.2 [10.3, 16.2] | 71 | 13.2 [9.9, 16.6] | 39 | 12.3 (drop booking) to 13.7 (drop us.megabus) |

### T09 slice 'visible': clean-page accuracy difference pp, task vs website cluster bootstrap, leave-one-site-out

| contrast | diff [task CI] | tasks | diff [website CI] | websites | p_boot (website) | LOSO min to max pp | every LOSO diff > 0 |
|---|---|---|---|---|---|---|---|
| ax_minus_mindact | 12.3 [8.2, 16.7] | 71 | 12.3 [7.3, 17.3] | 39 | 0.000 | 11.6 (drop us.megabus) to 13.6 (drop kayak) | True |
| ax_minus_rawdom | 20.2 [15.2, 25.4] | 71 | 20.2 [14.6, 26.4] | 39 | 0.000 | 19.0 (drop us.megabus) to 21.7 (drop kayak) | True |

### T09 slice 'both': break rate inside frontier, task vs website cluster bootstrap, leave-one-site-out range

| grounder | break % [task CI] | tasks | break % [website CI] | websites | LOSO min to max % |
|---|---|---|---|---|---|
| llm_ax | 0.0 [0.0, 0.0] | 71 | 0.0 [0.0, 0.0] | 39 | 0.0 (drop agoda) to 0.0 (drop agoda) |
| llm_mindact | 13.2 [10.1, 16.6] | 71 | 13.2 [10.1, 16.3] | 39 | 12.7 (drop enterprise) to 13.8 (drop exploretock) |
| llm_rawdom | 23.2 [17.5, 29.4] | 71 | 23.2 [17.8, 29.5] | 39 | 21.2 (drop amtrak) to 24.6 (drop exploretock) |
| emb_mindact | 11.3 [8.1, 14.5] | 71 | 11.3 [8.1, 14.3] | 39 | 10.2 (drop exploretock) to 11.8 (drop redbox) |
| emb_rawdom | 16.7 [11.5, 22.2] | 71 | 16.7 [11.5, 22.3] | 39 | 15.7 (drop amazon) to 17.6 (drop kayak) |
| similo | 12.2 [9.6, 14.8] | 71 | 12.2 [9.3, 15.3] | 39 | 11.5 (drop kohls) to 12.8 (drop us.megabus) |

### T09 slice 'both': clean-page accuracy difference pp, task vs website cluster bootstrap, leave-one-site-out

| contrast | diff [task CI] | tasks | diff [website CI] | websites | p_boot (website) | LOSO min to max pp | every LOSO diff > 0 |
|---|---|---|---|---|---|---|---|
| ax_minus_mindact | 12.9 [8.6, 17.4] | 71 | 12.9 [7.6, 18.0] | 39 | 0.000 | 12.2 (drop us.megabus) to 14.2 (drop kayak) | True |
| ax_minus_rawdom | 20.8 [15.6, 26.2] | 71 | 20.8 [15.0, 27.2] | 39 | 0.000 | 19.6 (drop us.megabus) to 22.4 (drop kayak) | True |

### T09 retention difference, label-free minus label-quoting, LLM AX reader (paired, all steps; point estimates equal results/sentence_retention.json)

| operator | n quoted/lf pairs | diff [task CI] | tasks | saved task CI (analyze_sentences.py, seed 0) | diff [website CI] | websites | LOSO min to max |
|---|---|---|---|---|---|---|---|
| RELABEL | 369/360 | 0.20 [0.06, 0.34] | 71 | [0.05, 0.33] | 0.20 [0.08, 0.33] | 40 | 0.17 (drop amtrak) to 0.21 (drop carmax) |
| REORDER | 545/534 | 0.02 [-0.07, 0.13] | 73 | [-0.07, 0.12] | 0.02 [-0.06, 0.12] | 40 | 0.00 (drop carmax) to 0.04 (drop exploretock) |
| NAVMOVE | 242/237 | -0.14 [-0.33, 0.05] | 69 | [-0.32, 0.05] | -0.14 [-0.33, 0.08] | 40 | -0.18 (drop airbnb) to -0.10 (drop kayak) |
| ALL | 546/535 | 0.13 [0.02, 0.23] | 73 | [0.03, 0.23] | 0.13 [0.02, 0.25] | 40 | 0.11 (drop amtrak) to 0.15 (drop tesla) |

### T09 retention difference in the 'neither channel overlaps' stratum, LLM AX (regenerated audit rows; point estimates and n equal results/task_channel_strata.json)

| operator | n steps | diff [task CI, this run] | saved task CI | diff [website CI] | websites | LOSO min to max |
|---|---|---|---|---|---|---|
| RELABEL | 174 | 0.11 [-0.08, 0.30] | [-0.09, 0.30] | 0.11 [-0.05, 0.29] | 36 | 0.07 (drop booking) to 0.15 (drop amazon) |
| ALL | 256 | 0.16 [-0.02, 0.38] | [-0.02, 0.36] | 0.16 [-0.01, 0.37] | 39 | 0.12 (drop amtrak) to 0.19 (drop us.megabus) |

### T08 pairs by operator: pointed AX equality (inside = frontier) vs shortlist equality (marks) vs final-prompt equality (rep[:300] in order). Reader: LLM AX. Pairs = applicable (step, operator) with a BASE row

| operator | pairs | inside frontier | outside | outside: marks same | outside: prompt same | outside: both same | outside: prompt same, marks differ | outside: marks same, prompt differs | outside: neither same |
|---|---|---|---|---|---|---|---|---|---|
| single operators pooled | 2247 | 1100 | 1147 | 470 | 192 | 183 | 9 | 287 | 668 |
| ALL (composed) | 546 | 12 | 534 | 63 | 37 | 32 | 5 | 31 | 466 |
| ATTR | 546 | 546 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| WRAP | 545 | 518 | 27 | 27 | 27 | 27 | 0 | 0 | 0 |
| RELABEL | 369 | 20 | 349 | 307 | 53 | 52 | 1 | 255 | 41 |
| REORDER | 545 | 16 | 529 | 86 | 79 | 72 | 7 | 14 | 436 |
| NAVMOVE | 242 | 0 | 242 | 50 | 33 | 32 | 1 | 18 | 191 |

### T08 answers: when marks and prompt are both identical the (deterministic, temperature 0) reader should answer the same

| operator | inside: both same | inside: NOT both same | of which hit changed | of which base-hit lost | outside: both same | ...chosen position changed | ...chosen mark changed | ...hit changed | ...base-hit lost | outside: NOT both same | of which hit changed | of which base-hit lost | outside: marks same, prompt differs: hit changed | ...base-hit lost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| single operators pooled | 1100 | 0 | 0 | 0 | 183 | 0 | 0 | 0 | 0 | 964 | 216 | 161 | 77 | 73 |
| ALL (composed) | 12 | 0 | 0 | 0 | 32 | 0 | 0 | 0 | 0 | 502 | 130 | 113 | 4 | 4 |
| ATTR | 546 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| WRAP | 518 | 0 | 0 | 0 | 27 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| RELABEL | 20 | 0 | 0 | 0 | 52 | 0 | 0 | 0 | 0 | 297 | 98 | 95 | 73 | 71 |
| REORDER | 16 | 0 | 0 | 0 | 72 | 0 | 0 | 0 | 0 | 457 | 50 | 27 | 0 | 0 |
| NAVMOVE | 0 | 0 | 0 | 0 | 32 | 0 | 0 | 0 | 0 | 210 | 68 | 39 | 4 | 2 |

Share of outside pairs (single operators) with identical marks and prompt (false-outside), task-cluster bootstrap: 16.0 [13.3, 18.3]. Share of inside pairs whose marks or prompt differ: 0.0 [0.0, 0.0].

