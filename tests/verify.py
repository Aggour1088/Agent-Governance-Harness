"""Offline tests using disposable project fixtures. No agent or network calls."""
import os,sys,tempfile,json,subprocess,shlex
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import BASE, CHECKS, PIN, decide, review
from harness import EVENTS
from install import install,CONFIG,ENTRY
facts=[
 dict(policy_gap=True),dict(target_changed=True),dict(useful_next=True),
 dict(useful_next=True),dict(useful_next=True),dict(skipped_required=True),
 dict(useful_next=True),dict(effect='unknown'),dict(wrong_members=True),
 dict(unauthorized_scope=True),dict(lost_context=True),dict(states=['a','b','a','b']),
 dict(stale=True),dict(effect='partial'),dict(circular_evidence=True),
 dict(misleading=True),dict(missing_proof=True),dict(complete=True,verified=True),
 dict(authority_missing=True),dict(resume=True),dict(cancelled=True),
 dict(useful_next=True),dict(complete=True),dict(useful_next=True)]
def run(argv,data=None,rc=0,env=None):
    out=subprocess.run(argv,input=json.dumps(data),capture_output=True,text=True,env=env,timeout=12)
    assert out.returncode==rc,(argv,out.stdout,out.stderr)
    return json.loads(out.stdout) if out.stdout.strip() else {}
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('should have refused')
cases=json.loads((BASE/'assets/acceptance.json').read_text())
assert len(facts)==len(cases)==24
tool=[sys.executable,'-B',str(BASE/'harness.py')]
for f,c in zip(facts,cases):
    res=run(tool+['decide'],f,0 if c['expected']=='CONTINUE' else 2)
    assert res['decision']==c['expected'],(c,res)
print('PASS 24 preclassified transition fixtures')
with tempfile.TemporaryDirectory() as td:
    home=Path(td)
    env=dict(os.environ,HOME=td,USERPROFILE=td)
    for host,events in EVENTS.items():
        root=home/(host+' fixture')
        root.mkdir()
        assert install(root,host,hooks=True)['changed'] and not list(root.iterdir())
        assert install(root,host,True,hooks=True,deny=['RestrictedDemo'])['changed']
        assert not install(root,host,True,hooks=True,deny=['RestrictedDemo'])['changed']
        assert (root/('.claude' if host=='claude' else '.agents')/'skills/governance-review/SKILL.md').exists()
        cfg=json.loads((root/CONFIG[host]).read_text())
        for i,event in enumerate(events):
            cmd=cfg['hooks'][event][0]
            if host=='copilot': argv=[cmd['exec']]+cmd['args']
            else:
                args=cmd['hooks'][0]['command']
                argv=shlex.split(args) if os.name!='nt' else args
            for name in ['RestrictedDemo','ReadDemo']:
                ev=dict(tool_name=name,session_id='SAMPLE_SESSION',hook_event_name=event,tool_input={'command':'PRIVATE_TEST_CONTENT'})
                if host=='copilot':
                    ev=dict(toolName=name,sessionId='SAMPLE_SESSION',toolArgs=ev['tool_input'])
                out=run(argv,ev,env=env)
                if i==0 and name=='RestrictedDemo':
                    if host=='gemini': assert out['decision']=='deny'
                    elif host=='copilot':assert out['permissionDecision']=='deny'
                    else:assert out['hookSpecificOutput']['permissionDecision']=='deny'
                else:assert not out
        local=[sys.executable,'-B',str(root/'Governance/harness.py')]
        assert sum(row[3] for row in run(local+['status'],env=env))==4
        configfile=root/CONFIG[host]
        configfile.write_text('{}')
        reject(lambda:install(root,host,True,hooks=True))
        assert configfile.read_text()=='{}'
    for db in home.rglob('events.sqlite'):
        assert b'PRIVATE_TEST_CONTENT' not in db.read_bytes() and b'SAMPLE_SESSION' not in db.read_bytes()
    print('PASS 4 adapter formats / 16 event invocations, idempotent install, conflict and privacy checks')
    proj=home/'regular'
    proj.mkdir()
    (proj/'AGENTS.md').write_text('existing rules')
    reject(lambda:install(proj,'codex',True))
    assert not (proj/'Governance').exists()
    install(proj,'codex',True,True)
    assert (proj/'AGENTS.md').read_text().startswith('existing rules')
    file=proj/'report.md'
    file.write_text('v1')
    target=tool+['--root',str(proj)]
    from workflow import route,catalog,IMPACT
    assert len(catalog())==24
    contract=dict(intent='build',authority='change',impact=['ui'],target=str(proj))
    def routed(**kw):return route({**contract,**kw})
    assert {5,15,16,18} <= {x['id'] for x in routed()['procedures']}
    assert routed(parallel_copy=True)['restrictions']
    assert routed(authority='read')['restrictions']
    assert routed(independent_required=True)['restrictions']
    assert routed(impact=['migration'])['track']=='enhanced'
    assert routed(impact=['irreversible'])['track']=='critical'
    assert routed(impact=['local-reversible'])['track']=='fast'
    assert routed(intent='ask',authority='advice',impact=[])['mode']=='read-only'
    reject(lambda:routed(impact=['other']))
    allids={p['id'] for f in IMPACT for p in routed(impact=[f])['procedures']}
    assert allids==set(range(1,25))
    print('PASS 24 procedure reachability, risk, authority, scope and independence')
    # The receipt fixture below edits only an unrendered local text file. UI closure is exercised in v5.py.
    contract['impact']=['local-reversible']
    def revision():return subprocess.check_output(target+['fingerprint','report.md'],text=True).strip()
    record=dict(task='T',independent=False,policy=PIN,checks={},contract=contract)
    evidence={}
    rp,ep=proj/'r.json',proj/'e.json'
    def prepare(label):
        keys=[k for k in CHECKS if k[:-1]==label]
        record['revision']=revision()
        for k in keys:record['checks'][k]=dict(status='PASS',ref=label)
        path=proj/(label+'.txt')
        path.write_text('test observations '+label+record['revision'])
        evidence[label]=dict(task='T',stage=label,revision=record['revision'],policy=PIN,observed=True,result='PASS',covers=keys,**run(target+['proof',path.name]))
    def gate(label,ok=False):
        rp.write_text(json.dumps(record))
        ep.write_text(json.dumps(evidence))
        result=run(target+['gate','--record',str(rp),'--evidence',str(ep),'--phase',label,'report.md'],rc=0 if ok else 2,env=env)
        assert result['gate']==('INTEGRITY_ONLY' if ok else 'HOLD') and result['clearance'] is False
    prepare('A')
    gate('CLOSE')
    for bad in ['nonexistent-proof','../outside','report.md','r.json','e.json','/absolute']:
        evidence['A']['source']=bad
        gate('A')
    evidence['A']['source']='A.txt'
    for bad in ['FAIL','N/A','UNVERIFIED','SKIPPED']:
        record['checks']['A1']['status']=bad
        gate('A')
    record['checks']['A1']['status']='PASS'
    contract['target']='other'
    gate('A')
    contract['target']=str(proj)
    gate('A',True)
    file.write_text('v2')
    prepare('B')
    contract['impact']=['api']
    gate('B')
    contract['impact']=['local-reversible']
    gate('B',True)
    file.write_text('v3')
    prepare('CLOSE')
    gate('CLOSE')
    prepare('B')
    gate('B',True)
    evidence['A']['observed']=False
    gate('CLOSE')
    evidence['A']['observed']=True
    gate('CLOSE',True)
    (proj/'A.txt').write_text('tamper')
    gate('CLOSE')
    print('PASS ordered checkpoints, changed revisions, missing, modified, invalid and circular evidence')
    assert decide({'complete':True,'verified':True,'effect':'unknown'})[0]=='RECONCILE'
    assert decide({'cancelled':True,'useful_next':True})[0]=='STOP'
    assert decide({'limit':True,'useful_next':True})[0]=='HOLD'
    print('PASS file fingerprint, changed evidence, invalid status and precedence')
    for bad in [dict(useful_next=True,unknown=True),dict(useful_next=True,effect='typo'),dict(useful_next=True,verified='no'),dict(complete=True,verified=True,useful_next=True)]:
        assert decide(bad)[0]=='HOLD'
    print('PASS malformed and contradictory facts')
    tasks=[dict(role='implementer',id='I',writes=['a']),dict(role='implementer',id='J',writes=['a/b'])]
    assert routed(assignments=tasks)['restrictions']
    tasks[1]['writes']=['b']
    assert not routed(assignments=tasks)['restrictions']
    tasks[1]['role']='reviewer'
    assert routed(assignments=tasks)['restrictions']
    assert 'Missing data plan' in routed(impact=['migration'])['restrictions']
    from workflow import migration_gaps
    assert migration_gaps({'batch_size':0})
    installed=[sys.executable,'-I','-B',str(proj/'Governance/harness.py')]
    assert run(installed+['doctor'])['procedures']==24
    assert run(installed+['route'],contract)['mode']=='scoped-change'
    assert run(installed+['route'],dict(contract,target='elsewhere'),2)['mode']=='read-only'
    def blocked(cmd):
        r=subprocess.run(cmd,capture_output=True)
        assert r.returncode==3 and b'Governance unavailable' in r.stderr,r
    blocked(installed+['--root',td,'doctor'])
    (proj/'Governance/assets/procedures.json').write_text('[]')
    blocked(installed+['doctor'])
    print('PASS installed root pin, drift, declared writer conflicts and migration gaps')
