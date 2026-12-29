"""Host protocol integration with synthetic role keys. No project credentials."""
import json,sys,tempfile,os,base64,subprocess,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from enforce import canonical,digest,BASE,fingerprint,PIN,check_plan
from outcomes import bind
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def enc(raw):return base64.b64encode(raw).decode()

def call(op,x,fail=None):
    a=subprocess.run([sys.executable,'-I','-B',BASE/'enforce.py',root,op],
        input=json.dumps(x),capture_output=True,text=True,timeout=12)
    if fail:
        assert a.returncode==2 and fail in a.stderr,(op,a.stderr,a.stdout[:120])
        assert not a.stdout
    else:
        assert a.returncode==0,(op,a.stderr)
        return json.loads(a.stdout)

def evidence(stage):
    rev=fingerprint(root,files)
    f=root/(stage+'.txt')
    f.write_text('observation '+rev)
    keys=[stage+str(i) for i in range(1,7)]
    for k in keys:record['checks'][k]=dict(status='PASS',ref=stage)
    proofs[stage]=dict(task=p['task'],stage=stage,policy=PIN,revision=rev,source=f.name,
        sha256=digest(f.read_bytes()),observed=True,result='PASS',covers=keys)
    return dict(record=record,proofs=proofs)

with tempfile.TemporaryDirectory() as d:
    os.environ['HOME']=d
    roster=Path(d)/'keys.json'
    os.environ['AGH_TRUST_ROSTER']=str(roster)
    keys={r:Ed25519PrivateKey.generate() for r in ('implementer','reviewer','tester','preflight')}
    roster.write_text(json.dumps({k:dict(role=k,public_key=enc(v.public_key().public_bytes_raw())) for k,v in keys.items()}))
    root=Path(d)/'primary'
    root.mkdir(mode=0o755)
    source=root/'rules.txt'
    source.write_text('{"value":0}')
    files=[source.name]
    owner=root/'OWNER-PRINCIPLES.md'
    owner.write_text('Prepare the result automatically.')
    model=root/'model.md'
    model.write_text('Approved pattern for a derived value.')
    (root/'contract.json').write_text(json.dumps(dict(id='answer',kind='artifact',file='rules.txt',
        keys=['value'],equals=42,authority=model.name,goal='Return the agreed value')))
    contract=dict(target=str(root),intent='fix',authority='change',impact=['behavior'],outcomes=bind(root,['contract.json']))
    now=int(time.time())
    p=dict(root=str(root),task='first',contract=contract,expires=now+600,files=files,max_writes=1,
        baseline=fingerprint(root,files),owner=digest(owner.read_bytes()),dependencies={model.name:digest(model.read_bytes())},
        pattern=model.name,prepared='derived value',decision='none',next='display',rationale='approved formula')
    p['assertions']={'works':dict(kind='test',subject='Calculate answer',equals=True),
        'access':dict(kind='permission',subject='Visitor cannot edit',equals=False),
        'latency':dict(kind='performance',subject='Fixture latency',unit='ms',max=100)}
    record=dict(checks={})
    proofs={}
    a=dict(evidence('A'),plan=p)
    edit=dict(file=source.name,text='{"value":42}')
    from install import config,EVENTS
    for host in EVENTS:
        assert '--proposal-only' in str(config(host,root,(),proposal_only=True))
        out=subprocess.run([sys.executable,'-I','-B',BASE/'harness.py','hook',host,'before','--proposal-only'],
            input='invalid',capture_output=True,text=True,check=True)
        assert 'deny' in out.stdout
    ui=root/'page.html'
    ui.write_text('<button>Next</button>')
    (root/'ui.json').write_text(json.dumps(dict(id='task',goal='See work',kind='ui',role='Staff',role_selector='#role',
        entry='http://127.0.0.1:9000/',steps=[dict(click='button',label='Next',selector='#next',equals='Work')],
        states=[dict(controls=['button'],visible={'#start':'Ready'}),dict(controls=[],visible={})],authority=model.name)))
    facts=dict(human=False,rule=True,known=True,authorized=True,external=False,needed=True,conflict=False)
    step=dict(facts=facts,action='CONFIRM_FACT',state=0,fact='#start')
    u=dict(p,files=['page.html'],decisions={'task':[step]},max_clicks={'task':0},
        contract=dict(contract,impact=['ui'],outcomes=bind(root,['ui.json'])))
    for reason in ['Avoidable','Interaction']:
        try:check_plan(root,u)
        except ValueError as e:assert reason in str(e),e
        else:raise AssertionError('UI bypass')
        step['action']='AUTOMATE'
    u['max_clicks']['task']=1
    u['assertions']=dict(p['assertions'],build=dict(kind='build',subject='Site',equals='app'),
                         review=dict(kind='review',subject='First journey',equals=True))
    try:check_plan(root,u)
    except ValueError as exc:assert 'Decision and interaction' in str(exc)
    else:raise AssertionError('Automation required a click')
    step.update(action='APPROVE_OR_EDIT',click='button')
    facts['human']=True
    check_plan(root,u)
    for field,value in [('review',False),('build','')]:
        u['assertions'][field]['equals']=value
        try:check_plan(root,u)
        except ValueError as exc:assert 'must pass' in str(exc) or 'build identity' in str(exc)
        else:raise AssertionError('Bad acceptance target')
        u['assertions'][field]['equals']=True if field=='review' else 'app'
    call('apply',edit,'No active')
    call('open',dict(a,proofs={}),'A1')
    call('open',a)
    call('open',a,'Existing')
    call('deliver',{},'No effective')
    call('preview',dict(edit,file='../other'),'Outside')
    call('preview',dict(edit,text='{"value":7}'),'Predicted')
    proposal=call('preview',edit)
    apr=root/'A.txt'
    initial=apr.read_bytes()
    apr.write_text('rewritten')
    call('preview',edit,'Initial proof changed')
    apr.write_bytes(initial)
    old=owner.read_bytes()
    owner.write_text('Changed')
    call('preview',edit,'Owner principles')
    owner.write_bytes(old)
    def signed(role,expiration):
        msg=dict(proposal,principal=role,expires=expiration)
        return dict(principal=role,expires=expiration,signature=enc(keys[role].sign(canonical(msg))))
    for role,expiration in [('implementer',now+120),('preflight',now-1)]:
        call('apply',dict(edit,approval=signed(role,expiration)),'independent')
    edit['approval']=signed('preflight',now+120)
    call('apply',dict(edit,text='{"value":42,"extra":1}'),'match proposed')
    assert source.read_text()=='{"value":0}'
    call('apply',edit)
    call('apply',edit,'over budget')
    call('freeze',{},'B required')
    call('B',evidence('B'))
    close=evidence('CLOSE')
    call('freeze',close,'Outcome run missing')
    assert not call('observe',{})['findings']
    call('freeze',close,'Independent sample')
    challenge=call('challenge',{})
    def sample(role='tester',**changes):
        values=dict(works=True,access=False,latency=dict(value=81,unit='ms'))
        values.update(changes)
        v=dict(principal=role,issued=now,expires=now+290,values=values)
        return dict(v,signature=enc(keys[role].sign(canonical(dict(challenge=challenge,**v)))))
    call('freeze',dict(close,sample=sample('implementer')),'Independent observer')
    call('freeze',dict(close,sample=sample(works=False)),'Contradicted')
    call('freeze',dict(close,sample=sample(access=True)),'Contradicted')
    call('freeze',dict(close,sample=sample(extra=True)),'undeclared')
    call('freeze',dict(close,sample=sample(latency=dict(value=1,unit='s'))),'unit mismatch')
    call('freeze',dict(close,sample=sample(latency=dict(value=101,unit='ms'))),'Exceeded')
    stale=sample()
    assert not call('observe',{})['findings']
    call('freeze',dict(close,sample=stale),'signature mismatch')
    challenge=call('challenge',{})
    call('freeze',dict(close,sample=sample()))
    call('preview',dict(file=source.name,text='{}'),'Frozen')
    req=dict(evidence=['A.txt','B.txt','CLOSE.txt','contract.json','model.md'])
    statement=call('statement',req)
    assert statement['version']==7 and statement['measurement']
    req['claims']={}
    call('deliver',req,'implementer')
    for role in ('implementer','tester','reviewer'):
        item=dict(principal=role,issued=now,expires=now+300)
        msg=dict(item,role=role,result='PASS',statement=statement)
        req['claims'][role]=dict(item,signature=enc(keys[role].sign(canonical(msg))))
    orig=(root/'B.txt').read_bytes()
    (root/'B.txt').write_bytes(b'false')
    call('deliver',req,'Evidence differs')
    (root/'B.txt').write_bytes(orig)
    assert call('deliver',req)['files']=={source.name:enc(source.read_bytes())}
    call('deliver',req,'No active')
    p.update(task='isolated',adapter=['/usr/bin/false'],baseline=fingerprint(root,files))
    call('open',dict(evidence('A'),plan=p))
    call('worker',dict(context={}),'HOLD')
    call('apply',dict(edit,text='{"value":42,"other":1}'),'Isolated proposal required')
    call('revoke',{})
    print('PASS trusted broker: pre-write holds, exact bytes, drift, independent review, freeze, proof and single-use delivery')
