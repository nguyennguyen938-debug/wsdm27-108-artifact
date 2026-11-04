# Distribution rights and provenance audit

Updated 2026-10-10; source-license checks were performed 2026-10-08 against the upstream records and the pinned local license
files. This is a research artifact audit, not a legal opinion.
Public availability and a model's weight license do not by themselves clear
third-party page text reproduced in outputs. No snapshot or page-derived model
text is approved for redistribution in the current staging bundle.

| Material / local scope | Evidence | Distribution disposition |
| --- | --- | --- |
| Mind2Web source JSON, `data/m2w_pages`, `data/m2w_views`, indexes and fixed sets | [Official dataset card](https://huggingface.co/datasets/osunlp/Mind2Web) declares CC BY 4.0 and research purpose; normalized HTML changes are documented in DATA.md | Excluded. The dataset-level license was verified, but it is not treated as separate clearance from each page-content owner; provide acquisition/reconstruction code instead. |
| Original Similo attribute files in `data/real/similo_benchmark` | [Upstream repository](https://github.com/michelnass/Similo2), revision recorded in DATA.md; no explicit license in the local provenance record | Excluded; do not infer permission from GitHub availability. |
| All Wayback captures, including `similo_pages`, `similo_pages_noif`, quarantine directories and any polite captures | Collection history in DATA.md; tunnel evasion disqualifies the previous collection independently of copyright | Excluded without exception. No new requests to the archive are part of this revision. Identified local captures and descendants were deleted on 2026-10-10. Rented-server copy deletion is not yet verified. A metadata-only local deletion receipt records the local deletion; it is not part of the code-only package. |
| All real-page views, sentences, summaries and caches, including files previously called `*_ship.sqlite` | Descendants of excluded snapshots can retain labels or prompt text | Identified local files deleted, including mixed caches and renamed shipping caches. No payload backup was made; remote status remains unverified. |
| Mind2Web generated sentences, paraphrases, candidate representations, prompts and replies in `results/` | Outputs depend on page content. [Qwen AWQ model card](https://huggingface.co/Qwen/Qwen2.5-32B-Instruct-AWQ) declares Apache-2.0; [Llama AWQ card](https://huggingface.co/hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4) refers to the Llama 3.1 license | Excluded. Model licensing does not remove source-content/privacy obligations. We do not assert that every generated string is independently licensed. |
| ReproBreak release in `data/external/reprobreak` | [Authors' archival release](https://doi.org/10.5281/zenodo.21171968) publishes a `LICENSE` file; the pinned local file is MIT, SHA-256 `3b247e78f3250f00b143f4023fc0d4151e8331e4a00fe9f28d9b4a2606193163`. The Zenodo page itself does not supply a typed license value. Release checksums are pinned by the acquisition script. | Local research input, excluded from staging bundle. Check component licenses of each underlying repository before redistributing extracted source/page fixtures. The release license is not blanket clearance for all embedded projects. |
| Angular-Slickgrid old/new checkouts, local builds, rendered snapshots and extracted features | Root MIT license retained at both exact commits listed in DATA.md, SHA-256 `594eb9510f1dd3293c9dcce6a3c7cfc6efd10a8da9dd1f6a225383e46f4add97`; generated pages include third-party dependency styles/assets | Excluded. Root source permission does not certify all embedded dependency/content rights. No snapshot redistribution approval is claimed. |
| Enhanced Similo source and source-based scoring port | [Pinned upstream repository](https://github.com/ast-fortiss-tum/web-element-localization-using-similo-like-approaches) declares MIT; the local license is SHA-256 `8df53d7ed82d811e31a5e67f65689eb041b5632ffb0d28d18822c2f5335df0b0`, and the full notice is in THIRD_PARTY.md; source hashes are in the baseline result | The port must carry the MIT notice if staged later. External checkout, benchmark snapshots and candidate text remain excluded; MIT code licensing is not third-party page clearance. |
| MiniLM retriever and MS MARCO MiniLM-L12 cross-encoder weights/caches | Official [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L12-v2) cards declare Apache-2.0; exact revisions are recorded in DATA.md and result provenance | Weights and score caches are excluded. The model licenses do not clear candidate text, prompts or page-derived outputs. |
| MLX Qwen cached weights, factorial manifests/prompts and individual outputs | Pinned local snapshots and model-file SHA-256 records; [32B model card](https://huggingface.co/mlx-community/Qwen2.5-32B-Instruct-4bit) declares Apache-2.0 | All excluded. No weights or page-derived prompts are redistributed. Weight license does not independently clear page content. |
| CUDA reader job file, per-example outputs, aggregate summary and server logs | Frozen jobs contain page-derived candidate text. The pinned Qwen2.5-7B-AWQ model card declares Apache-2.0; server protocol and hashes are recorded in the result provenance. An initial server log recorded request prompts before request logging was disabled. | Job, row-level and log files remain excluded and are not copied into staging or the revision commit. The audited aggregate summary contains counts, metrics and provenance but no candidate/prompt text; it is approved only for the private revision commit and is not on the public code-only staging allowlist. Model licensing does not clear prompt content. |
| TimeWarp | Candidate alternative, not selected as a distributed input | No clearance claimed; repository availability alone is insufficient. |

## Enforced packaging rule

The earlier distribution inventories are historical exclusion records, not evidence that files
still exist or permission certificates. The 2026-10-10 deletion receipt records paths, sizes and
hashes only. The pending remote audit prevents a whole-system deletion claim. New generated data
remains excluded unless explicitly reviewed and allowlisted.

`code/package_artifact.py` is an exact-path allowlist, not a directory copy or a
denylist. All `data/`, `results/`, `logs/`, virtual environments and unknown files
are excluded. It rejects included symlinks, never overwrites an existing bundle,
and writes `SHIP-MANIFEST.json` with SHA-256 hashes and explicit tunnel-lineage
exclusion. `tests/test_packaging.py` checks raw captures, derived sentences,
renamed caches, unknown files and symlink substitution.

The resulting archive is deliberately labeled **code-only staging**, not a
complete reproducibility release. Audited aggregate evidence still needs an
explicit allowlist addition. No upload or publication is performed by the script.
Author-code licensing and anonymous release review remain prerequisites for
external publication. The old `.shipignore` and `export_ship_caches.py` are not
release-authoritative and must not be used to approve a whole-workspace upload.


The new Semantic Escalation Bench source and released outcome records are MIT
licensed. They were fetched from the authors' public GitHub repository, not from
an archive tunnel. Locally generated synthetic page captures and AX trees remain
excluded by the same exact-path packaging policy. See `RESCORE.md`.
