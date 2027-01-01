"""Live outcome path: production is the only place of work, no local server. Synthetic data, no network."""
import json,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from workflow import checkpoint,fingerprint,PIN,digest
from outcomes import bind,verify

def held(fn,*args):
    try:fn(*args)
    except ValueError as e:return str(e)
    raise AssertionError('Expected HOLD')

def check(stage):
    rev=fingerprint(root,files)
    record['revision']=rev
    proof=root/(stage+'.txt')
    proof.write_text('fixture '+rev)
    names=[stage+str(n) for n in range(1,7)]
    for k in names:record['checks'][k]=dict(status='PASS',ref=stage)
    evidence[stage]=dict(task='test',stage=stage,revision=rev,policy=PIN,source=proof.name,
                         sha256=digest(proof.read_bytes()),observed=True,result='PASS',covers=names)
    err=checkpoint(db,root,files,record,evidence,stage,[])
    if err:db.rollback()
    return err

with tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve()
    db=sqlite3.connect(':memory:')
    old,new='a'*40,'b'*40
    refs=root/'.git/refs'
    for p in ('heads','remotes/origin'):(refs/p).mkdir(parents=True)
    (root/'.git/HEAD').write_text('ref: refs/heads/main\n')
    (refs/'heads/main').write_text(old);(refs/'remotes/origin/main').write_text(old)
    (root/'page.tsx').write_text('old')
    (root/'order.md').write_text('Open the lesson plan from its lesson')
    def contract_file(entry):
        (root/'flow.json').write_text(json.dumps(dict(kind='ui',id='plan',goal='Open plan',authority='order.md',entry=entry,
            role='Teacher',role_selector='#role',steps=[dict(click='#open',selector='#title',equals='Lesson 1')])))
    contract_file('https://user:pw@example.com/app/')
    assert 'live entry' in held(bind,root,['flow.json'])
    entry='https://example.com/app/'
    contract_file(entry)
    files=['page.tsx']
    record=dict(task='test',independent=False,policy=PIN,checks={},changes={'page.tsx':'modify'},contract=dict(
        intent='fix',authority='production',target=str(root),impact=['ui','production'],record_only=True,outcomes=bind(root,['flow.json'])))
    evidence={}
    x=dict(task='test',contract=record['contract'],files=files)
    assert not check('A')
    (root/'page.tsx').write_text('new')
    assert not check('B')
    assert check('CLOSE'),'no look, no closure'
    assert 'observation required' in held(verify,db,root,x)
    for n in (0,1):(root/f'{n}.txt').write_text(f'page {n}')
    def seen(**more):
        doc=dict(entry=entry,commit=new,problems=[],states=[dict(text='Teacher',capture='0.txt'),dict(text='Lesson 1',capture='1.txt')])
        doc.update(more)
        (root/'seen.json').write_text(json.dumps(doc))
    x['live']={'flow.json':'seen.json'}
    seen();(refs/'heads/main').write_text(new)
    assert 'Publish before' in held(verify,db,root,x)
    (refs/'remotes/origin/main').unlink()
    (root/'.git/packed-refs').write_text(f'# pack-refs\n{new} refs/remotes/origin/main\n')
    seen(commit=old)
    assert 'another release' in held(verify,db,root,x)
    seen(entry='https://example.com/other/')
    assert 'another entry' in held(verify,db,root,x)
    seen(states=[dict(text='Teacher',capture='0.txt')])
    assert 'One live state' in held(verify,db,root,x)
    seen(states=[dict(text='Teacher',capture='0.txt'),dict(text='Lesson 1',capture='0.txt')])
    assert 'separate capture' in held(verify,db,root,x)
    for bad in (dict(problems=['button cut on a narrow screen']),
                dict(states=[dict(text='Teacher',capture='0.txt'),dict(text='Lesson 2',capture='1.txt')]),
                dict(states=[dict(text='Guest',capture='0.txt'),dict(text='Lesson 1',capture='1.txt')])):
        seen(**bad)
        assert verify(db,root,x)['findings'] and check('CLOSE'),bad
    seen()
    report=verify(db,root,x)
    assert not report['findings'] and not report['reviews'],report
    (root/'1.txt').write_text('edited later')
    assert check('CLOSE'),'changed capture'
    (root/'1.txt').write_text('page 1')
    assert not check('CLOSE')
    db.close()
print('PASS live path: no look, unpublished, other release, other page, missing state, shared capture, fault, wrong text and edited capture hold; a clean look closes')
