"""Numeric checks of the repair accounting identity, the constant-rate closed form and the k-step product (see PROOFS.md). Writes results/sim_bound.json."""
import json, os, random
import numpy as np

def P_exact(c, alpha, beta):
    """Eq. (1): c = [c_0..c_r]."""
    r = len(c) - 1; W = 1.0; P = 0.0
    for j in range(r):
        P += W * c[j] * (1 - alpha); W *= (1 - c[j]) * (1 - beta)
    return P + W * c[r]

def P_closed(eps, alpha, beta, r):
    rho = eps * (1 - beta)
    return (1 - eps) * ((1 - alpha) * (1 - rho ** r) / (1 - rho) + rho ** r)

def fail_closed_alpha0(eps, beta, r):
    rho = eps * (1 - beta)
    return eps * beta * (1 - rho ** r) / (1 - rho) + eps * rho ** r

def simulate(c, alpha, beta, n, rng):
    ok = 0
    r = len(c) - 1
    for _ in range(n):
        for j in range(r + 1):
            correct = rng.random() < c[j]
            if j == r: ok += correct; break
            accept = (rng.random() >= alpha) if correct else (rng.random() < beta)
            if accept: ok += correct; break
            if correct: break            # correct element rejected and excluded: step lost (U)
    return ok / n

def P_general(c, al, be):
    """Eq. (1) of the general form: attempt-indexed rates, c_j conditional on all earlier proposals rejected."""
    R, P = 1.0, 0.0; r = len(c) - 1
    for j in range(r):
        P += R * c[j] * (1 - al[j]); R *= c[j] * al[j] + (1 - c[j]) * (1 - be[j])
    return P + R * c[r]

def simulate_lists(n, r, rng):
    """Concrete process: 15 candidates with noisy scores, 1-3 correct elements, proposals in score
    order, verifier with attempt-dependent error. Rates are estimated on one half, Eq. (1) is
    evaluated with them and compared with the measured success on the other half."""
    logs = []
    for _ in range(n):
        k = rng.choice([1, 1, 1, 2, 3])
        cands = [(rng.gauss(1.0 if i < k else 0.0, 1.0), i < k) for i in range(15)]
        cands.sort(key=lambda x: -x[0])
        att = []
        for j in range(r + 1):
            correct = cands[j][1]
            a_j, b_j = 0.3 + 0.15 * j, max(0.35 - 0.1 * j, 0.02)
            accept = (rng.random() >= a_j) if correct else (rng.random() < b_j)
            att.append((correct, accept))
        logs.append(att)
    half = n // 2
    tr, te = logs[:half], logs[half:]
    c = [[0, 0] for _ in range(r + 1)]; al = [[0, 0] for _ in range(r + 1)]; be = [[0, 0] for _ in range(r + 1)]
    for att in tr:
        for j, (corr, acc) in enumerate(att):
            c[j][0] += corr; c[j][1] += 1
            if corr: al[j][0] += (not acc); al[j][1] += 1
            else: be[j][0] += acc; be[j][1] += 1
            if acc: break
    f = lambda v: [x[0] / x[1] if x[1] else 0.0 for x in v]
    pred = P_general(f(c), f(al), f(be))
    def commit(att):
        for corr, acc in att[:r]:
            if acc: return corr
        return att[r][0]
    meas = sum(commit(a) for a in te) / len(te)
    return pred, meas

def main():
    rng = random.Random(0); out = {"mc": [], "grid_max_abs_diff_eq2_vs_eq1": 0.0, "grid_max_abs_diff_eq3": 0.0, "bound3_violations": 0}
    for _ in range(40):
        r = rng.choice([1, 2, 3]); c = [rng.uniform(0.2, 0.95) for _ in range(r + 1)]
        a, b = rng.uniform(0, 0.4), rng.uniform(0, 0.6)
        n = 200000
        sim = simulate(c, a, b, n, rng); ex = P_exact(c, a, b)
        out["mc"].append({"r": r, "exact": ex, "sim": sim, "z": (sim - ex) / max((ex * (1 - ex) / n) ** 0.5, 1e-12)})
    for eps in np.linspace(0.02, 0.9, 23):
        for beta in np.linspace(0, 0.9, 10):
            for r in (1, 2, 3, 5):
                for alpha in (0.0, 0.1, 0.3):
                    d = abs(P_closed(eps, alpha, beta, r) - P_exact([1 - eps] * (r + 1), alpha, beta))
                    out["grid_max_abs_diff_eq2_vs_eq1"] = max(out["grid_max_abs_diff_eq2_vs_eq1"], float(d))
                f = fail_closed_alpha0(eps, beta, r)
                out["grid_max_abs_diff_eq3"] = max(out["grid_max_abs_diff_eq3"], float(abs(f - (1 - P_closed(eps, 0.0, beta, r)))))
                if f > eps * beta / (1 - eps) + eps ** (r + 1) + 1e-12: out["bound3_violations"] += 1
    out["mc_max_abs_z"] = max(abs(m["z"]) for m in out["mc"])
    # k-step product: beta mixture and Jensen
    g = np.random.default_rng(0); p3 = []
    for p, icc in ((0.5, 0.2), (0.7, 0.4), (0.3, 0.1)):
        a = p * (1 - icc) / icc; b = (1 - p) * (1 - icc) / icc
        th = g.beta(a, b, size=400000)
        for k in (1, 2, 4, 6):
            x = (g.random((th.size, k)) < th[:, None]).all(1).mean()
            cf = float(np.prod([(p * (1 - icc) + i * icc) / (1 - icc + i * icc) for i in range(k)]))
            p3.append({"p": p, "icc": icc, "k": k, "sim": float(x), "closed": cf, "indep": p ** k})
    out["prop3"] = p3
    out["prop3_max_abs_diff"] = max(abs(r["sim"] - r["closed"]) for r in p3)
    out["prop3_jensen_ok"] = all(r["closed"] >= r["indep"] - 1e-12 for r in p3)
    gen = []
    for r in (1, 2, 3):
        pr, me = simulate_lists(200000, r, rng)
        gen.append({"r": r, "predicted": pr, "measured": me})
    out["general_form_mc"] = gen
    out["general_form_max_abs_diff"] = max(abs(g["predicted"] - g["measured"]) for g in gen)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "..", "results", "sim_bound.json"), "w"), indent=1)
    print({k: v for k, v in out.items() if k not in ("mc", "prop3", "general_form_mc")})

if __name__ == "__main__":
    main()
