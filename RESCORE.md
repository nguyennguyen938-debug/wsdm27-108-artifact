# Reproduce the released-suite re-scoring

This is a new reference-state partition of the complete public Phase 2A suite from
[Semantic Escalation Bench](https://github.com/deepak-or1/semantic-escalation-bench),
not a new execution of its paid agents. The released C/D policies use
`anthropic/claude-haiku-4-5`; these third-party policy records are distinct from
the paper's own grounding, generation and verification experiments with 7B to 32B models. The source is MIT licensed. No Wayback data,
API key, external account, paid model call or live production site is used.

Run from `artifact/`, after installing `requirements.txt` and Chromium as in
`REPRODUCE.md`. Node 20+ and npm are required. Use a fresh destination.

```sh
mkdir -p data/external results logs
git clone https://github.com/deepak-or1/semantic-escalation-bench.git data/external/semantic-escalation-bench
git -C data/external/semantic-escalation-bench checkout 9b0d2e575bd119710c464c834eb1476ca6bdaca6
cd data/external/semantic-escalation-bench
npx --yes pnpm@9.15.9 --filter @ssda/lab... install --frozen-lockfile --ignore-scripts
node_modules/.bin/tsx scripts/verify-suite.ts evidence/phase2a/runs/* --suite data/phase2a/scenario-suite.json --expect-policies A,B,B2,C,D --expect-trials 5
LAB_PORT=45871 node_modules/.bin/tsx apps/lab/src/server.ts
```

Keep that terminal open. In a second terminal, from `artifact/`:

```sh
venv/bin/python code/rescore_semantic_benchmark.py capture
venv/bin/python code/rescore_semantic_benchmark.py analyze
venv/bin/python code/analyze_semantic_uncertainty.py
venv/bin/python code/make_semantic_table.py
```

Stop the lab with Ctrl-C afterward. Browser traffic is restricted to the local lab.
The script checks the source revision and renderer/generator identity against the
released outcomes' execution commit `867723c838a119e6fd99626efe33d78fe77d0a09`.

Each of the 32 scenarios is paired with the clean site at the same seed. The three
reference checkpoints are the empty login form, authenticated standings at initial
render, and authenticated odds at initial render. Each live DOM is restored with
scripts/network disabled. All 192 AX trees must reproduce their live counterparts.
For the class/id-only family, the code additionally checks an order-preserving DOM
correspondence after removing the manipulated class/id hooks and CSS/script bodies;
native control attributes, content, tag order and hidden markers must agree. Other
scenarios need a differing unpointed tree to establish an outside witness. An
unresolved correspondence stays in the retained group, never silently removed.

The measured partition is 10 inside, 22 outside, zero unresolved. Five sweeps have
identical outcomes within every scenario-policy cell. Scores therefore count
scenarios, not 800 independent samples. Rankings change from D > C > B2 > A > B
to D > A > C > B = B2. Dropping the two class-level-zero controls gives 8/30 inside
and the same before/after ranking. Raw captures and per-scenario AX trees remain
local and are excluded from the distributed package; only the per-scenario membership labels and
tree hashes ship, in `results_public/`.

`analyze_semantic_uncertainty.py` verifies the membership digest and all 25 released
result-file digests against `semantic_rescoring.json` before analysis. It resamples
32 scenarios with replacement 20,000 times (NumPy seed 20261011), sharing every draw
across policies and applying the retained mask within that draw. Before/after
contrasts therefore preserve pairing; the retained denominator varies. All 20,000
draws have at least one retained scenario. Five identical repeats are collapsed
to one outcome per scenario-policy cell. The generated `semantic_uncertainty.json`
contains 95% percentile intervals for all policy accuracies, accuracy shifts,
competition-rank changes and ten paired policy gaps and gap shifts. Table 2 and
the manuscript macros are generated from it by `make_semantic_table.py`.

Every rank-change interval includes zero: A [-3, 0], B [-2, 0], B2 [0, 1],
C [0, 1], D [0, 1]. Negative means improved rank. A minus C is -15.6
[-40.6, 9.4] percentage points before filtering and 9.1 [-19.0, 37.5] after;
the paired gap shift is 24.7 [8.8, 45.1] points. The observed rank reversal is
unresolved even though this change in the accuracy gap excludes zero. Intervals
are exploratory without multiplicity adjustment and conditional on the designed
suite. They do not estimate independent stochastic rerun or web-wide uncertainty.
Run the hand-calculated pairing and tie checks with:

```sh
venv/bin/python -m unittest discover -s tests -p 'test_semantic_uncertainty.py'
```

These are workflow accuracies conditional on a reference-state AX partition.
Off-reference trajectories and action consequences are not certified. The upstream
version-1 records expose accuracy counters, not raw extractions; their verifier
checks internal consistency and completeness rather than independent execution.
