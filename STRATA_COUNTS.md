# Counts behind the break rates

Written by `python code/stratum_breaks.py --counts`. Units are applicable step/edit pairs of the five single operators,
label-quoting sentences. N: pairs. C: correct on the clean page. B: correct to wrong. F: wrong to correct.
Break rate = 100 B / C (undefined when C = 0). Net change = 100 (F - B) / N, in percentage points.
C counts pairs, not steps: a step contributes once per applicable edit, so C is not clean accuracy times N.
AX preservation is `ax_same` in `results_public/m2w_flags.jsonl`.
The Qwen2.5-32B reader ran only on Attr and Wrap, so its strata are marked and not comparable with the others.

| Model | View or method | Stratum | N | C | B | F | Break rate (%) | Net change (pp) | Outcomes |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Replay | absolute XPath | AX-preserving | 1100 | 1100 | 532 | 0 | 48.36 | -48.36 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | absolute XPath | AX-changed | 1147 | 1147 | 702 | 0 | 61.20 | -61.20 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | absolute XPath | pooled | 2247 | 2247 | 1234 | 0 | 54.92 | -54.92 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | id-anchored XPath | AX-preserving | 1100 | 1100 | 873 | 0 | 79.36 | -79.36 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | id-anchored XPath | AX-changed | 1147 | 1147 | 500 | 0 | 43.59 | -43.59 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | id-anchored XPath | pooled | 2247 | 2247 | 1373 | 0 | 61.10 | -61.10 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | attribute locator | AX-preserving | 1100 | 1100 | 636 | 0 | 57.82 | -57.82 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | attribute locator | AX-changed | 1147 | 1147 | 293 | 0 | 25.54 | -25.54 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | attribute locator | pooled | 2247 | 2247 | 929 | 0 | 41.34 | -41.34 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | role + name | AX-preserving | 1100 | 838 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | role + name | AX-changed | 1147 | 958 | 323 | 19 | 33.72 | -26.50 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | role + name | pooled | 2247 | 1796 | 323 | 19 | 17.98 | -13.53 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | Similo (geometry-free) | AX-preserving | 1100 | 1023 | 134 | 1 | 13.10 | -12.09 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | Similo (geometry-free) | AX-changed | 1147 | 1123 | 211 | 5 | 18.79 | -17.96 | `results_public/m2w_outcomes_replay.jsonl` |
| Replay | Similo (geometry-free) | pooled | 2247 | 2146 | 345 | 6 | 16.08 | -15.09 | `results_public/m2w_outcomes_replay.jsonl` |
| Lexical | AX names | AX-preserving | 1100 | 471 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_embpick.jsonl` |
| Lexical | AX names | AX-changed | 1147 | 582 | 158 | 33 | 27.15 | -10.90 | `results_public/m2w_outcomes_embpick.jsonl` |
| Lexical | AX names | pooled | 2247 | 1053 | 158 | 33 | 15.00 | -5.56 | `results_public/m2w_outcomes_embpick.jsonl` |
| MiniLM-L6-v2 | AX | AX-preserving | 1100 | 519 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_embpick.jsonl` |
| MiniLM-L6-v2 | AX | AX-changed | 1147 | 633 | 135 | 23 | 21.33 | -9.76 | `results_public/m2w_outcomes_embpick.jsonl` |
| MiniLM-L6-v2 | AX | pooled | 2247 | 1152 | 135 | 23 | 11.72 | -4.98 | `results_public/m2w_outcomes_embpick.jsonl` |
| MiniLM-L6-v2 | MindAct | AX-preserving | 1100 | 364 | 44 | 10 | 12.09 | -3.09 | `results_public/m2w_outcomes_embpick.jsonl` |
| MiniLM-L6-v2 | MindAct | AX-changed | 1147 | 399 | 74 | 32 | 18.55 | -3.66 | `results_public/m2w_outcomes_embpick.jsonl` |
| MiniLM-L6-v2 | MindAct | pooled | 2247 | 763 | 118 | 42 | 15.47 | -3.38 | `results_public/m2w_outcomes_embpick.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | AX | AX-preserving | 1100 | 596 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | AX | AX-changed | 1147 | 689 | 161 | 55 | 23.37 | -9.24 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | AX | pooled | 2247 | 1285 | 161 | 55 | 12.53 | -4.72 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | MindAct | AX-preserving | 1100 | 503 | 68 | 25 | 13.52 | -3.91 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | MindAct | AX-changed | 1147 | 566 | 152 | 76 | 26.86 | -6.63 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | MindAct | pooled | 2247 | 1069 | 220 | 101 | 20.58 | -5.30 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | raw DOM | AX-preserving | 1100 | 411 | 97 | 83 | 23.60 | -1.27 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | raw DOM | AX-changed | 1147 | 452 | 94 | 92 | 20.80 | -0.17 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Qwen2.5-7B-Instruct-AWQ | raw DOM | pooled | 2247 | 863 | 191 | 175 | 22.13 | -0.71 | `results_public/m2w_outcomes_llm_q7.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | AX | AX-preserving | 1100 | 442 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | AX | AX-changed | 1147 | 510 | 190 | 76 | 37.25 | -9.94 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | AX | pooled | 2247 | 952 | 190 | 76 | 19.96 | -5.07 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | MindAct | AX-preserving | 1100 | 481 | 66 | 28 | 13.72 | -3.45 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | MindAct | AX-changed | 1147 | 512 | 172 | 68 | 33.59 | -9.07 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | MindAct | pooled | 2247 | 993 | 238 | 96 | 23.97 | -6.32 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | raw DOM | AX-preserving | 1100 | 420 | 121 | 74 | 28.81 | -4.27 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | raw DOM | AX-changed | 1147 | 454 | 142 | 65 | 31.28 | -6.71 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Llama-3.1-8B-Instruct-AWQ | raw DOM | pooled | 2247 | 874 | 263 | 139 | 30.09 | -5.52 | `results_public/m2w_outcomes_llm_l8.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | AX | AX-preserving (Attr, Wrap only) | 1064 | 645 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | AX | AX-changed (Attr, Wrap only) | 27 | 10 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | AX | pooled (Attr, Wrap only) | 1091 | 655 | 0 | 0 | 0.00 | +0.00 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | MindAct | AX-preserving (Attr, Wrap only) | 1064 | 593 | 46 | 12 | 7.76 | -3.20 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | MindAct | AX-changed (Attr, Wrap only) | 27 | 12 | 0 | 1 | 0.00 | +3.70 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | MindAct | pooled (Attr, Wrap only) | 1091 | 605 | 46 | 13 | 7.60 | -3.02 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | raw DOM | AX-preserving (Attr, Wrap only) | 1064 | 513 | 72 | 64 | 14.04 | -0.75 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | raw DOM | AX-changed (Attr, Wrap only) | 27 | 10 | 1 | 2 | 10.00 | +3.70 | `results_public/m2w_outcomes_llm_q32.jsonl` |
| Qwen2.5-32B-Instruct-AWQ | raw DOM | pooled (Attr, Wrap only) | 1091 | 523 | 73 | 66 | 13.96 | -0.64 | `results_public/m2w_outcomes_llm_q32.jsonl` |
