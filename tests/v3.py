import tempfile,sys,os,json,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from controls import *
from workflow import *
from knowledge import *
from engine import stalled
from harness import hook,db
from install import install
for i in range(1,25):
    assert all(detail(i,s)['applicable'] for s in ('A','B','CLOSE'))
for n in ('AAAA','ABAB','ABCABC','AAAAAA'):assert stalled(list(n))
assert not stalled([1,2,3,4])
assert not compare(dict(expected=['a','b'],actual=['a','c']))['matches']
assert compare(dict(expected=['a','b'],actual=['b','a']))['matches']
facts=dict(human=False,needed=True,external=False,known=True,authorized=True,rule=True,conflict=False)
for x,v in [({},'AUTOMATE'),({'human':True},'APPROVE_OR_EDIT'),({'needed':False},'REMOVE'),({'known':False,'external':True},'CONFIRM_FACT'),({'conflict':True},'RECONCILE')]:
    assert judgment({**facts,**x})==v
with tempfile.TemporaryDirectory() as d:
    os.environ['HOME']=os.environ['USERPROFILE']=d
    root=Path(d)/'site'
    root.mkdir()
    c=db(root)
    step=dict(task='t',goal='x',action='check',inputs='a',remaining='2',evidence='E',hypothesis='H',limit=2,effect='unknown')
    assert remember(c,step)=='RECONCILE'
    assert remember(c,{**step,'effect':'confirmed'})=='RECONCILE'
    assert remember(c,{**step,'action':'observe','effect':'confirmed','reconciled':True})=='RECORDED'
    assert remember(c,{**step,'limit':10})=='HOLD'
    (root/'.git').mkdir()
    head=root/'.git/HEAD'
    head.write_text('ref: refs/heads/main')
    context=dict(intent='fix',authority='change',impact=['local-reversible'],target=str(root),assignments=[dict(id='worker',role='implementer',writes=['file.txt'])])
    assert route(context,['roles.sql'])['restrictions']
    x=dict(task='w',session='S',host='codex',contract=context)
    assert guard(c,root,'codex','S','before',{'tool_use_id':'initial'})=='No activated contract'
    assert activate(c,root,x)=='HOLD'
    x['changes']={'file.txt':'create'}
    keys=['A'+str(n) for n in range(1,7)]
    rev=fingerprint(root,['file.txt'])
    r=dict(task='w',contract=context,checks={k:dict(status='PASS',ref='ok') for k in keys},policy=PIN,revision=rev,independent=False,changes=x['changes'])
    (root/'obs').write_text('fixture')
    e={'ok':dict(task='w',stage='A',source='obs',sha256=digest(b'fixture'),observed=True,revision=rev,policy=PIN,result='PASS',covers=keys)}
    assert not checkpoint(c,root,['file.txt'],r,e,'A',[])
    assert activate(c,root,x)=='RESERVED'
    c2=db(root)
    assert lease(c2,'other','Z','acquire')=='HOLD'
    def event(path,op,phase='before'):
        return hook(root,'codex',phase,dict(tool_name='WriteFixture',success=True,session_id='S',tool_use_id=op,tool_input=dict(path=path)),[],['WriteFixture'])
    assert event('wrong','op')
    assert not event('file.txt','op')
    assert event('file.txt','op2')
    assert lease(c,'w','S','release')=='HOLD'
    assert guard(c,root,'codex','S','after',{'tool_name':'wrong','tool_use_id':'op','success':True})=='Unmatched event'
    assert guard(c,root,'codex','S','after',{'tool_name':'WriteFixture','tool_use_id':'op'})=='Effect unresolved'
    assert event('file.txt','op2')
    assert not event('file.txt','op','after')
    assert event('file.txt','op')
    head.write_text('ref: refs/heads/changed')
    assert event('file.txt','op2')
    head.write_text('ref: refs/heads/main')
    assert lease(c,'w','S','release')=='RELEASED'
    assert event('file.txt','op2')
    f=root/'file.txt'
    def exercise(task,action):
        stages=('A','B','CLOSE')
        r=dict(task=task,contract=context,checks={},policy=PIN,independent=False,changes={'file.txt':action})
        e={}
        for label in stages:
            if label=='B':
                if action=='create':f.write_text('new')
                else:f.unlink()
            rev=fingerprint(root,['file.txt'])
            r['revision']=rev
            keys=[label+str(i) for i in range(1,7)]
            for k in keys:r['checks'][k]=dict(status='PASS',ref=label)
            p=root/(label+task+'.txt')
            p.write_text('simulated test receipt '+rev)
            e[label]=dict(task=task,stage=label,source=p.name,sha256=digest(p.read_bytes()),observed=True,revision=rev,policy=PIN,result='PASS',covers=keys)
            assert not checkpoint(c,root,['file.txt'],r,e,label,[])
    exercise('new','create')
    exercise('drop','delete')
    assert c.execute('select count(*) from history3').fetchone()[0]==7
    c.close()
    c2.close()
print('PASS 24 phase maps, cycles, UX decisions, membership, durable budget, conflict, paired events, branch, create/delete')
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    a,b=root/'a',root/'b'
    a.write_text('same')
    b.write_text('v1')
    conn=sqlite3.connect(':memory:')
    rec=dict(task='reuse',contract=dict(intent='build',impact=['local-reversible'],authority='change',target=str(root)),independent=False,policy=PIN,checks={})
    proofs={}
    def point(stage,refresh):
        rec['revision']=fingerprint(root,['a','b'])
        if refresh:
            keys=[stage+str(i) for i in range(1,7)]
            for k in keys:rec['checks'][k]=dict(status='PASS',ref=stage)
            proof=root/(stage+'.proof')
            proof.write_text('sample')
            proofs[stage]=dict(task='reuse',stage=stage,source=proof.name,sha256=digest(b'sample'),observed=True,revision=rec['revision'],policy=PIN,result='PASS',covers=keys)
            if stage=='B':proofs[stage]['depends_on']=['a']
        issues=checkpoint(conn,root,['a','b'],rec,proofs,stage,[])
        if issues:conn.rollback()
        return issues
    assert not point('A',True)
    assert not point('B',True)
    b.write_text('v2')
    assert not point('B',False)
    a.write_text('changed')
    assert point('B',False)
    assert not point('B',True)
    assert not point('CLOSE',True)
    assert conn.execute('select count(*) from history3 where step=1').fetchone()[0]==3
print('PASS prior B history, dependency-specific reuse and invalidation')
