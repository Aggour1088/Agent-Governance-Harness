"""Run all offline release checks in one invocation with an isolated user home."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import knowledge
from engine import BASE, policy


def main():
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
        raise SystemExit('Assertions must be enabled')
    policy(BASE / 'assets/POLICY.md')
    manifest = knowledge.index()
    if len(manifest) != 127:
        raise SystemExit('Unexpected reference count')
    for path in manifest:
        knowledge.read(path, manifest)
    skills = json.loads((BASE / 'assets/procedures.json').read_bytes())
    if {s['id'] for s in skills} != set(range(1, 25)):
        raise SystemExit('Invalid procedure set')
    print('PASS policy v22, 127 reference fingerprints, 24 procedures', flush=True)
    with tempfile.TemporaryDirectory() as home:
        home = str(Path(home).resolve())
        env = dict(os.environ, HOME=home, USERPROFILE=home, TEMP=home, TMP=home)
        env.pop('AGH_TRUST_ROSTER', None)
        suites=['verify','v3','v4','outcome_cases','recording','live','test_orchestrator']
        if os.name=='posix':suites.append('v6')
        for suite in suites:
            subprocess.run([sys.executable, '-B', f'tests/{suite}.py'],
                           cwd=BASE, env=env, check=True, timeout=180)


if __name__ == '__main__':
    main()
