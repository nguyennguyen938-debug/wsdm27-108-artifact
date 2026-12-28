# Artifact: What Do UI-Drift Tests Measure? An Accessibility-Tree Audit of Web Grounding

Code, numeric results and supplement (`supplement.pdf`) of the WSDM 2027 short paper,
https://doi.org/10.1145/3862322.3877467.

The numbers of the main grounding results can be recomputed without a model, a browser or the dataset:

```sh
pip install numpy
python code/recompute_public.py            # Table 1: clean, AX-preserving and composed columns
python code/stratum_breaks.py              # AX-changed columns and break rates by stratum
python code/stratum_breaks.py --counts     # N, C, B and F for every grounder and stratum (STRATA_COUNTS.md)
python code/camera_ready_tables.py out     # LaTeX of Tables 1 and 2, label-free table, added macros
```

The authors' code is under the MIT license (`LICENSE`). Third-party material keeps its own terms, see
`RIGHTS.md` and `THIRD_PARTY.md`.

In the authors' working copy, every number in the paper is produced by the scripts in `code/`
from the raw outputs in `results/`. The distributed package holds the code, the pins and a set of
result files that carry only numbers, ids and flags (summaries, per-step hit tables, frontier
labels); it holds no `data/` and none of the result files that contain page text or model output.
See "What the package contains" below. Data provenance and licences are in `DATA.md`, proofs in
`PROOFS.md`.

## Layout

```text
code/
  pages.py                 unified page format; Mind2Web snapshot -> browser-ready HTML
  operators.py             the drift operators (Attr, Wrap, Relabel, Reorder, NavMove, All)
  axtree.py                accessibility tree from Chromium (Playwright CDP), JS and network off
  views.py                 grounder views (AX, MindAct-style DOM, raw DOM), oracle, replay and
                           Similo-style grounders
  llm.py                   cached LLM access (Ollama locally, OpenAI-compatible vLLM on the server)
  build_m2w.py             sample Mind2Web tasks, write base pages      -> data/m2w_pages, data/m2w_index.jsonl
  run_m2w.py               compile | views | ground                      -> results/m2w_*.jsonl, data/m2w_views
  embpick.py               MiniLM and lexical grounders over all views  -> results/server_*_embpick.jsonl
  determinism.py           serving-noise check of the LLM grounder
  labelfree.py             label-free step sentences (mechanically checked) and the quote audit
  build_fixedset.py        inputs of the fixed-candidate-set ablation
  frontier_extras.py       uncached re-issue of frontier prompts; fixed-candidate-set grounding
  verify_ctx.py            context-aware verifier (task, step, whole shortlist, chosen index)
  analyze_frontier.py      frontier extras                                -> results/frontier_extras<tag>.json
  analyze_repair.py        predict (code-blinded, clean pages only) | measure -> results/repair_*<tag>.json
  analyze_sentences.py     paired retention difference, label-free v2 vs label-quoting -> results/sentence_retention.json
  analyze_reader.py        32B reader on the same shortlists              -> results/reader_q32.json
  sim_bound.py             numeric checks of the repair accounting and the constant-rate closed form -> results/sim_bound.json
  analyze_m2w.py           synthetic-drift analysis                      -> results/m2w_summary<tag>.json
  make_tables.py           numbers.tex, tables and figures of the manuscript
  export_public_results.py writes results_public/ (step-level hit tables without text) and checks every shipped result file
  recompute_public.py      Table 1 statistics and bootstrap intervals from results_public/ alone
  stratum_breaks.py        break rates split by AX preservation, from results_public/ alone (added after review)
  camera_ready_tables.py   published layout of Tables 1 and 2, label-free table, strata and shared-candidate macros
  server_*.sh              launch scripts used on the GPU box (working copy only, not in the package)
```

## Rebuild Table 1

Follow `REPRODUCE.md`. It specifies the source-file SHA-256 checks, browser version,
Ollama manifest/layer hashes, immutable HF model revisions and weight digests, serving
flags, generation and analysis commands. `make_table1.py` needs only the two independent
Mind2Web summaries; it does not require archive data or unrelated diagnostics.
The mixed historical LLM caches were deleted locally; whether copies on the rented server are
gone is still unverified (see `RIGHTS.md`). Use new Mind2Web-only cache names. Do not run the
superseded Wayback or whole-server synchronization pipelines.

## Public-release and revision controls

The current paper's ReproBreak, stronger-retriever, verifier-factorial and input
audits are separate from the historical Wayback pipeline above. Exact commits,
build conditions, intermediate-file hashes and scope exclusions are in
`DATA.md`. After acquiring/building those pinned inputs, the analysis commands
are:

```sh
venv/bin/python code/acquire_reprobreak.py
venv/bin/python code/reprobreak_inventory.py
venv/bin/python code/capture_reprobreak.py
venv/bin/python code/validate_reprobreak.py
venv/bin/python code/evaluate_reprobreak.py
venv/bin/python code/calibrate_release_edits.py
venv/bin/python code/evaluate_calibrated_release.py
venv/bin/python code/diagnose_calibrated_ax.py
venv/bin/python code/probe_reprobreak_menu_states.py
venv/bin/python code/evaluate_menu_states.py

venv/bin/python code/cross_encoder_rank.py
venv/bin/python code/analyze_cross_encoder.py
venv/bin/python code/cross_encoder_rank.py --intents lf2
venv/bin/python code/analyze_cross_encoder.py --intents lf2
venv/bin/python code/reader_retrieval_control.py --prepare
venv/bin/python code/reader_retrieval_control.py       # local MLX alternative; do not mix outputs
venv/bin/python code/analyze_reader_retrieval.py       # only after a complete local run
# CUDA/vLLM alternative: run both retriever cells afresh; never append MLX rows
# to its separate output file.
python code/reader_retrieval_server.py --workers 64    # separate CUDA output/provenance
venv/bin/python code/analyze_reader_retrieval.py --backend cuda

venv/bin/python code/verifier_factorial.py --prepare
venv/bin/python code/verifier_factorial.py --model 7b
venv/bin/python code/verifier_factorial.py --model 32b
venv/bin/python code/analyze_verifier_factorial.py
venv/bin/python code/audit_inputs.py
venv/bin/python code/summarize_input_audit.py
venv/bin/python code/audit_snapshot_resources.py
venv/bin/python code/audit_release_restoration.py
venv/bin/python code/analyze_task_channel.py
venv/bin/python code/summarize_revision_controls.py
```

The matched-reader and verifier runners are resumable, but their preparation
manifests bind source, prompt, model and runner hashes. Do not regenerate a
prepared job set or edit its runner mid-run. These commands do not make local
snapshots/results distributable; `RIGHTS.md` and the exact-path staging gate
remain authoritative.

### Revision numbers (`manuscript/revision-numbers.tex`)

The Table 1 denominators, the frontier split by operator, the ReproBreak entry counts, the valid
slice, the website-cluster bootstrap and the prompt-equality check come from these commands, run
from `artifact/`:

```sh
venv/bin/python code/revision_a2_run_audit.py     # Chromium, scripts and network off, about 7 min
venv/bin/python code/revision_a1_numbers.py
venv/bin/python code/revision_a2_analysis.py
venv/bin/python code/revision_a3_numbers.py       # menu pair, no-AX steps, label-free drops, kept Relabel/Reorder
venv/bin/python code/revision_a5_flips.py         # break, fix and net counts per grounder; release locator hits on the 43 targets
venv/bin/python code/revision_h1_counts.py        # role+name transitions on the 43 targets, gold absent from AX, Table 1 run vs matched reader run
venv/bin/python code/make_revision_numbers.py     # -> ../manuscript/revision-numbers.tex
venv/bin/python code/make_semantic_table.py       # Table 2, now with the Inside column
venv/bin/python code/revision_a1_make_lineage.py  # -> LINEAGE.json
venv/bin/python code/camera_ready_tables.py ../manuscript --lineage   # tables and macros added after review, and their entries
```

They read the saved `results/` and local `data/`, make no model call and write to
`results/revision/`. `make_revision_numbers.py` copies only the macros the manuscript uses, with
their generated values, plus the Table 2 suite sizes (read from `semantic_rescoring.json` and
`semantic_uncertainty.json`) and the Mind2Web sampling parameters (parsed from `build_m2w.py`).
`results/input_audit_rows.jsonl` and `results/input_audit.json` were regenerated on 2026-11-04 by
`audit_inputs.py` and are now in `results/`. That rerun used Chromium 151.0.7922.34
(Playwright 1.62.0), not the 153.0.8010.12 build in `REPRODUCE.md`. Its counts match the
historical audit macros except one: the two steps whose gold is absent after normalization
(`auditAbsentNorm`, 2) are present in the raw source HTML, so `auditAbsentRaw` is 0.
`revision_a2_analysis.py` reads `results/revision/input_audit_rows.jsonl`; either run
`revision_a2_run_audit.py` (Chromium) or copy `results/input_audit_rows.jsonl` there, which is
byte-identical to that rerun. `results/revision/` holds only the aggregate files of the scripts above.
`revision_a3_numbers.py` counts the second menu pair's cases, the steps without a gold AX
candidate, the relabeling steps lost under label-free sentences and the applied Relabel and Reorder
edits inside the frontier; it writes `results/revision/a3-numbers.tex`, which
`make_revision_numbers.py` also reads. `make_tables.py` needs `results/intent_quote_audit.json`
(`labelfree.py audit`); without it the script would silently drop ten macros of
`manuscript/numbers.tex` (`nLfTwoDrop` and `nTaskLabel` among them). The file is in `results/`
again, so the script can be run.
Regenerated on 2026-11-04 (besides the input audit above): `intent_quote_audit.json`, `composed_frontier_audit.json` and `reprobreak_restoration_audit.json`. With them `make_tables.py` and `summarize_revision_controls.py` reproduce `numbers.tex` and `external-control-numbers.tex` (up to line endings), so the warning above no longer applies. Only the restoration audit uses Chromium: 151.0.7922.34 (Playwright 1.62.0), not the 153.0.8010.12 build. The rapidfuzz import was met by an in-process stub that was never called, and Python ran with `PYTHONUTF8=1`.
`LINEAGE.json` lists, for each manuscript number or table file, the script that writes it, its
inputs and their SHA-256, and the inputs missing from this tree (none at
present). It is written by `revision_a1_make_lineage.py` and `camera_ready_tables.py --lineage`, not by
hand; rerun them in that order after any change to a listed script or output.

Run tags: `_q7` is the main run (Qwen2.5-7B-Instruct-AWQ on vLLM, constrained-choice harness),
`_l8` the Llama-3.1-8B replication; suffix `_lf` marks the label-free step sentences. The tags
`_vllm`, `_llama` and the laptop file `m2w_llm_ground.jsonl` are an earlier harness with an
output-parsing fallback and are kept only as a documented defect. Saved Mind2Web outcome rows support local aggregate regeneration. Mixed historical
prompt caches were deleted; reconstruct page-derived generation and inference using
REPRODUCE.md when starting from the package.

## Seeds and determinism

Task sampling seed 0; operator randomness is seeded per page and operator; LLM calls use
temperature 0 and seed 0 and are cached; MiniLM ranking is deterministic. Bootstrap seeds
are fixed in the analysis scripts.

## What the package contains

The package written by `code/package_artifact.py` holds exactly the 182 files in its `ALLOW`
list, plus the `SHIP-MANIFEST.json` that records their SHA-256:

- Documents and pins (13): `LICENSE`, `supplement.pdf`, `STRATA_COUNTS.md`, `README.md`, `DATA.md`, `RIGHTS.md`, `PROOFS.md`, `THIRD_PARTY.md`,
  `REPRODUCE.md`, `RESCORE.md`, `requirements.txt`, `MODEL-DIGESTS.json` and `LINEAGE.json`.
- Code (69 scripts): the page, operator, AX-tree and view code; the Mind2Web build, generation and
  grounding runs behind Table 1 and the analyses built on them (fixed-shortlist ablation, 32B reader,
  repair, paired sentence retention, task channel, cross-encoder and matched-reader controls, verifier
  factorial); the input and snapshot audits; the ReproBreak release checks and the Enhanced Similo
  port; the Table 2 re-scoring; the scripts that write the tables and the number macros
  (`make_tables.py`, `make_table1.py`, `make_wording_table.py`, `make_semantic_table.py`,
  `revision_a1_*.py` to `revision_a3_*.py`, `revision_h1_counts.py`, `make_revision_numbers.py`, `revision_a1_make_lineage.py`);
  the packaging and rights gate (`package_artifact.py`, `inventory_distribution_rights.py`); and the
  four scripts that write and re-use the numeric result files (`export_public_results.py`,
  `recompute_public.py`, `stratum_breaks.py`, `camera_ready_tables.py`).
- Tests (14 files), one per area above, including `test_packaging.py` and `test_public_results.py`.
- Numeric result files (86 files, listed below).

In the package, `unittest discover` therefore runs all 14 test files. They need the Python packages
in `requirements.txt` and, for the Chromium fixtures, a Playwright browser; they read nothing under
`data/`, and under `results/` and `results_public/` only the files listed below.

### Result files in the package

Every one of these files holds numbers, Mind2Web ids (annotation id, backend node id), flags,
hashes, and the authors' own notes. None holds page text, step sentences, paraphrases, prompts,
candidate or shortlist text, element names, or any text a model wrote. The Mind2Web ids are the
dataset's public identifiers. The check is `code/export_public_results.py`, which refuses a field name
such as `rep`, `text`, `name`, `label`, `query`, `intent`, `prompt`, `reply`, `new_label`,
`shortlist`, `sentence`, `html`, `title` or `task` (the one exception is `intent` when its value is
only `quoted` or `lf2`, a run tag), any free-text string outside the notes, and any
local path, account or address; `package_artifact.py` runs it on every file it packs.

Step-level tables in `results_public/` (written from the working copy by
`python code/export_public_results.py`; one row per step and drift operator):

| File | Rows | Fields |
| --- | --- | --- |
| `m2w_steps.jsonl` | 548 steps | `sid`, `task_id`, `website`, `domain`, `step`, `n_steps`, `action`, `analysed` (546 are analysed) |
| `m2w_flags.jsonl` | 546 steps x 7 variants | `applicable`, `applied`, `ax_same` and `ax_same_nomark` (the AX-preservation check), `gold_in_ax`, `n_ax`, `n_dom`, `frontier` |
| `m2w_outcomes_replay.jsonl` | same | `hit` and chosen `unit` of the five replay and Similo grounders |
| `m2w_outcomes_embpick{,_lf,_lf2}.jsonl` | same | `hit`, `unit` of MiniLM and lexical grounders (original, label-free v1, label-free v2 sentences) |
| `m2w_outcomes_llm_{q7,q7_lf,q7_lf2,l8,q32}.jsonl` | rows of that run | per view (`ax`, `mindact`, `rawdom`): `hit`, `unit`, `gold_in_cands`, `gold_in_topk`, `n_cands`, `parse_fail`, repair `attempts` (`accept`, `hit`, `unit`, `p_yes`) |
| `reader_retrieval_control_cuda.jsonl` | 20,034 | matched-reader control: retriever, view, operator, `hit`, `choice_index`, `mark`, `unit`, `n_tokens` |
| `semantic_membership.json` | 32 scenarios | per scenario: `membership` (inside or outside the AX frontier), seed, state hashes and node counts |
| `server_determinism_vllm.json` | 1 | serving-noise counts only (the example replies are dropped) |
| `forecast_record.json` | 3 forecasts | file names, hashes and the order of the forecast and measurement times, converted to UTC |

A step is in the frontier of an operator when the operator applied and the AX signature of the
drifted page equals the clean page (`frontier` in `m2w_flags.jsonl`); Table 1 pools the five single
operators, and `All` is the composed variant. The LLM outcome of a step is `g.<view>` in the
`m2w_outcomes_llm_*` file; the other grounders are `g.<grounder>` in the replay and embpick files.
Join the files on (`sid`, `op`).

Audited files copied unchanged into `results/` (the same names as in the authors' working copy, so
the scripts' paths and the SHA-256 in `LINEAGE.json`, `table1_provenance.json` and the provenance
files still apply):

- all `m2w_summary*.json` (`_q7`, `_q7_lf`, `_q7_lf2`, `_l8`, `_llama`, `_vllm`, and the untagged one),
  `table1_provenance.json`, `frontier_extras_q7.json`, `frontier_uncached_q7.jsonl`,
  `fixedset_q7.jsonl`, `composed_frontier_audit.json`, `sim_bound.json`, `similo_repro.json`,
  `sentence_retention.json`, `intent_quote_audit.json`, `task_channel_strata.json`,
  `repair_prediction_q7*.json`, `repair_summary_q7*.json` and the
  `verify_ctx_m2w_q7*.jsonl` verifier scores;
- the input audit (`input_audit*.json`, `input_audit_rows.jsonl`, `snapshot_resource_inventory.json`);
- the retrieval, reader and verifier controls (`cross_encoder_*`, `reader_q32.json`,
  `reader_retrieval_*` summaries, manifests and provenance, `verifier_factorial_*`);
- Table 2 and the release checks (`semantic_rescoring.json`, `semantic_uncertainty.json`,
  `revision_controls_summary.json`, `reprobreak_*` inventories, rows, summaries and audits);
- `results/revision/` (the number macros, `*_numbers.json`, `a2_results.json`, `h1_counts.json` and
  the `*_tables.md` files).

Recompute Table 1 from the package alone (about two minutes, `numpy` only):

```text
python code/recompute_public.py
```

This repeats the task-cluster bootstrap of `analyze_m2w.py` (2000 draws, seeds 0 and 7, same draw
order) on `results_public/` for the original and the label-free sentences, prints Table 1, and
compares every printed number with `results/m2w_summary_q7.json` and `results/m2w_summary_q7_lf2.json`;
it reports `identical` when the largest difference is below 1e-9. One statistic without the bootstrap,
the break rate of MiniLM on the MindAct view inside the frontier (44 of 364 steps):

```text
python - <<'EOF'
import json
rows = lambda f: [json.loads(l) for l in open("results_public/" + f, encoding="utf-8")]
front = {(r["sid"], r["op"]) for r in rows("m2w_flags.jsonl") if r["frontier"] and r["op"] != "ALL"}
hit = {(r["sid"], r["op"]): r["g"]["emb_mindact"]["hit"] for r in rows("m2w_outcomes_embpick.jsonl")}
right = [k for k in front if hit[(k[0], "BASE")]]
print(sum(not hit[k] for k in right), "of", len(right))
EOF
```

The Table 2 scenarios inside the AX frontier (10 of 32) are
`python -c "import json,collections; print(collections.Counter(r['membership'] for r in json.load(open('results_public/semantic_membership.json'))['rows']))"`.

`LINEAGE.json` lists, for each manuscript number or table file, the script that writes it, its inputs
and their SHA-256 in the authors' working copy, and the inputs missing from that copy. The inputs
themselves are not in the package.

Not shipped, and to be reacquired or regenerated:

- Mind2Web source files (download and hash check in `REPRODUCE.md`) and everything under `data/`:
  normalized pages, views, indexes and fixed sets.
- Every other file of `results/`: generated sentences and paraphrases (`m2w_compiled*.jsonl`),
  prompts and frozen jobs (`reader_retrieval_jobs*.jsonl`, `verifier_factorial_manifest.json`), the raw
  grounder outputs that hold shortlist text or model replies (`m2w_llm_ground*.jsonl`,
  `reader_retrieval_control.jsonl`), the ReproBreak files that name page elements
  (`reprobreak_initial_validation.json`, `reprobreak_menu_*.json`, `reprobreak_edit_calibration.json`),
  and all SQLite caches. The numbers they feed are in the files above.
- External inputs: the ReproBreak release (`code/acquire_reprobreak.py`), the Semantic
  Escalation Bench checkout (`RESCORE.md`) and the upstream Similo benchmark attribute files that
  `code/similo_repro.py` reads (`DATA.md`).
- Model weights, pinned in `MODEL-DIGESTS.json`.
- The shell launch scripts (`server_*.sh`, `run_*_loop.sh`) and the scripts of the superseded
  real-page capture and grounding pipeline. They are deliberately left out (`RIGHTS.md`);
  `REPRODUCE.md` gives the serving commands. The `real` modes of `embpick.py`, `labelfree.py` and
  `verify_ctx.py` belong to that pipeline and cannot run from this package; use their `m2w` modes.

Even with every script present, nothing here rebuilds a result until its inputs are reacquired or
regenerated as described in `REPRODUCE.md`, `DATA.md` and `RESCORE.md`.

What rebuilds exactly and what is a replication:

- Deterministic given the pinned Chromium build, source hashes and seeds: page normalization, the
  Attr, Wrap, Reorder and NavMove operators, AX extraction and the frontier check, MiniLM ranking,
  and every aggregation and bootstrap once its inputs are fixed. The Table 2 re-scoring reads the
  released outcome records and makes no model call.
- Model-dependent, hence replications: label-quoting and label-free step sentences, Relabel
  paraphrases (and so the Relabel and All variants), LLM grounding, the verifiers and the 32B
  reader. `REPRODUCE.md` pins model revisions and serving flags, but reruns on other hardware can
  change outputs even at temperature zero. The local Ollama digest was recorded after the
  historical run, not at experiment time (`REPRODUCE.md`).

## Revision validation and safe staging

Run `venv/bin/python -m unittest discover -s tests -v` for correspondence,
canonicalization, real-Chromium fixtures, and distribution-exclusion tests.
These are fixture-level checks, not a substitute for empirical frontier counts.

Run `venv/bin/python code/package_artifact.py /path/to/new-staging.zip` to create
an exact-allowlist archive of code and numeric result files with a checked SHA-256 manifest. Read
`RIGHTS.md` first. It excludes all snapshots, raw/model-generated page text, every result file not
listed above and all caches (including legacy sanitized caches). It is not yet a complete
paper reproduction release. Never ship the working directory or rely solely on
the legacy `.shipignore`. No tunnel-collected capture or descendant is approved.

`venv/bin/python code/acquire_reprobreak.py` downloads only the authors' pinned
Zenodo database and license, verifies release checksums, and records SHA-256
provenance under `data/external/reprobreak`. It does not execute downloaded code,
contact Wayback, or grant redistribution rights for underlying project content.


### Released benchmark re-scoring

See `RESCORE.md` for the complete 32-scenario Phase 2A experiment, source pins,
upstream outcome verification, paired browser capture, filter membership and
before/after rankings. No paid agent calls are needed to reproduce the re-scoring.
