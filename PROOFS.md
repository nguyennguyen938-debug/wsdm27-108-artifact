# Proofs

Notation. A page `p` is a DOM tree. A rendering engine induces an accessibility map
`A(p)`: the ordered, labelled tree of non-ignored accessibility nodes after removing
presentational nodes (roles `generic`, `none`, inline text boxes, line breaks, list markers).
Each node carries a label `(role, name, value, states)` and each element-backed node `n`
has a backing DOM element `el(n)`. A *drift operator* `T` maps a page `p` to a page `T(p)`
together with an injective partial correspondence `tau` from the elements of `p` to the
elements of `T(p)` (in our operators `tau` is the identity on the markers that every
pre-existing element keeps).

A *grounding policy* maps a query `q` and a page `p` to an element `g(q, p)` of `p`.

**Definition 1 (AX-preserving).** `T` is AX-preserving at `p` if there is an isomorphism of
ordered labelled trees `phi: A(p) -> A(T(p))` such that `el(phi(n)) = tau(el(n))` for every
element-backed node `n`.

**Definition 2 (factoring).** `g` factors through the accessibility tree if there is a
function `h` from (query, ordered labelled tree) to a node address of that tree (the path of
child indices from the root) such that `g(q, p) = el(node of A(p) at address h(q, A(p)))`,
where `h` sees labels and shape only, never DOM identifiers.

## Proposition 1 (invariance frontier)

(a) *Soundness.* If `g` factors through the accessibility tree and `T` is AX-preserving at
`p`, then `g(q, T(p)) = tau(g(q, p))` for every query `q`.

(b) *Tightness.* Suppose `A(p)` and `A(T(p))` each have at least two element-backed nodes
with distinct backing elements. If `T` is not AX-preserving at `p`, there are a factoring
policy `g` and a query `q` with `g(q, T(p)) != tau(g(q, p))`.

Hence the operators under which every factoring policy satisfies the metamorphic relation
`g(q, T(p)) = tau(g(q, p))` are exactly the AX-preserving ones.

*Proof.* (a) Ordered labelled trees that are isomorphic are equal as inputs of `h`, so
`h(q, A(T(p))) = h(q, A(p)) = a`. An isomorphism of ordered trees maps the node at address
`a` to the node at address `a`, so the node selected in `A(T(p))` is `phi(n)` where `n` is
the node selected in `A(p)`. Then `g(q, T(p)) = el(phi(n)) = tau(el(n)) = tau(g(q, p))`.

(b) Two cases. If `A(p)` and `A(T(p))` are not isomorphic as ordered labelled trees they are
distinct inputs, so `h` may be chosen independently on them. Pick any element-backed node
`n` of `A(p)`. Because `A(T(p))` has two element-backed nodes with distinct backing elements,
one of them, `n'`, has `el(n') != tau(el(n))` (or `tau(el(n))` is undefined). Let `h` return
the address of `n` on `A(p)` and of `n'` on `A(T(p))` for some query `q`. If instead the
trees are isomorphic, the isomorphism `phi` of ordered trees is unique, and since `T` is not
AX-preserving there is a node `n` with `el(phi(n)) != tau(el(n))`. Let `h` return the
address of `n` for some `q`. In both cases `g(q, T(p)) != tau(g(q, p))`. QED

Remarks. The statement is elementary. Its use is as a certificate: whether an instance
`(p, T)` lies inside the frontier is decided by computing two accessibility trees, with no
model call, and inside the frontier the violation rate of a factoring policy is zero rather
than merely small. Which syntactic operators are AX-preserving is a property of the engine's
accessibility computation and is measured (`results/m2w_summary_q7.json`, key `operators.*.ax_preserved`; the uncached re-issue of all frontier prompts is in `results/frontier_extras_q7.json`).
The proposition needs `h` to be a function. A sampled or nondeterministically served LLM is
a function only up to serving noise, which is measured separately (`determinism`).

## Repair accounting (an identity, used for decomposition and forecasting)

One step. The grounder proposes an element, a verifier accepts or rejects it, a rejected element is
excluded and the grounder proposes again, at most `r` times; the agent commits to the first accepted
proposal, or to proposal `r` unconditionally. Let `H_j` be the event that proposals `0..j-1` were
rejected, `c_j = P(proposal j correct | H_j)`, and `alpha_j` (`beta_j`) the probability that proposal
`j` is rejected (accepted) given `H_j` and that it is correct (wrong).

**Identity.** With `R_0 = 1` and `R_{j+1} = R_j [c_j alpha_j + (1 - c_j)(1 - beta_j)]`,

    P_r = sum_{j<r} R_j c_j (1 - alpha_j) + R_r c_r.                              (1)

*Proof.* The events "proposals 0..j-1 rejected, proposal j correct and accepted" (j < r) and
"proposals 0..r-1 rejected, proposal r correct" are disjoint and exhaust success. `P(H_j) = R_j` by
induction and the law of total probability; given `H_j`, proposal j is correct and accepted with
probability `c_j (1 - alpha_j)`. QED

Because every quantity is conditioned on the observed history, (1) reproduces in-sample accuracy
exactly; it has no modelling content of its own. It is used (i) to split a repair outcome into
proposer and verifier terms and (ii) to forecast the effect of a verifier on drifted pages from
measurements that do not require running that verifier there.

**One repair, split by the first proposal.** Let `eps_0 = 1 - c_0`, `c1w = P(proposal 1 correct |
proposal 0 wrong)`, `d = P(proposal 1 correct | proposal 0 correct)`, and let TNR (FNR) be the
verifier's rejection rate on wrong (correct) first proposals at its threshold. Then

    P_1 - P_0 = eps_0 TNR c1w - (1 - eps_0) FNR (1 - d).                           (2)

*Proof.* Without repair success is `c_0`. With one repair, a correct first proposal is kept unless
rejected (probability FNR), in which case success needs proposal 1 correct (probability d); a wrong
first proposal is replaced when rejected (probability TNR) and then succeeds with probability c1w.
So `P_1 = c_0 (1 - FNR) + c_0 FNR d + eps_0 TNR c1w`, and subtracting `c_0` gives (2), assuming the
verdict on proposal 0 is independent of proposal 1's correctness given proposal 0's correctness. QED

**Corollary (likelihood-ratio condition).** One repair helps iff
`TNR / FNR > [(1 - eps_0) / eps_0] * [(1 - d) / c1w]`. With a perfect verifier
(`TNR = 1`, `FNR = 0`) the gain is `eps_0 c1w`, and the ceiling for `r` repairs is the probability
that any of proposals `0..r` is correct, which the logged chains give directly.

**Forecast used in the paper.** TNR, FNR, c1w and d are estimated on clean pages only; `eps_0` for
an operator is the error of the first proposal on the drifted pages, which needs one grounding run
and no verifier. The forecast and its threshold are written to `results/repair_prediction_q7.json`
(SHA-256 recorded in the revision log) before the drifted repair outcomes are computed.

The constant-rate closed form of the previous version (single correct element, attempt-independent
`alpha`, `beta`) is kept in `code/sim_bound.py` with its numeric checks; the data reject both of its
assumptions.

## Joint step correctness (not a claim of the paper)

Teacher-forced: each step is graded on its own gold snapshot, with no error propagation.
The product `p^k` under-predicts the measured joint correctness (positive dependence within tasks).

### Compounding over k steps

Let `X_1..X_k` be the indicators that steps `1..k` of a task are grounded correctly and
`S_k = P(X_1 = ... = X_k = 1)`.

(a) If the `X_i` are independent with `P(X_i = 1) = p`, then `S_k = p^k`.

(b) If the `X_i` are conditionally independent given a task-level variable `theta` with
`P(X_i = 1 | theta) = theta` and `E[theta] = p`, then `S_k = E[theta^k] >= p^k`.

(c) If in (b) `theta ~ Beta(a, b)` with `p = a/(a+b)` and intra-task correlation
`icc = 1/(a+b+1)`, then `S_k = prod_{i=0}^{k-1} (a + i)/(a + b + i)
= prod_{i=0}^{k-1} (p (1 - icc) + i icc) / (1 - icc + i icc)`.

*Proof.* (a) is the product rule. (b) `S_k = E[P(all correct | theta)] = E[theta^k]` and
`x -> x^k` is convex on `[0, 1]`, so Jensen's inequality gives `E[theta^k] >= (E theta)^k`.
(c) `E[theta^k] = B(a + k, b)/B(a, b) = prod_{i<k} (a + i)/(a + b + i)`; substitute
`a = p (1 - icc)/icc` and `a + b = (1 - icc)/icc` and multiply numerator and denominator of
each factor by `icc`. QED

Combining Propositions 2 and 3: with per-step success `P_r` from (1), the independence
prediction for a `k`-step task is `P_r^k`, which by 3(b) is a lower bound whenever step
outcomes are positively dependent through a shared task-level difficulty.
