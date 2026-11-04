"""Recheck the twelve composed inside-frontier cases from local measured views.

Only aggregate counts and a digest of all input files are written. No page text,
identifiers, candidates or per-instance records are exported.
"""
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = sorted((ROOT / 'data/m2w_views').glob('*.json.gz'))
    assert len(paths) == 546
    digest = hashlib.sha256()
    inside = []
    for path in paths:
        raw = path.read_bytes()
        digest.update(path.name.encode() + b'\0' + hashlib.sha256(raw).digest())
        row = json.loads(gzip.decompress(raw))
        base, composed = row['variants']['BASE'], row['variants']['ALL']
        if base['ax_sig_nomark'] == composed['ax_sig_nomark']:
            inside.append(row)
    assert len(inside) == 12
    counts = Counter()
    for row in inside:
        base, composed = row['variants']['BASE'], row['variants']['ALL']
        assert base['ax_sig'] == composed['ax_sig']
        assert base['n_ax'] == composed['n_ax'] == 3
        assert base['ax'] == composed['ax'] and len(base['ax']) == 1
        candidate = base['ax'][0]
        assert candidate['role'] == 'link' and candidate['name'] == 'Skip to content'
        assert not candidate['hit']
        counts.update(k for k, applied in composed['applied'].items() if applied)
    assert counts == {'ATTR': 12, 'WRAP': 12, 'REORDER': 12, 'RELABEL': 10}
    result = {
        'source': 'local measured Mind2Web views; no new model calls',
        'input_files': len(paths), 'input_inventory_sha256': digest.hexdigest(),
        'composed_inside': len(inside),
        'tasks': len({r['sid'].rsplit('_', 1)[0] for r in inside}),
        'pointed_and_unpointed_signatures_equal': 12,
        'baseline_and_composed_ax_node_count': 3,
        'identical_single_skip_navigation_candidate': 12,
        'gold_exposed_as_candidate': 0,
        'composed_operator_applied_counts': {k: counts[k] for k in ['ATTR', 'WRAP', 'RELABEL', 'REORDER', 'NAVMOVE']},
        'interpretation': 'AX representation-coverage edge cases; invariance does not establish successful grounding',
    }
    (ROOT/'results/composed_frontier_audit.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
