"""Outcome gate acceptance. Data is synthetic and never sent beyond loopback."""
import json, os, sqlite3, sys, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from workflow import checkpoint, fingerprint, PIN, digest
from outcomes import audit, discover, verify, plan, bind, review

def check(stage):
    rev=fingerprint(root,files)
    record['revision']=rev
    proof=root/(stage+'.txt')
    proof.write_text('fixture '+rev)
    checks=[stage+str(n) for n in range(1,7)]
    for k in checks:record['checks'][k]=dict(status='PASS',ref=stage)
    evidence[stage]=dict(task='test',stage=stage,revision=rev,policy=PIN,source=proof.name,
                         sha256=digest(proof.read_bytes()),observed=True,result='PASS',covers=checks)
    err=checkpoint(db,root,files,record,evidence,stage,[])
    if err:db.rollback()
    return err

with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    db=sqlite3.connect(':memory:')
    page=root/'index.html'
    page.write_text('<button disabled>Continue</button>')
    files=[page.name]
    record=dict(task='test',independent=False,policy=PIN,checks={},contract=dict(
        intent='fix',authority='change',target=d,impact=['ui']))
    evidence={}
    assert check('A'), 'A must reject missing journey baseline'
    assert audit(root)['findings']
    assert discover(root)['candidates']
    assert plan(audit(root))['groups']
    import threading
    from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,directory=d,**kwargs)
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin='http://127.0.0.1:'+str(server.server_port)
    contract=record['contract']
    intro='<span id="role">Operator</span><span id="item">A12</span>'
    page.write_text(intro+'<button disabled>Continue</button>')
    (root/'requirement.md').write_text('An operator sees the same item on both screens')
    spec=dict(kind='ui',goal='Confirm item',id='flow',authority='requirement.md',
              entry=origin+'/index.html',role='Operator',role_selector='#role',
              steps=[dict(selector='#item',equals='A12',remember='item'),
                     dict(click='button',selector='#result',equals='A12',same_as='item')])
    (root/'flow.json').write_text(json.dumps(spec))
    contract['outcomes']=bind(root,['flow.json'])
    x=dict(task='test',contract=contract,files=files,allow_local_browser=origin)
    assert not check('A')
    assert not check('B')
    assert check('CLOSE')
    report=verify(db,root,x)
    assert report['findings'][0]['reason']=='blocked action',report
    assert check('CLOSE')
    def html(item):
        return intro+f"""<button onclick="document.getElementById('result').hidden=false">Continue</button><output id="result" hidden>{item}</output>"""
    page.write_text(html('B20'))
    assert not check('B')
    assert verify(db,root,x)['findings'][0]['code']=='consistency'
    assert check('CLOSE')
    page.write_text(html('A12'))
    assert not check('B')
    report=verify(db,root,x)
    assert not report['findings'],report
    shots=[root/f for f in report['proof'] if f.endswith('.png')]
    assert len(shots)==3
    assert check('CLOSE')
    (root/'review.json').write_text(json.dumps(dict(run=report['run'],approved=True,
        reviewer='synthetic test only',observation='Simulated review of three states')))
    review(db,root,dict(x,review='review.json'))
    assert not check('CLOSE')
    shots[0].write_bytes(b'changed')
    assert check('CLOSE')
    # v7 strict presentation assertions, using the same live server.
    from journey_browser import exercise
    spec['steps'][1]['label']='Continue'
    spec['states']=[dict(controls=['button'],visible={'#item':'A12'}) for i in range(3)]
    def run_ui(document,reason=None,limit=1):
        page.write_text(document)
        report=dict(proof={},findings=[],limits={'flow':limit})
        exercise(root,spec,'flow.json',report)
        if reason:
            assert report['findings'] and reason in report['findings'][0]['reason'],report
        else:
            assert not report['findings'] and report['traces'][0]['clicks']==1,report
    valid=html('A12')
    run_ui(valid+'<input required>', 'Unexpected')
    run_ui(valid.replace('<button','<a href="#"').replace('</button>','</a>'),'Unexpected')
    run_ui(valid.replace('Continue','Delete'), 'label mismatch')
    run_ui(valid.replace(' hidden>', '>'),'already visible')
    run_ui(valid.replace('id="result"', 'id="result" style="opacity:0"'),'Invisible result')
    run_ui(valid.replace('button onclick','button style="margin-top:1200px" onclick'),'scrolling')
    run_ui(valid, 'budget exceeded',limit=0)
    run_ui(valid)
    print('PASS strict UI facts, extra input, changed action, premature success, invisible result, scroll and real click budget')
    server.shutdown()
    server.server_close()
print('PASS missing baseline, real Chromium on local fixture, blocked action, inconsistent screens, corrected outcome, review and screenshot drift')
