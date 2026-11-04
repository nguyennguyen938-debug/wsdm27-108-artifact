"""Re-score the complete released Phase 2A suite by reference-state AX membership.

No model calls. Run the pinned upstream lab on localhost before invoking capture.
"""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.parse import urlparse
from lxml import html as lxml_html

from axtree import AXEngine
from views import ax_view, ax_signature

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/external/semantic-escalation-bench'
OUT = ROOT / 'data/external/semantic-rescoring'
REV = '9b0d2e575bd119710c464c834eb1476ca6bdaca6'
EXEC_REV = '867723c838a119e6fd99626efe33d78fe77d0a09'
SUITE = SOURCE / 'data/phase2a/scenario-suite.json'
RESULT = ROOT / 'results/semantic_rescoring.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', '-C', str(SOURCE), *args], text=True).strip()


def check_source():
    assert git('rev-parse', 'HEAD') == REV
    # Source changes relevant to rendering/data generation invalidate this audit.
    runtime = ['apps/lab/src', 'packages/shared/src/constants.ts',
               'packages/shared/src/seed', 'packages/shared/src/rng.ts',
               'packages/shared/src/chaosParams.ts']
    assert not git('diff', '--name-only', EXEC_REV, REV, '--', *runtime)
    assert not git('diff', '--name-only', 'HEAD', '--', 'apps/lab', 'packages/shared')


def capture(base):
    assert urlparse(base).hostname in ('127.0.0.1', 'localhost')
    check_source()
    suite = json.loads(SUITE.read_text())['scenarios']
    assert len(suite) == 32 and len({s['id'] for s in suite}) == 32
    OUT.mkdir(parents=True, exist_ok=True)
    engine = AXEngine()
    rows = []
    try:
        for scenario in suite:
            cells = {}
            for variant in ('clean', 'drift'):
                context = engine.browser.new_context(viewport={'width':1280, 'height':1080})
                context.route('**/*', lambda route: route.continue_()
                              if urlparse(route.request.url).netloc == urlparse(base).netloc
                              else route.abort())
                config = {'seed':scenario['seed'], 'chaos':[], 'params':{}}
                if variant == 'drift':
                    config.update(chaos=scenario['chaos'], params=scenario['params'])
                response = context.request.post(base + '/__lab/config', data=config)
                assert response.ok, response.text()
                page = context.new_page()
                states = {}
                try:
                    for checkpoint in ('login', 'stats', 'odds'):
                        if checkpoint == 'stats':
                            response = context.request.post(base + '/login', form={
                                'username':'analyst', 'password':'scout-the-lab', 'next':'/stats'})
                            assert response.ok and urlparse(response.url).path == '/stats'
                        response = page.goto(base + '/' + checkpoint, wait_until='networkidle')
                        assert response.ok and urlparse(page.url).path == '/' + checkpoint
                        # Markers are hidden evaluation metadata, never locator inputs.
                        page.evaluate("document.querySelectorAll('*').forEach((e,i)=>e.setAttribute('data-mid',String(i)))")
                        live = ax_view(engine.ax(None, page=page))
                        html = page.content()
                        frozen = ax_view(engine.ax(html))
                        assert ax_signature(live) == ax_signature(frozen), (scenario['id'], variant, checkpoint, 'restore mismatch')
                        name = scenario['id'] + '_' + variant + '_' + checkpoint
                        with gzip.open(OUT / (name + '.html.gz'), 'wt') as f:
                            f.write(html)
                        with gzip.open(OUT / (name + '.ax.json.gz'), 'wt') as f:
                            json.dump(frozen, f)
                        states[checkpoint] = {'html_sha256':hashlib.sha256(html.encode()).hexdigest(),
                            'pointed':ax_signature(frozen), 'unpointed':ax_signature(frozen, False),
                            'nodes':len(frozen), 'live_equals_restored':True}
                finally:
                    context.close()
                cells[variant] = states
            unpointed = all(cells['clean'][k]['unpointed'] == cells['drift'][k]['unpointed'] for k in cells['clean'])
            pointed = all(cells['clean'][k]['pointed'] == cells['drift'][k]['pointed'] for k in cells['clean'])
            # The audited renderer supplies order-preserving correspondence for this
            # family. Never assert correspondence for an unevaluated transformation.
            correspondence = not scenario['chaos'] and set(scenario['params']) <= {'classDriftLevel'}
            membership = 'inside' if unpointed and pointed and correspondence else ('outside' if not unpointed else 'unresolved')
            row = {'id':scenario['id'], 'seed':scenario['seed'], 'membership':membership,
                   'class_zero_control':scenario['id'].startswith('f1-class-l0-'),
                   'order_correspondence_verified':correspondence, 'states':cells}
            rows.append(row)
            print(scenario['id'], membership, flush=True)
        (OUT / 'membership.json').write_text(json.dumps({'source_revision':REV,
            'execution_revision':EXEC_REV,'suite_sha256':sha(SUITE),'chromium':engine.version,
            'viewport':[1280,1080], 'states':['login','stats','odds'], 'rows':rows}, indent=2)+'\n')
    finally:
        engine.close()


def ranks(counts):
    return {p:1+sum(v > value for v in counts.values()) for p,value in counts.items()}


def validate_saved_states(rows):
    """Check all saved payloads and an independent DOM correspondence witness."""
    checked = 0
    for row in rows:
        dom = {}
        for variant in ('clean', 'drift'):
            dom[variant] = {}
            for state, cell in row['states'][variant].items():
                name = row['id'] + '_' + variant + '_' + state
                with gzip.open(OUT/(name+'.html.gz'), 'rt') as f:
                    html = f.read()
                assert hashlib.sha256(html.encode()).hexdigest() == cell['html_sha256']
                with gzip.open(OUT/(name+'.ax.json.gz'), 'rt') as f:
                    ax = json.load(f)
                assert ax_signature(ax) == cell['pointed']
                assert ax_signature(ax, False) == cell['unpointed']
                assert len(ax) == cell['nodes'] and cell['live_equals_restored']
                # All content elements, attributes other than the manipulated
                # class/id hooks, native control semantics and text must match.
                nodes = []
                for el in lxml_html.fromstring(html).iter():
                    if not isinstance(el.tag,str) or el.tag in ('script','style'):
                        continue
                    attrs = sorted((k,v) for k,v in el.attrib.items() if k not in ('class','id'))
                    nodes.append((el.tag, attrs, el.text, el.tail))
                dom[variant][state] = nodes
                checked += 1
        if row['membership'] == 'inside':
            assert row['order_correspondence_verified']
            assert dom['clean'] == dom['drift'], (row['id'], 'DOM correspondence mismatch')
    assert checked == 192
    return checked


def analyze():
    check_source()
    membership = json.loads((OUT / 'membership.json').read_text())
    assert membership['suite_sha256'] == sha(SUITE)
    scenarios = {s['id']:s for s in json.loads(SUITE.read_text())['scenarios']}
    rows = membership['rows']
    assert len(rows) == len(scenarios) and {r['id'] for r in rows} == set(scenarios)
    checked = validate_saved_states(rows)
    outcomes = defaultdict(list)
    sources = []
    for path in sorted((SOURCE / 'evidence/phase2a/runs').glob('*/results.json')):
        data = json.loads(path.read_text())
        policy = path.parent.name.split('-')[-1]
        assert policy in ('A','B','B2','C','D')
        assert data['environment']['gitCommit'] == EXEC_REV and not data['environment']['gitDirty']
        assert len(data['trials']) == 32
        assert {t['scenarioId'] for t in data['trials']} == set(scenarios)
        for trial in data['trials']:
            assert trial['outcome'] in ('pass','fail')
            outcomes[trial['scenarioId'], policy].append(trial['outcome'] == 'pass')
        sources.append({'path':str(path.relative_to(SOURCE)), 'sha256':sha(path)})
    assert len(sources) == 25 and len(outcomes) == 160
    assert all(len(v) == 5 and len(set(v)) == 1 for v in outcomes.values())
    counts = {}
    for name, selected in [('all',rows), ('outside',[r for r in rows if r['membership'] != 'inside']),
                           ('inside',[r for r in rows if r['membership'] == 'inside']),
                           ('all_without_zero_controls',[r for r in rows if not r['class_zero_control']])]:
        hits = {p:sum(outcomes[r['id'],p][0] for r in selected) for p in ('A','B','B2','C','D')}
        n = len(selected)
        counts[name] = {'n':n, 'hits':hits, 'accuracy':{p:v/n if n else None for p,v in hits.items()},
                        'rank':ranks(hits) if n else None}
    result = {'scope':'Full released Phase 2A suite, reference-state AX filtering; published workflow outcomes, no new agent runs',
              'source_revision':REV,'execution_revision':EXEC_REV,'suite_sha256':sha(SUITE),
              'membership_sha256':sha(OUT/'membership.json'),'chromium':membership['chromium'],
              'scenarios':32,'published_trials':800,'sweeps_per_cell':5,
              'validated_restored_states':checked,
              'membership_counts':{k:sum(r['membership']==k for r in rows) for k in ('inside','outside','unresolved')},
              'groups':counts,'sources':sources,
              'limits':['Reference checkpoints do not cover off-reference agent trajectories.',
                        'Equality of AX inputs is not equality of transition semantics or a workflow guarantee.',
                        'Version-1 public results contain accuracy records, not underlying raw extractions.',
                        'Five repeats of the same scenarios are not independent samples.']}
    RESULT.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'sources'},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['capture','analyze'])
    parser.add_argument('--base-url', default='http://127.0.0.1:45871')
    args = parser.parse_args()
    if args.mode == 'capture':
        capture(args.base_url)
    else:
        analyze()
