# Rebuild Table 1 from Mind2Web

Run in a **fresh copy of the author code**, with empty `data/m2w_pages`, `data/m2w_views`
and `results`. The runners resume by key and must not mix outputs from different model or
browser versions. The command sequence reconstructs the experiment; rerunning generation on
different hardware can change outcomes even at temperature zero. It is not a promise of
bit-identical LLM outputs. Steps without a model call (page building, the non-LLM operators,
Chromium extraction, MiniLM ranking, aggregation) are deterministic given the pinned inputs,
browser and seeds; steps that call a model, and everything computed from their outputs, are
replications (see "What the package contains" in `README.md`). The historical mixed caches were
deleted with the disallowed archive lineage. None of the commands below contacts Wayback.

## Source data and browser

```sh
python3.13 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/playwright install chromium-headless-shell
mkdir -p data/mind2web results
curl --fail --location https://huggingface.co/datasets/osunlp/Mind2Web/resolve/main/data/train/train_0.json --output data/mind2web/train_0.json
curl --fail --location https://huggingface.co/datasets/osunlp/Mind2Web/resolve/main/data/train/train_10.json --output data/mind2web/train_10.json
venv/bin/python code/verify_table1_inputs.py
MAX_TASKS=80 venv/bin/python code/build_m2w.py
```

The source hashes in `MODEL-DIGESTS.json` must match before proceeding, even though the download
URL uses the dataset's main branch. The build samples seed 0, at most two tasks per site: 73 tasks,
40 sites, 548 indexed steps. Two snapshots whose gold element is present in `raw_html` but dropped
by normalization are rejected during view construction, leaving 546. Record and check Chromium
153.0.8010.12, installed by Playwright 1.63.0, for the historical run; the 2026-11 rerun of
`audit_inputs.py` used Chromium 151.0.7922.34 and is a replication. Extraction
uses 1280×1080, scripts disabled and all network requests blocked. The source snapshots contain
no CSS/scripts. A different browser build constitutes a replication, not the historical run.

## Label-quoting sentences and paraphrases

The local Ollama `qwen2.5:7b` manifest is pinned in `MODEL-DIGESTS.json`, including layer SHA-256s.
The existing manifest predates the experiment, but its digest was recorded during this revision;
there was no separate experiment-time digest. This distinction limits historical verification.

```sh
ollama pull qwen2.5:7b
# Start `ollama serve` if its local service is not already running.
venv/bin/python code/verify_table1_inputs.py --ollama-manifest "$HOME/.ollama/models/manifests/registry.ollama.ai/library/qwen2.5/7b"
LLM_BACKEND=ollama LLM_MODEL=qwen2.5:7b LLM_CACHE=m2w_generation_only.sqlite venv/bin/python code/run_m2w.py compile
venv/bin/python code/run_m2w.py views 0 1
```

Do not silently substitute a moved Ollama tag: the manifest and layer checks must pass.
The exact prompts, token limits (48/40), retries, temperature 0 and seed 0 are in `run_m2w.py`
and `llm.py`. Derived sentences and browser views are local-only inputs, not distributed assets.

## CUDA inference environment and pinned models

Use a separate Python 3.10 environment on a compatible CUDA 12.1 GPU host:

```sh
python3.10 -m venv venv-cuda
venv-cuda/bin/pip install vllm==0.6.3.post1 torch==2.4.0 transformers==4.45.2 numpy==1.26.4 scipy==1.14.1 lxml==5.3.0 beautifulsoup4==4.12.3 rapidfuzz==3.10.0
```

The inference package versions are recorded historically; the ancillary CPU versions here
provide an explicit compatible environment. Copy only Mind2Web inputs, `code/`, and model pins
to that host. Never use the historical `server_sync.sh` or Phase A scripts that included real-page data.

Serve the main model in one terminal:

```sh
venv-cuda/bin/vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --tokenizer-revision b25037543e9394b818fdfca67ab2a00ecc7dd641 --host 127.0.0.1 --port 8108 --max-model-len 4096 --seed 0 --gpu-memory-utilization 0.8 --disable-log-requests
```

In a second terminal:

```sh
export ENC_IMPL=hf ENC_DEVICE=cuda ENC_REVISION=1110a243fdf4706b3f48f1d95db1a4f5529b4d41
export OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false SUBSET_ONLY=0 MAX_REPAIR=3
export LLM_BACKEND=openai OPENAI_URL=http://127.0.0.1:8108 LLM_MODEL=Qwen/Qwen2.5-7B-Instruct-AWQ
export LLM_CACHE=m2w_ground_q7_only.sqlite RUN_TAG=_q7
venv-cuda/bin/python code/run_m2w.py ground 24
venv-cuda/bin/python code/embpick.py m2w
```

`MODEL-DIGESTS.json` records the immutable HF revision and published weight-file SHA-256s.
MiniLM uses mean pooling, L2 normalization, 256-token truncation, top 15 candidates restored to
DOM order, and deterministic ties. The main model makes constrained numeric choices. All steps,
not the first-task-per-site subset, are evaluated. No replay row reads the generated sentence.

## Label-free condition

Stop the 7B server and serve 32B on port 8110 (adequate GPU memory is required):

```sh
venv-cuda/bin/vllm serve Qwen/Qwen2.5-32B-Instruct-AWQ --revision 5c7cb76a268fc6cfbb9c4777eb24ba6e27f9ee6c --tokenizer-revision 5c7cb76a268fc6cfbb9c4777eb24ba6e27f9ee6c --host 127.0.0.1 --port 8110 --max-model-len 4096 --seed 0 --gpu-memory-utilization 0.8 --disable-log-requests
```

```sh
LLM_BACKEND=openai OPENAI_URL=http://127.0.0.1:8110 LLM_MODEL=Qwen/Qwen2.5-32B-Instruct-AWQ LLM_CACHE=m2w_lf2_only.sqlite venv-cuda/bin/python code/labelfree.py m2w2
```

The `m2w2` mode bans content words in both the old label and the replacement paraphrase, retries
three times, and logs failures; the saved experiment has 535 passing steps. Restart the same
pinned 7B endpoint, restore the 7B environment above, then run:

```sh
INTENTS=_lf2 venv-cuda/bin/python code/run_m2w.py ground 24
INTENTS=_lf2 venv-cuda/bin/python code/embpick.py m2w
```

## Aggregate analysis and Table 1

Copy the Mind2Web result files back to the analysis environment if using a separate GPU host.
The following regenerate the table without archived pages, old mixed caches, or repair analyses:

```sh
venv/bin/python code/labelfree.py audit
venv/bin/python code/analyze_m2w.py _q7
INTENTS=_lf2 venv/bin/python code/analyze_m2w.py _q7
venv/bin/python code/make_table1.py
venv/bin/python code/make_wording_table.py
```

`make_table1.py` writes only `manuscript/tables/tab_main.tex` and a source-hash provenance file.
Table cells are regenerated from `m2w_summary_q7.json` and `m2w_summary_q7_lf2.json`; replay rows
use no sentence and show n/a in label-free columns. Table 1 excludes geometry from Similo.
Task bootstrap settings and seeds are explicit in `analyze_m2w.py`. Other main-paper diagnostics
have their own scripts and are not prerequisites for rebuilding this table.

## Table 2 uncertainty and composed inside-frontier cases

Follow `RESCORE.md` to acquire and validate the pinned public Semantic Escalation
Bench records and reference-state partition. After its `capture` and `analyze`
steps, run:

```sh
venv/bin/python code/analyze_semantic_uncertainty.py
venv/bin/python code/make_semantic_table.py
venv/bin/python -m unittest discover -s tests -p 'test_semantic_uncertainty.py'
```

These regenerate Table 2, its scenario-bootstrap intervals and the numeric macros
used in the main text and Supplement D. No agent or model reruns are needed.

With the 546 local Mind2Web views reconstructed, audit the twelve composed cases:

```sh
venv/bin/python code/audit_composed_frontier.py
```

`results/composed_frontier_audit.json` records aggregate counts and an input digest.
It checks equal pointed and unpointed signatures, identical single skip-navigation
candidates, absent gold candidates, and operator application flags. These limited
AX-coverage cases establish input invariance without successful grounding. Raw
views and the generated result files that hold page text are excluded from the staging bundle.
