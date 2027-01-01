"""One project shared by three hosts upgrades from v7 or v8. Run: python -B tests/hosts.py PRIOR_ZIP"""
import json,os,sys,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from install import install,BASE,digest,ENTRY,BLOCK
with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(sys.argv[1]) as z:
    os.environ['HOME']=os.environ['USERPROFILE']=d
    root=Path(d).resolve()/'project';root.mkdir()
    version=8 if '<!-- owner-governance-runtime-v8 -->' in z.read('install.py').decode() else 7
    meta=json.loads((BASE/f'assets/v{version}.json').read_bytes())
    hosts=('claude','codex','gemini')
    def put(name,data):
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    for name,h in meta['hashes'].items():
        data=z.read(name);assert digest(data)==h,name
        for target in (('.claude/'+name,'.agents/'+name) if name.startswith('skills/') else ('Governance/'+name,)):put(target,data)
    put('Governance/binding.json',(json.dumps(dict(root=digest(str(root).encode()),files={k:v for k,v in meta['hashes'].items() if not k.startswith('skills/')}),sort_keys=True,indent=2)+'\n').encode())
    for h in hosts:put(ENTRY[h],b'owner rules\n\n'+meta['block'].encode())
    try:install(root,'codex')
    except ValueError:pass
    else:raise AssertionError('Prior version replaced without --upgrade')
    for h in hosts:
        install(root,h,apply=True,upgrade=True)
        text=(root/ENTRY[h]).read_text(encoding='utf8')
        assert BLOCK in text and meta['block'] not in text and text.startswith('owner rules')
    for h in hosts:assert not install(root,h)['changed']
    put('GEMINI.md',b'owner rules\n\n'+meta['block'].encode());put('Governance/engine.py',b'edited')
    try:install(root,'gemini',apply=True,upgrade=True)
    except ValueError:pass
    else:raise AssertionError('foreign edit overwritten')
print('PASS three hosts upgrade from v'+str(version)+', repeat without change, and a foreign edit is kept')
