"""Behavior contracts and regression selection without a browser dependency."""
import sys,json,sqlite3,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from outcomes import affected,bind,requirements,verify,require_result,plan,discover,audit

def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError('Expected HOLD')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    db=sqlite3.connect(':memory:')
    (p/'policy.md').write_text('Keep exact members')
    (p/'journeys').mkdir()
    f='journeys/list.journey.json'
    (p/f).write_text(json.dumps(dict(id='members',authority='policy.md',kind='artifact',file='out.json',
        keys=['ids'],equals=[1,2],targets=['out.json'],goal='Keep exact members')))
    c=dict(target=d,intent='fix',impact=['local-reversible'],authority='change')
    files=['out.json']
    reject(requirements,p,c,files)
    assert affected(p,files)==[f] and not affected(p,['other'])
    c['outcomes']=bind(p,[f])
    x=dict(contract=c,files=files,task='T')
    (p/'out.json').write_text('{"ids":[2,3]}')
    observed=verify(db,p,x)
    assert plan(observed)['groups'][0]['code']=='consistency'
    reject(require_result,db,p,x)
    (p/'out.json').write_text('{"ids":[1,2]}')
    reject(require_result,db,p,x)
    assert not verify(db,p,x)['findings']
    assert require_result(db,p,x)
    (p/'policy.md').write_text('new requirement')
    reject(requirements,p,c,files)
    (p/'index.html').write_text('<input id="a" name="email" maxlength="100"><a href="missing.html">Go</a><button disabled>OK</button>')
    (p/'edit.html').write_text('<input name="email" maxlength="40">')
    assert {'label','dead-link','limit','blocked'} <= {r['code'] for r in audit(p)['findings']}
    assert not discover(p)['approved']
print('PASS mandatory affected regression, wrong members, stale output, requirement drift and HTML hints')
