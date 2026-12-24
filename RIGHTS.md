# Distribution rights and provenance audit

Updated 2026-10-10, numeric result files added 2026-11-05; source-license checks were performed 2026-10-08 against the
upstream records and the pinned local license files. This is a research artifact audit, not a legal opinion.
Public availability and a model's weight license do not by themselves clear
third-party page text reproduced in outputs. No snapshot or page-derived model
text is approved for redistribution in the current staging bundle. The only files from `results/` that are
approved are the numeric result files in the last row of the table (numbers, ids and flags; no text).

| Material / local scope | Evidence | Distribution disposition |
| --- | --- | --- |
| Mind2Web source JSON, `data/m2w_pages`, `data/m2w_views`, indexes and fixed sets | [Official dataset card](https://huggingface.co/datasets/osunlp/Mind2Web) declares CC BY 4.0 and research purpose; normalized HTML changes are documented in DATA.md | Excluded. The dataset-level license was verified, but it is not treated as separate clearance from each page-content owner; provide acquisition/reconstruction code instead. |
| Original Similo attribute files in `data/real/similo_benchmark` | [Upstream repository](https://github.com/michelnass/Similo2), revision recorded in DATA.md; no explicit license in the local provenance record | Excluded; do not infer permission from GitHub availability. |
| All Wayback captures, including `similo_pages`, `similo_pages_noif`, quarantine directories and any polite captures | Collection history in DATA.md; tunnel evasion disqualifies the previous collection independently of copyright | Excluded without exception. No new requests to the archive are part of this revision. Identified local captures and descendants were deleted on 2026-10-10. Rented-server copy deletion is not yet verified. A metadata-only local deletion receipt records the local deletion; it is not part of the distributed package (code and numeric result files). |
| All real-page views, sentences, summaries and caches, including files previously called `*_ship.sqlite` | Descendants of excluded snapshots can retain labels or prompt text | Identified local files deleted, including mixed caches and renamed shipping caches. No payload backup was made; remote status remains unverified. |
| Mind2Web generated sentences, paraphrases, candidate representations, prompts and replies in `results/` (for example `m2w_compiled*.jsonl`, `m2w_llm_ground*.jsonl`, `reader_retrieval_jobs*.jsonl`, `verifier_factorial_manifest.json`) | Outputs depend on page content. [Qwen AWQ model card](https://huggingface.co/Qwen/Qwen2.5-32B-Instruct-AWQ) declares Apache-2.0; [Llama AWQ card](https://huggingface.co/hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4) refers to the Llama 3.1 license | Excluded. Model licensing does not remove source-content/privacy obligations. We do not assert that every generated string is independently licensed. |
| ReproBreak release in `data/external/reprobreak` | [Authors' archival release](https://doi.org/10.5281/zenodo.21171968) publishes a `LICENSE` file; the pinned local file is MIT, SHA-256 `3b247e78f3250f00b143f4023fc0d4151e8331e4a00fe9f28d9b4a2606193163`. The Zenodo page itself does not supply a typed license value. Release checksums are pinned by the acquisition script. | Local research input, excluded from staging bundle. Check component licenses of each underlying repository before redistributing extracted source/page fixtures. The release license is not blanket clearance for all embedded projects. |
| Angular-Slickgrid old/new checkouts, local builds, rendered snapshots and extracted features | Root MIT license retained at both exact commits listed in DATA.md, SHA-256 `594eb9510f1dd3293c9dcce6a3c7cfc6efd10a8da9dd1f6a225383e46f4add97`; generated pages include third-party dependency styles/assets | Excluded. Root source permission does not certify all embedded dependency/content rights. No snapshot redistribution approval is claimed. |
| Enhanced Similo source and source-based scoring port | [Pinned upstream repository](https://github.com/ast-fortiss-tum/web-element-localization-using-similo-like-approaches) declares MIT; the local license is SHA-256 `8df53d7ed82d811e31a5e67f65689eb041b5632ffb0d28d18822c2f5335df0b0`, and the full notice is in THIRD_PARTY.md; source hashes are in the baseline result | The port must carry the MIT notice if staged later. External checkout, benchmark snapshots and candidate text remain excluded; MIT code licensing is not third-party page clearance. |
| MiniLM retriever and MS MARCO MiniLM-L12 cross-encoder weights/caches | Official [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L12-v2) cards declare Apache-2.0; exact revisions are recorded in DATA.md and result provenance | Weights and score caches are excluded. The model licenses do not clear candidate text, prompts or page-derived outputs. |
| MLX Qwen cached weights, factorial manifests/prompts and individual outputs | Pinned local snapshots and model-file SHA-256 records; [32B model card](https://huggingface.co/mlx-community/Qwen2.5-32B-Instruct-4bit) declares Apache-2.0 | All excluded. No weights or page-derived prompts are redistributed. Weight license does not independently clear page content. |
| CUDA reader job file, per-example outputs, aggregate summary and server logs | Frozen jobs contain page-derived candidate text. The pinned Qwen2.5-7B-AWQ model card declares Apache-2.0; server protocol and hashes are recorded in the result provenance. An initial server log recorded request prompts before request logging was disabled. | Job, row-level and log files remain excluded and are not copied into staging or the revision commit. The audited aggregate summary contains counts, metrics and provenance but no candidate/prompt text; it is on the public allowlist with the other numeric result files (last row). Model licensing does not clear prompt content. |
| ReproBreak files that quote page elements: `reprobreak_initial_validation.json`, `reprobreak_menu_baselines_v2.json`, `reprobreak_menu_states_v1.json`, `reprobreak_menu_states_v2.json`, `reprobreak_edit_calibration.json`, and the superseded `*_v1_python_split*` files | They hold element text, accessibility names, selectors, XPaths, class names and attribute values of rendered third-party pages | Excluded. The ReproBreak numbers they feed are in `reprobreak_calibrated_summary.json`, `reprobreak_inventory.json`, `reprobreak_restoration_audit.json`, `reprobreak_initial_baselines.json`, `reprobreak_calibrated_rows.jsonl` and `reprobreak_calibrated_ax_diagnosis.json` (node ids, route paths, counts and flags). |
| TimeWarp | Candidate alternative, not selected as a distributed input | No clearance claimed; repository availability alone is insufficient. |
| Numeric result files: the `m2w_summary*.json`, repair, frontier, input-audit, retrieval, reader, verifier and Table 2 summaries, `results/revision/*`, `fixedset_q7.jsonl`, `frontier_uncached_q7.jsonl`, `verify_ctx_m2w_q7*.jsonl`, `cross_encoder_*_mps.jsonl`, `input_audit_rows.jsonl` and `reprobreak_calibrated_rows.jsonl`, copied unchanged; and the tables written to `results_public/` (the forecast record with its time stamps converted to UTC; hit flags and chosen node ids per step, drift operator and grounder; frontier flags per step and per scenario; reader-control rows; the Table 2 scenario membership) | Audited field by field on 2026-11-05 (`code/export_public_results.py`, `tests/test_public_results.py`). Fields are counts, rates, intervals, SHA-256 hashes, booleans, Mind2Web annotation ids and backend node ids (the dataset's public identifiers), site, domain and benchmark application names, route paths of the ReproBreak demo application, operator and grounder names, model and package versions, and the authors' own notes. The step-level tables are written from a field whitelist; fields that hold shortlist or candidate text (`rep`), step sentences (`query`, `label`, `new_label`), element names, prompts, replies and the Mind2Web `task` text are dropped and cannot reach the output. SHA-256 of prompts and page views appear as hashes only | Included, at the exact paths in `code/export_public_results.py`. These files contain no page text and no text written by a model. Hit flags and node ids are measurements about the dataset; including them is not a claim that the underlying pages are cleared, and the dataset terms above still apply to the pages themselves. |

## Enforced packaging rule

The earlier distribution inventories are historical exclusion records, not evidence that files
still exist or permission certificates. The 2026-10-10 deletion receipt records paths, sizes and
hashes only. The pending remote audit prevents a whole-system deletion claim. New generated data
remains excluded unless explicitly reviewed and allowlisted.

`code/package_artifact.py` is an exact-path allowlist, not a directory copy or a
denylist. All `data/`, `logs/`, virtual environments and unknown files are excluded, and so is every
file of `results/` that is not one of the audited numeric files named in
`code/export_public_results.py`. It rejects included symlinks, never overwrites an existing bundle,
and writes `SHIP-MANIFEST.json` with SHA-256 hashes and explicit tunnel-lineage
exclusion. Before packing, it runs `export_public_results.scan_bytes` on every numeric result file and
refuses the build on a banned field name (`rep`, `text`, `name`, `label`, `query`, `intent`, `prompt`,
`reply`, `new_label`, `shortlist`, `sentence`, `html`, `title`, `task` and others), a free-text string
outside the authors' notes, an id field that is not an id, or a local path, account name or address.
`tests/test_packaging.py` checks raw captures, derived sentences, renamed caches, unknown files,
symlink substitution and the rejection of result files with such fields; `tests/test_public_results.py`
checks the field policy itself and the shipped files.

The resulting archive is deliberately labeled **code plus numeric result files**, not a
complete reproducibility release: it has no snapshots, no page text and no model-written text. A new
result file ships only after the same field-by-field audit and an explicit allowlist addition. No upload
or publication is performed by the script.
The authors' code is released under the MIT license (`LICENSE`). That license does not extend to the
third-party material in the table above. The old `.shipignore` and `export_ship_caches.py` are not
release-authoritative and must not be used to approve a whole-workspace upload.


The new Semantic Escalation Bench source and released outcome records are MIT
licensed. They were fetched from the authors' public GitHub repository, not from
an archive tunnel. Locally generated synthetic page captures and AX trees remain
excluded by the same exact-path packaging policy. See `RESCORE.md`.
