"""Use published v2 assets as fixture data. No legacy code is executed."""
import sys,json,zipfile,tempfile,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from install import install,BASE,digest
import recovery
with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(sys.argv[1]) as z:
    os.environ['HOME']=os.environ['USERPROFILE']=d
    root=Path(d)/'project'
    root.mkdir()
    meta=json.loads((BASE/('assets/v7.json' if 'reality.py' in z.namelist() else 'assets/v6.json' if 'docs/Enforcement.md' in z.namelist() else 'assets/v5.json' if 'outcomes.py' in z.namelist() else 'assets/v4.json' if 'operations.py' in z.namelist() else 'assets/v3.json' if 'controls.py' in z.namelist() else 'assets/v2.json')).read_bytes())
    files={}
    for name,h in meta['hashes'].items():
        data=z.read(name)
        assert digest(data)==h,name
        files['.agents/'+name if name.startswith('skills/') else 'Governance/'+name]=data
    assert meta['block'].splitlines()[2] in z.read('install.py').decode()
    binding=dict(root=digest(str(root).encode()),files={n[11:]:digest(v) for n,v in files.items() if n.startswith('Governance/')})
    files['Governance/binding.json']=(json.dumps(binding,sort_keys=True,indent=2)+'\n').encode()
    files['AGENTS.md']=b'owner instructions\n\n'+meta['block'].encode()
    for name,data in files.items():
        p=root/name
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(data)
    def snapshot():return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
    args=dict(directory=root,host='codex',upgrade=True)
    assert install(**args)['changed'] and snapshot()==files
    original=recovery.replace
    def broken(path,old,new):
        if path.name=='binding.json' and old==files['Governance/binding.json']:raise OSError('interrupted')
        original(path,old,new)
    recovery.replace=broken
    try:install(**args,apply=True)
    except OSError:pass
    finally:recovery.replace=original
    assert snapshot()==files
    tx=install(**args,apply=True)['recovery_id']
    assert not install(**args)['changed']
    assert (root/'AGENTS.md').read_text().startswith('owner instructions')
    recovery.recover(root,tx,True)
    assert snapshot()==files
    (root/'Governance/engine.py').write_text('edited')
    before=snapshot()
    try:install(**args,apply=True)
    except ValueError:pass
    else:raise AssertionError('conflict ignored')
    assert before==snapshot()
    print('PASS legacy fixture, interruption, upgrade, idempotency, rollback and preserved conflict')
