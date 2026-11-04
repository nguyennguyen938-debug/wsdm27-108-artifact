"""Paired scenario bootstrap of the released policy re-scoring (no agent calls).

Each draw samples 32 scenarios, with all five policies paired. The inside mask
is applied within that same draw, so before/after contrasts retain covariance.
Five identical trial repeats are collapsed, never counted as independent units.
Intervals describe scenario resampling in this small designed suite, not web-wide
sampling uncertainty or independent stochastic reruns of agents.
"""
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ['A', 'B', 'B2', 'C', 'D']
SEED, N_BOOT = 20261011, 20000


def competition_ranks(values):
    return 1 + (values[..., None, :] > values[..., :, None]).sum(axis=-1)


def interval(values):
    return np.quantile(values, [.025, .975]).tolist()


def paired_means(values, retained, samples):
    """Apply the retained-scenario mask within each shared bootstrap draw.

    A draw with no retained scenarios has undefined post-filter accuracy and is
    excluded from both arrays. Multiplicity of a sampled scenario is preserved.
    """
    mask = retained[samples]
    valid = mask.sum(1) > 0
    selected = values[samples[valid]]
    before = selected.mean(1)
    after = (selected * mask[valid, :, None]).sum(1) / mask[valid].sum(1)[:, None]
    return before, after, valid


def main():
    source = ROOT/'data/external/semantic-escalation-bench'
    membership = ROOT/'data/external/semantic-rescoring/membership.json'
    original = json.loads((ROOT/'results/semantic_rescoring.json').read_text())
    assert hashlib.sha256(membership.read_bytes()).hexdigest() == original['membership_sha256']
    rows = json.loads(membership.read_text())['rows']
    ids = [r['id'] for r in rows]
    assert len(ids) == len(set(ids)) == 32
    outcomes = {(sid,p): [] for sid in ids for p in POLICIES}
    for provenance in original['sources']:
        path = source/provenance['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == provenance['sha256']
        p = path.parent.name.split('-')[-1]
        for trial in json.loads(path.read_text())['trials']:
            outcomes[trial['scenarioId'],p].append(int(trial['outcome']=='pass'))
    assert all(len(v)==5 and len(set(v))==1 for v in outcomes.values())
    values = np.array([[outcomes[sid,p][0] for p in POLICIES] for sid in ids])
    retained = np.array([r['membership']=='outside' for r in rows])
    assert retained.sum()==22 and all(r['membership'] in ['inside','outside'] for r in rows)
    before, after = values.mean(0), values[retained].mean(0)
    assert np.array_equal(values.sum(0), [original['groups']['all']['hits'][p] for p in POLICIES])
    assert np.array_equal(values[retained].sum(0), [original['groups']['outside']['hits'][p] for p in POLICIES])
    sample = np.random.default_rng(SEED).integers(0,32,(N_BOOT,32))
    boot_before, boot_after, valid = paired_means(values, retained, sample)
    rb, ra = competition_ranks(boot_before), competition_ranks(boot_after)
    point_rb, point_ra = competition_ranks(before), competition_ranks(after)
    out = {'seed':SEED,'bootstrap_draws':N_BOOT,'valid_draws':int(valid.sum()),
           'unit':'scenario; policies and before/after masks paired within resample',
           'interval':'95% percentile; exploratory, no multiplicity adjustment',
           'scope':'conditional on this designed suite and reference-state partition, not web-wide representativeness',
           'source_membership_sha256':original['membership_sha256'], 'policies':{}, 'pairs':{}}
    for i,p in enumerate(POLICIES):
        out['policies'][p] = {'before':float(before[i]),'before_ci':interval(boot_before[:,i]),
            'after':float(after[i]),'after_ci':interval(boot_after[:,i]),
            'accuracy_shift':float(after[i]-before[i]),'accuracy_shift_ci':interval(boot_after[:,i]-boot_before[:,i]),
            'rank_before':int(point_rb[i]),'rank_after':int(point_ra[i]),
            'rank_change_ci':interval(ra[:,i]-rb[:,i]),
            'bootstrap_fraction_rank_improves':float(np.mean(ra[:,i]<rb[:,i]))}
    for i,j in itertools.combinations(range(len(POLICIES)),2):
        x,y = boot_before[:,i]-boot_before[:,j], boot_after[:,i]-boot_after[:,j]
        out['pairs'][f'{POLICIES[i]}-{POLICIES[j]}'] = {
            'before_gap':float(before[i]-before[j]),'before_gap_ci':interval(x),
            'after_gap':float(after[i]-after[j]),'after_gap_ci':interval(y),
            'gap_shift':float((after[i]-after[j])-(before[i]-before[j])), 'gap_shift_ci':interval(y-x)}
    (ROOT/'results/semantic_uncertainty.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main()
