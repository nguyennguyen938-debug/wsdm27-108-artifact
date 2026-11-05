# Artifact: drift robustness of web-agent grounding, measured offline

In the authors' working copy, every number in the paper is produced by the scripts in `code/`
from the raw outputs in `results/`. The distributed package is code-only and contains neither
`results/` nor `data/`; see "What the package contains" below. Data provenance and licences are
in `DATA.md`, proofs in `PROOFS.md`.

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
inputs and their SHA-256, and the inputs missing from this tree (none at present). It is written
by `revision_a1_make_lineage.py`, not by hand; rerun it after any change to a listed script or output.

Run tags: `_q7` is the main run (Qwen2.5-7B-Instruct-AWQ on vLLM, constrained-choice harness),
`_l8` the Llama-3.1-8B replication; suffix `_lf` marks the label-free step sentences. The tags
`_vllm`, `_llama` and the laptop file `m2w_llm_ground.jsonl` are an earlier harness with an
output-parsing fallback and are kept only as a documented defect. Saved Mind2Web outcome rows support local aggregate regeneration. Mixed historical
prompt caches were deleted; reconstruct page-derived generation and inference using
REPRODUCE.md when starting from the code-only package.

## Seeds and determinism

Task sampling seed 0; operator randomness is seeded per page and operator; LLM calls use
temperature 0 and seed 0 and are cached; MiniLM ranking is deterministic. Bootstrap seeds
are fixed in the analysis scripts.

## What the package contains

The code-only package written by `code/package_artifact.py` holds exactly the 88 files in its `ALLOW`
list, plus the `SHIP-MANIFEST.json` that records their SHA-256:

- Documents and pins (10): `README.md`, `DATA.md`, `RIGHTS.md`, `PROOFS.md`, `THIRD_PARTY.md`,
  `REPRODUCE.md`, `RESCORE.md`, `requirements.txt`, `MODEL-DIGESTS.json` and `LINEAGE.json`.
- Code (65 scripts): the page, operator, AX-tree and view code; the Mind2Web build, generation and
  grounding runs behind Table 1 and the analyses built on them (fixed-shortlist ablation, 32B reader,
  repair, paired sentence retention, task channel, cross-encoder and matched-reader controls, verifier
  factorial); the input and snapshot audits; the ReproBreak release checks and the Enhanced Similo
  port; the Table 2 re-scoring; the scripts that write the tables and the number macros
  (`make_tables.py`, `make_table1.py`, `make_wording_table.py`, `make_semantic_table.py`,
  `revision_a1_*.py` to `revision_a3_*.py`, `revision_h1_counts.py`, `make_revision_numbers.py`, `revision_a1_make_lineage.py`);
  and the packaging and rights gate (`package_artifact.py`, `inventory_distribution_rights.py`).
- Tests (13 files), one per area above, including `test_packaging.py`.

In the package, `unittest discover` therefore runs all 13 test files. They need the Python packages
in `requirements.txt` and, for the Chromium fixtures, a Playwright browser; they read no file under
`data/` or `results/`.

`LINEAGE.json` lists, for each manuscript number or table file, the script that writes it, its inputs
and their SHA-256 in the authors' working copy, and the inputs missing from that copy. The inputs
themselves are not in the package.

Not shipped, and to be reacquired or regenerated:

- Mind2Web source files (download and hash check in `REPRODUCE.md`) and everything under `data/`:
  normalized pages, views, indexes and fixed sets.
- All of `results/`: generated sentences and paraphrases, prompts, grounder outputs, caches, and
  the aggregate summaries and macro files built from them.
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
an exact-allowlist code-only archive with a checked SHA-256 manifest. Read
`RIGHTS.md` first. It excludes all snapshots, raw/model-generated page text,
results and caches (including legacy sanitized caches). It is not yet a complete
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
