"""Cooperative records never grant execution authority. Synthetic data, no network."""
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from controls import activate
from engine import BASE, PIN, digest
from outcomes import bind, verify
from workflow import checkpoint, fingerprint, route


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('Expected refusal')


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory).resolve()
    base = dict(intent='fix', authority='production', target=str(root),
                impact=['production', 'data', 'bulk'])
    assert route(base)['restrictions'], 'default protected path still needs external verification'
    contract = dict(base, record_only=True)
    plan = route(contract)
    assert plan['mode'] == 'record-only' and plan['track'] == 'enhanced'
    assert not plan['restrictions'] and plan['verification_required']
    assert plan['authorization_granted'] is False
    for bad in (dict(authority='change'), dict(parallel_copy=True), dict(enforcement='mandate'),
                dict(migration_plan=None, impact=['migration', 'production'])):
        assert route(dict(contract, **bad))['restrictions'], bad
    for bad in ('true', 1, None):
        rejects(route, dict(contract, record_only=bad))
    critical = route(dict(contract, impact=['irreversible', 'production']))
    assert critical['track'] == 'critical' and critical['verification_required']
    assert route(dict(contract, independent_required=True))['verification_required']
    assert route(dict(contract, intent='audit', authority='read'))['mode'] == 'read-only'
    def cli_route(payload):
        return subprocess.run([sys.executable, '-B', str(BASE / 'harness.py'),
                               '--root', str(root), 'route'], input=json.dumps(payload),
                              text=True, capture_output=True, timeout=15)
    routed = cli_route(contract)
    assert routed.returncode == 0 and json.loads(routed.stdout)['mode'] == 'record-only'
    wrong_target = cli_route(dict(contract, target=str(root / 'other')))
    assert wrong_target.returncode == 2
    assert 'Primary target mismatch' in json.loads(wrong_target.stdout)['restrictions']

    (root / 'result.json').write_text('{"value":0}')
    (root / 'order.md').write_text('The authorized output contains value 1.')
    (root / 'outcome.json').write_text(json.dumps(dict(
        kind='artifact', id='result', goal='Keep the requested result', authority='order.md',
        targets=['result.json'], file='result.json', equals={'value': 1})))
    contract['outcomes'] = bind(root, ['outcome.json'])
    contract['assignments'] = [dict(id='writer', role='implementer', writes=['result.json'])]
    files = ['result.json']
    db = sqlite3.connect(':memory:')
    record = dict(task='record', contract=contract, independent=False, policy=PIN,
                  checks={}, changes={'result.json': 'modify'})
    evidence = {}

    def gate(stage):
        revision = fingerprint(root, files)
        record['revision'] = revision
        proof = root / (stage + '.txt')
        proof.write_text('Synthetic observation ' + stage + revision)
        checks = [stage + str(n) for n in range(1, 7)]
        for name in checks:
            record['checks'][name] = dict(status='PASS', ref=stage)
        evidence[stage] = dict(task='record', stage=stage, revision=revision, policy=PIN,
                               source=proof.name, sha256=digest(proof.read_bytes()),
                               observed=True, result='PASS', covers=checks)
        errors = checkpoint(db, root, files, record, evidence, stage, [])
        if errors:
            db.rollback()
        return errors

    assert gate('B'), 'record-only must not backfill a missing A'
    assert not gate('A')
    assert activate(db, root, dict(task='record', session='S', host='codex',
                                  contract=contract, changes=record['changes'])) == 'HOLD'
    record['independent'] = True
    assert gate('B'), 'local declarations cannot certify independence'
    record['independent'] = False
    (root / 'result.json').write_text('{"value":1}')
    assert gate('CLOSE'), 'B remains mandatory'
    assert not gate('B')
    assert gate('CLOSE'), 'an actual outcome observation remains mandatory'
    observed = verify(db, root, dict(task='record', contract=contract, files=files))
    assert not observed['findings'] and observed['clearance'] is False
    saved = record['contract']
    record['contract'] = dict(contract, record_only=False)
    assert gate('CLOSE'), 'record-only receipts cannot become protected clearance'
    record['contract'] = saved
    assert not gate('CLOSE')
    db.close()

print('PASS cooperative records preserve risk, authority, outcomes, phase ordering and protected execution holds')
