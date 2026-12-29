"""Acceptance cases on local disposable fixtures. Never uses live secrets."""
import tempfile,time,os,sys,json,subprocess,sqlite3,base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from harness import db,BASE
from workflow import checkpoint,fingerprint,PIN,digest
from operations import budget,notes,context
from attestation import statement,verify,ROLES
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def rejects(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError('Expected refusal')

def cli(args,payload=None,rc=0):
    r=subprocess.run([sys.executable,'-B',*map(str,args)],input=json.dumps(payload),text=True,capture_output=True)
    assert r.returncode==rc,(r.stderr,r.stdout[:120])
    return json.loads(r.stdout)

with tempfile.TemporaryDirectory() as td:
    os.environ['HOME']=os.environ['USERPROFILE']=td
    root=Path(td)/'primary'
    root.mkdir()
    args=[BASE/'install.py',root,'--host','codex','--hooks','--guard','SingleFile']
    assert cli(args)['changed'] and not list(root.iterdir())
    tx=cli(args+['--apply'])['recovery_id']
    assert '--guard' in (root/'.codex/hooks.json').read_text()
    runner=root/'Governance/harness.py'
    assert cli([runner,'doctor'])['procedures']==24
    ctx={'contract':{'intent':'audit','authority':'read','impact':['ui']},'phase':'B'}
    assert cli([runner,'context'],ctx)['untrusted_context']
    assert cli([runner,'memory'],{'op':'list'})==[]
    assert cli([runner,'hook','codex','before','--guard','SingleFile'],dict(tool_name='SingleFile',session_id='s',tool_use_id='1'))['hookSpecificOutput']['permissionDecision']=='deny'
    assert cli(args+['--rollback',tx,'--apply'])['restored']
    assert not runner.exists()
    print('PASS actual CLI guard and rollback')
    # A v3 installation represented only by file hashes is not enough for the installer.
    c=db(root)
    conf=dict(budget='t',op='open',model='fixture',tokens=100,micro_usd=500,input_rate=1000000,output_rate=5000000,deadline=int(time.time())+200)
    budget(c,conf)
    req=dict(budget='t',op='reserve',request='q',model='fixture',input=50,output=40)
    assert budget(c,req)['micro_usd']==250
    c.close()
    c=db(root)
    rejects(budget,c,req)
    d=db(root)
    rejects(budget,d,dict(req,request='q2'))
    assert budget(c,dict(req,op='settle',input=30,output=10))['micro_usd']==80
    rejects(budget,c,dict(req,op='settle'))
    rejects(budget,c,dict(conf,tokens=101))
    budget(c,dict(req,request='q2',input=10,output=10))
    assert budget(c,dict(req,request='q2',op='settle',input=70,output=60))['status']=='HOLD'
    rejects(budget,c,dict(conf,op='reserve',request='q3',input=1,output=0))
    print('PASS durable reservations, duplicate and overflow accounting')
    source=root/'rules.txt'
    source.write_text('fixture')
    contract=dict(intent='fix',target=str(root),authority='change',impact=['ui'])
    info=dict(op='save',source='rules.txt',tags=['ui'],id='role',note='Review displayed roles',days=5)
    notes(c,root,info)
    assert len(notes(d,root,dict(op='list')))==1
    x=dict(contract=contract,phase='B',bytes=0)
    assert 'role' in context(d,root,x)['deferred']
    assert len(context(c,root,dict(x,bytes=5000))['untrusted_context'])==2
    assert not context(c,root,dict(x,contract=dict(intent='ask',impact=[],authority='advice')))['deferred']
    source.write_text('changed')
    assert not notes(c,root,dict(op='list'))
    rejects(notes,c,root,info)
    notes(c,root,dict(info,replaces=1))
    notes(c,root,dict(op='forget',id='role'))
    assert not notes(c,root,dict(op='list'))
    bad=dict(expected=['a'],actual=['b'])
    good=dict(expected=['a'],actual=['a'])
    rule=dict(info,op='propose',id='membership',bad=bad,good=bad,reject='DIFFER',accept='MATCH',kind='members')
    notes(c,root,rule)
    approve=dict(id='membership',version=1,op='promote')
    rejects(notes,c,root,approve)
    notes(c,root,dict(rule,good=good,replaces=1))
    notes(c,root,dict(approve,version=2))
    assert context(c,root,dict(x,observations={'members':bad}))['plan']['restrictions']
    assert not context(c,root,dict(x,observations={'members':good}))['plan']['restrictions']
    assert context(c,root,dict(x,phase='CLOSE'))['plan']['restrictions']
    notes(c,root,dict(approve,op='disable',version=3))
    assert not context(c,root,x)['checks']
    print('PASS context relevance, versioning, stale input, forget, regression pair, promotion and disable')
    from outcomes import bind,verify as observe
    contract['impact']=['behavior']
    source.write_text('{"value":42}')
    (root/'expected.md').write_text('Return 42')
    (root/'artifact.json').write_text(json.dumps(dict(id='answer',kind='artifact',file='rules.txt',
        keys=['value'],equals=42,authority='expected.md',goal='Return the agreed value')))
    contract['outcomes']=bind(root,['artifact.json'])
    rev=fingerprint(root,['rules.txt'])
    r=dict(task='proof',checks={},independent=False,contract=contract,policy=PIN,revision=rev)
    proofs={}
    for stage in ['A','B','CLOSE']:
        f=root/(stage+'.txt')
        f.write_text('observed sample '+stage)
        keys=[stage+str(i) for i in range(1,7)]
        for k in keys:r['checks'][k]=dict(status='PASS',ref=stage)
        proofs[stage]=dict(task='proof',stage=stage,policy=PIN,revision=rev,source=f.name,sha256=digest(f.read_bytes()),observed=True,result='PASS',covers=keys)
        if stage=='CLOSE':
            assert checkpoint(c,root,['rules.txt'],r,proofs,stage,[])
            assert not observe(c,root,dict(task='proof',files=['rules.txt'],contract=contract))['findings']
            notes(c,root,dict(rule,id='rule2',good=good,tags=['behavior']))
            notes(c,root,dict(approve,id='rule2'))
            assert checkpoint(c,root,['rules.txt'],r,proofs,stage,[])
            r['observations']={'members':bad}
            assert checkpoint(c,root,['rules.txt'],r,proofs,stage,[])
            r['observations']={'members':good}
        assert not checkpoint(c,root,['rules.txt'],r,proofs,stage,[])
    request=dict(task='proof',files=['rules.txt'],evidence=[e['source'] for e in proofs.values()]+['expected.md','artifact.json'],claims={})
    roster=Path(td)/'trusted.json'
    os.environ['AGH_TRUST_ROSTER']=str(roster)
    keys={r:Ed25519PrivateKey.generate() for r in ROLES}
    def sign(expiry=120):
        data=statement(c,root,request)
        now=int(time.time())
        trust={}
        for role,key in keys.items():
            item=dict(principal=role,issued=now-2,expires=now+expiry)
            msg=json.dumps(dict(item,role=role,result='PASS',statement=data),sort_keys=True,separators=(',',':')).encode()
            trust[role]=dict(role=role,public_key=base64.b64encode(key.public_key().public_bytes_raw()).decode())
            request['claims'][role]=dict(item,signature=base64.b64encode(key.sign(msg)).decode())
        roster.write_text(json.dumps(trust))
    rejects(statement,c,root,dict(request,evidence=['B.txt']))
    sign()
    assert verify(c,root,request)['status']=='DISTINCT_SIGNATURES_VALID'
    sign(-1)
    rejects(verify,c,root,request)
    sign()
    (root/'B.txt').write_text('modified')
    rejects(verify,c,root,request)
    (root/'B.txt').write_text('observed sample B')
    keys['tester']=keys['implementer']
    sign()
    rejects(verify,c,root,request)
    c.close()
    d.close()
    print('PASS three signatures, expired, altered and reused-key denials')
