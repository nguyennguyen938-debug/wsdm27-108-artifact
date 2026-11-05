# Data provenance

## Current revision policy (2026-10-10)

Identified local tunnel captures and descendants were deleted, including mixed caches,
compiled sentences, views, predictions and aggregate results. A metadata-only deletion receipt
(paths, sizes and hashes, no page content) records this local deletion; it is not part of this
package. Remote copies on the rented server remain unverified pending endpoint access or
destruction confirmation; complete deletion is not yet claimed. No archive permission was obtained and no capture was resumed.
Current manuscript numbers use independent Mind2Web, ReproBreak and Semantic Escalation Bench inputs.
All remaining page snapshots, per-example derivatives and caches stay outside the exact-path
distribution allowlist (code and numeric result files only). `REPRODUCE.md` and `MODEL-DIGESTS.json` specify reconstruction.

The authors' ReproBreak Zenodo release (10.5281/zenodo.21171968, with an
included MIT license file; the record page itself has no typed license value)
was acquired through `code/acquire_reprobreak.py`, with pinned release MD5 and
recorded SHA-256 in `data/external/reprobreak/acquisition.json`. This release is
independent of the excluded archive collection. The initial-state experiment
below is complete; it is not a full benchmark reproduction or component-level
redistribution clearance.

## ReproBreak initial-state release check (2026-10-08)

- Inventory: 449 released break cases, four repositories, 56 commit pairs.
- Source: `ghiscoding/angular-slickgrid`, old commit
  `891007c696c55bd5ec2f85f58761cd8608623092`, new commit
  `cb20cf6554c83808b1253928690aac06afd3bb39`. The MIT root license is retained
  in each source checkout. Third-party assets/dependencies are not individually
  cleared for distribution; all source checkouts and captures remain excluded.
- Both production builds used Node v25.8.1, frozen Yarn 1.22.22 lockfiles,
  isolated caches and disabled install lifecycle scripts. This differs from the
  package's Node 20 Docker recipe. Build hashes: old `522f82b2fe9baaf9`, new
  `2c9350b62f1619aa`. The two Bootstrap selector warnings were not suppressed.
- `capture_reprobreak.py` serves only local build files, permits only loopback
  browser requests, records blocked external hosts, enables application JS,
  fixes Date and a seeded Math.random, and uses viewport 1200 x 1020. Captures
  embed loaded CSS rules and freeze form state. Script/network-off restoration
  matches the live pointed AX signature on all 32 successful page captures.
  Two pages (both GraphQL route versions) failed because local rows never loaded.
- Initial-state screen: 17 routes, all 210 mined cases in this selected pair
  (the largest of the 56 pairs). The 8 cases on the GraphQL route have no capture,
  so 202 cases reach the screen. `capture_reprobreak.py` marks a case compatible
  only if its old and new targets are unique and visible and agree on tag, text,
  column and row top; 120 cases fail (58 of them first on text) and are excluded.
  The other 82 pass `validate_reprobreak.py`, which checks old/new unique visible
  selector matches, equal DOM path/tag/text/value/grid ID/row position/column,
  and failure of the old selector on the new release; none of the 82 is dropped
  there. Deduplication yields 43 targets on eight routes. All preserve the mapped pointed AX tree. This is
  a precise initial-state oracle, not a replay of subsequent Cypress actions.
- `evaluate_reprobreak.py` records exact-element and action-equivalence outcomes
  separately. The old CSS fails on all 43; XPath, id-XPath, attribute replay and
  the released Legacy Similo/VON/Hybrid algorithms each recover 43 exact targets.
  AX role/name replay recovers 23 exact targets or 27 action-equivalent targets.
  No eligible targets survive the frontier, so ranking after filtering is
  undefined. One commit pair does not support an across-release confidence interval.

## Second-pair stateful menu probes (2026-10-08)

To check sensitivity to the first pair's initial-state selection, the next-largest
Angular-Slickgrid pair by released case count (33 cases) was selected. It changes
`cy.get` menu anchors by adding `.slick-menu-command-list` in all 33 cases. The
first two cases in source order in `example01.cy.ts`, IDs 1169 and 1170, were
translated into an instrumented Playwright prefix, including earlier nonmutating
grid assertions, menu opening, actual terminal click endpoints and post-sort
assertions. This is not execution of Cypress or all 33 cases. The mined anchor
and full action endpoint are logged separately and must not be conflated.

- Old commit `79a6802b75b15effa6f1b9fbce30f57c36dd7559`; new commit
  `b779ef14186481ebbd3ff32c1167729989feb3cf`. Both root MIT licenses are identical
  and retained; embedded components remain excluded from distribution.
- Local detached worktrees are `data/external/angular-slickgrid-release2-{old,new}`.
  Frozen Yarn 1.22.22 installs used isolated caches, ignored lifecycle scripts,
  and network concurrency two. Production builds ran Node v25.8.1 with two build
  workers per version, a deviation from the released Docker recipe. Build hashes
  are `bcbed82804adb486` and `16320d83ef1f7857`. The declared zone.js peer mismatch,
  missing Popper peer, Node non-LTS warning and two Bootstrap selector
  warnings are recorded, not suppressed.
- The initial translation used border-box height instead of jQuery's content
  height and failed before reaching either target. V1 is retained in
  `reprobreak_menu_states_v1.json`. The geometry diagnosis measured 226px bounding
  height, 225px content height and a 1px border in both grids/versions. V2 uses
  the released content-height assertion, without relaxing its expected value.
- Both corrected action chains pass their pre/post assertions. Four live/frozen
  pointed AX comparisons agree. Correspondence removes only the new menu wrapper
  from a separate mapping copy and checks path, tag, own text and value; actual
  rendered pages are unchanged. Both target mappings agree. The old terminal
  action selector succeeds on old and fails on new; both updated chains succeed.
- Both probes lie outside the frontier. The new tree adds a nested menu and
  labels the outer menu `Header Menu`. VON, Hybrid and Legacy Similo recover 2/2
  exact endpoints; XPath/id-XPath/attribute replay recover 0/2. Role/name replay
  is 0/2 exact but 2/2 action-equivalent. Filtering keeps both, leaving this panel's
  rankings unchanged. These are two sequential states on one route, not independent
  tasks or a benchmark-wide estimate. Do not pool them with the initial-state
  anchor panel to imply a uniform target oracle.

`probe_reprobreak_menu_states.py` and `evaluate_menu_states.py` write versioned
results, capture/build/source hashes, oracle checks and AX differences. Browsers
allow only loopback requests. No live third-party page or archive was contacted.
All resulting snapshots, extracted content and generated outputs remain excluded.

## Enhanced Similo implementation provenance

The public MIT repository
https://github.com/ast-fortiss-tum/web-element-localization-using-similo-like-approaches
is pinned at `17dca8de97a1551a2b20a7bddbd9756d9c7bf0bf` and stored locally under
`data/external/enhanced-similo`. `enhanced_similo.py` ports the released Legacy
comparison functions and VON/top-10 Combined ranking; its six browser feature
extractors run unchanged. Geometry is recomputed in Chromium. It preserves the
release's string truncation, integer scoring, bounding-rectangle overlap and
reverse-order ties. These are reimplementations, not executions of the Scala
binary (the laptop has no Java runtime). Source hashes accompany the result,
seven source-detail fixtures test the port, and `THIRD_PARTY.md` retains MIT notice.
Port v1 used Python whitespace splitting, which differs from Java at boundaries.
Its measured outputs are retained with `_v1_python_split` suffixes. Port v2
matches Java boundary splitting and records/checks its version on features and
results. The corrected real-release and five-seed synthetic runs both completed.
Their exact-target outcomes are unchanged from v1; current analyses use only v2.

## Same-target calibrated edits and CSS control (2026-10-08)

`reprobreak_edit_calibration.json` freezes leave-one-route-out attribute-edit
frequencies from 13 structurally alignable routes (6114 modeled edits), five
seeds and eight evaluated routes. No evaluated route, gold target or model
outcome enters its fitting fold. Forty generated pages yield 215 instances of
the same 43 old targets. All eight tested locator baselines have exactly the
same per-target success outcomes on synthetic and real releases. Synthetic
AX preservation ranges from 53.5% to 69.8% across seeds versus 100% on the real release.
This is one release pair, not independent held-out-release validation. Text,
structural and stylesheet edits remain unmodeled. A post-hoc diagnosis of the
first failing seed per affected route finds that reverting only `aria-hidden`
restores the original tree on all four diagnosed routes. It does not refit the
calibration or replace its measured outcomes.

`audit_release_restoration.py` isolates CSS removal on 134 unique initially
visible matched targets across 28 local route/version pages. Both cells freeze
the same DOM and disable scripts/network. Removing style elements, stylesheet
links and inline styles makes 32 targets non-visible, with zero absent from
the DOM. No formerly reachable AX target becomes unreachable; six targets
gain AX reachability. The 32 visibility losses already lack AX candidates in
the CSS-preserved cell. This is not a script-removal experiment or an
explanation of Mind2Web's separate restoration discrepancies.

## Matched retriever/reader replication (completed 2026-10-08)

`reader_retrieval_control.py` prepares all 3339 applied quoted-query variants,
three views and two retrievers (20034 jobs). The pinned MiniLM-L6 and MS MARCO
MiniLM-L12 cross-encoder use the same step-only query and candidate pool, top
15 restored to document order. Both shortlists use the same prompt, including
task text. Choices use single-token letters A to O because Qwen numeric choices
10 to 15 span two tokens. The local MLX run was stopped after 16235 complete rows
and is not analyzed. A fresh CUDA run instead evaluates both cells with
`Qwen/Qwen2.5-7B-Instruct-AWQ` at revision
`b25037543e9394b818fdfca67ab2a00ecc7dd641`, vLLM 0.6.3.post1, torch
2.4.0+cu121 and transformers 4.45.2. Guided choice, temperature 0 and seed 0
are fixed; request logging is disabled for the completed endpoint. This is a
separate matched replication, not a continuation or pooling of the interrupted
MLX rows or historical AWQ grounding cells.

All 20034 CUDA records pass exact-key, source/view/job/prompt checksum,
selection-oracle and model/revision/runner provenance checks. The prediction
SHA-256 is `7b2925b82226393cecbf323ec33240423d3e20e61ec84ed5c17fef4205a43131`.
Cross-encoder minus MiniLM clean reader accuracy is -0.5 [-4.1, 3.0], +6.8
[+3.0, +10.1] and +11.5 [+8.0, +15.0] points for AX, MindAct and raw DOM.
Within the single-operator frontier, break rates are 0.0/0.0%, 12.3/7.2% and
20.0/17.9% for MiniLM/cross-encoder on the three views. Intervals use 2000
task-cluster resamples. The full row-level output and frozen jobs contain
page-derived candidate text and remain excluded from distribution; only the
audited aggregate summary is approved for the private revision commit.

An initial preparation attempt incorrectly assumed DOM markers uniquely
identify AX candidates. It was stopped before reader inference; its 324 jobs
remain in `reader_retrieval_jobs_v1_incomplete.jsonl`. Protocol v2 reconstructs
duplicate-marker shortlist entries from saved per-representation CE scores,
preserving distinct AX candidates, and tests this case explicitly.

The cross-encoder is `cross-encoder/ms-marco-MiniLM-L12-v2` at revision
`7b0235231ca2674cb8ca8f022859a6eba2b1c968`; its official card declares
Apache-2.0 and MS MARCO passage-ranking training. It is not trained on
Mind2Web. The MiniLM bi-encoder revision is listed in the Models section below.

## Matched local verifier factorial (completed 2026-10-08)

`verifier_factorial.py` freezes all 1092 first proposals from BASE/ALL in the
saved Qwen-7B AX run, with input hashes, no correctness-based sample selection,
and no input exclusions. Four cells use the same prompt stem, varying only
model size (7B/32B) and shortlist context (chosen/full). All use MLX 4-bit,
not historical AWQ or Ollama inference. The cached local snapshots are:

- `mlx-community/Qwen2.5-7B-Instruct-4bit`, revision
  `c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed`.
- `mlx-community/Qwen2.5-32B-Instruct-4bit`, revision
  `2938092373e5f97b95538884112085364c2da315`.

MLX 0.32.3, mlx-lm 0.32.0, transformers 5.18.0. Each provenance record hashes
the model safetensors, tokenizer and configuration files. Network/model downloads
and remote code are disabled. The score normalizes first-token mass over explicit
single-token yes/no case/space variants, retaining raw answer masses. Prompts
over 8192 tokens are rejected, never silently truncated. This is retrospective
verifier discrimination, not a new repair policy or a preregistered forecast.
All 4368 records (1092 proposals × four cells) pass complete-key, input/prompt
checksum, model/source provenance, oracle and probability-mass checks. Pooled
chosen/full AUCs are 0.695/0.713 at 7B and 0.710/0.812 at 32B. The paired
size × context interaction is 0.084 [0.046, 0.119] (2000 task-cluster resamples,
73 tasks); separate BASE and ALL analyses also retain positive interactions.
Full cell intervals, threshold-0.5 accuracy/error rates, Brier scores and raw
answer-mass quantiles are in `verifier_factorial_summary.json`. Floating-point
answer-mass sums can exceed one by a few parts per million and are validated
with explicit numerical tolerance; no scores were clipped or calibrated.

## Mind2Web (Deng et al., NeurIPS 2023), licence CC BY 4.0
- The complete indexed-source resource audit (548 snapshots, including the two
  steps excluded because normalization drops their gold element) finds zero style elements, stylesheet links, inline
  style attributes or script elements. `snapshot_resource_inventory.json`
  records per-snapshot counts and hashes plus source JSON checksums. The supplied
  DOM dumps therefore do not provide a CSS/scripts-enabled counterfactual for
  the 26/546 visibility discrepancies. No current-site assets were substituted
  for historical resource bytes. The causal CSS control uses the separately
  built local releases, where paired resources are available.
- Source: https://huggingface.co/datasets/osunlp/Mind2Web, files `data/train/train_0.json`
  and `data/train/train_10.json`, downloaded 2026-10-05.
- SHA-256: see `data/mind2web/SHA256SUMS` (written by `code/build_m2w.py` run).
- Use: 73 tasks (at most two per website, seed 0, 40 websites), 546 action steps with a
  gold element. Each step's `raw_html` DOM snapshot is normalised to browser-ready HTML
  (`code/pages.py`): `<text>` wrappers unwrapped, `aria_*` attributes restored to ARIA
  names, anchors without an href get `href="#"`, elements the snapshot records as
  unrendered (`bounding_box_rect = -1,-1,-1,-1`) get `display:none`. The snapshot keeps a
  whitelist of attributes (class, id, alt, aria-label, title, type, name, role, value,
  placeholder); href and data-* attributes are absent in the source. Accessibility trees are
  computed with Chromium (Playwright chromium-headless-shell 1243, Chrome 153) with
  JavaScript and network disabled. Only the test split is password protected; we use train
  because no component is trained.
- Synthetic: the six drift operators are synthetic transforms of these real pages and are
  labelled as such in the paper. Relabel paraphrases come from the local LLM and are stored
  in `results/m2w_compiled.jsonl`.

## Similo benchmark (Nass et al., TOSEM 2023), no licence file in the repository
- Source: https://github.com/michelnass/Similo2 (commit 743ddede, 2022-11-29), folder
  `WidgetLocator/apps`: for 48 websites the old and new Wayback Machine URLs (in
  `WidgetLocator.java`) and 809 `old_xpath`/`new_xpath` element pairs with recorded
  attributes. Copied to `data/real/similo_benchmark/` for reference; not redistributed.
- The historical capture operation routed around the archive's HTTP 429 limit via a rented-server
  tunnel. That practice was unacceptable. This collection and its local descendants were deleted
  on 2026-10-10; retained metadata records the deletion rather than page content. Original
  upstream Similo attribute files were obtained independently and are not tunnel descendants.
- Polite recapture had stopped on 2026-10-07 with no successful sites and was not resumed.
- Mixed LLM caches and earlier caches named `*_ship.sqlite` were deleted rather than attempting
  to infer clearance from their names. No current results or reconstruction commands require them.
- Remote copies historically synchronized to `/root/wsdm-08-WebShape` are not yet verified absent.

## Models
Served with vLLM 0.6.3.post1 (torch 2.4.0+cu121, transformers 4.45.2) on a rented GPU (H100 MIG
slice); Hugging Face snapshot revisions:
- `Qwen/Qwen2.5-7B-Instruct-AWQ` b25037543e9394b818fdfca67ab2a00ecc7dd641: grounder and self-check
  verifier (main run `_q7`, constrained-choice decoding).
- `hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4` db1f81ad4b8c7e39777509fac66c652eb0a52f91:
  replication grounder (`_l8`).
- `Qwen/Qwen2.5-32B-Instruct-AWQ` 5c7cb76a268fc6cfbb9c4777eb24ba6e27f9ee6c: context-aware verifier
  and label-free step sentences.
- `sentence-transformers/all-MiniLM-L6-v2` 1110a243fdf4706b3f48f1d95db1a4f5529b4d41: candidate
  ranking (mean pooling, L2 normalisation).
- Laptop: Ollama `qwen2.5:7b` wrote the label-quoting step sentences (model rewrites of the recorded
  Mind2Web action; Mind2Web has no step-level sentences) and the Relabel paraphrases
  (`results/m2w_compiled.jsonl`).
- `Qwen/Qwen2.5-32B-Instruct-AWQ` also wrote the label-free sentences.
  - v1 (`m2w_compiled_lf.jsonl`) banned the target label only. 31.5% of v1 sentences shared a word
    with the Relabel paraphrase, so v1 is superseded.
  - v2 (`m2w_compiled_lf2.jsonl`, used in the paper) bans the target label and the paraphrase.
  - Leak audit: `results/intent_quote_audit.json`.
- One backend per table cell. All 7B grounding numbers come from vLLM AWQ (`_q7`, `_q7_lf2`); the 32B
  reader (`_q32`) and the 32B verifier use the 32B AWQ snapshot above. The Ollama build is used only
  for sentence and paraphrase generation.
Temperature 0 and seed 0 throughout. Historical mixed prompt caches were deleted; regenerate
Mind2Web-only caches using the separate names in REPRODUCE.md. Saved Mind2Web outcome rows remain
available locally for aggregate regeneration.


## Released-suite re-scoring (2026-10-10)

`semantic-escalation-bench` is a separately sourced MIT-licensed synthetic local
benchmark at revision `9b0d2e575bd119710c464c834eb1476ca6bdaca6`. The upstream
Phase 2A verifier passes all 800 released records. New browser measurements cover
all 32 scenarios at three paired reference checkpoints (192 live/restored states).
Ten scenarios are inside, 22 outside and none unresolved. Runtime renderer and
generator identity are checked against the records' original execution revision.
`RESCORE.md` gives complete commands and distinguishes conditional workflow scores
from grounding invariance. Captures and per-instance trees remain local-only.
