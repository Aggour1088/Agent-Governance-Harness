"""Trusted POSIX host only. Never grant the worker this process identity or its CLI."""
import base64, json, os, sys, time, stat, secrets
from pathlib import Path
if __name__ == '__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
import attestation, outcomes, reality
from workflow import token, regular, checkpoint, fingerprint, route, PIN
from engine import BASE, policy, digest
from recovery import replace
from harness import db
from controls import judgment

OWNER='OWNER-PRINCIPLES.md'
def need(ok,reason):
    if not ok:raise ValueError(reason)

def protected(p,private=False):
    st=p.lstat()
    need(st.st_uid==os.geteuid() and not st.st_mode & (0o077 if private else 0o022)
         and not p.is_symlink(),'Host ownership or permissions required')

def check_plan(root,p):
    files=p['files']
    if 'worker_image' in p:
        from worker import container_command
        container_command(p['adapter'],p['worker_image'],'validate')
    need(isinstance(files,list) and files and len(files)==len(set(files)),'Exact paths required')
    need(p['root']==str(root) and type(p['expires'])==int and time.time()<p['expires'],'Wrong project or expired mandate')
    need(p['owner']==regular(root,OWNER)[0] and (root/OWNER).read_text().strip(),'Owner principles missing or changed')
    need(p['pattern']!=OWNER and p['pattern'] in p['dependencies'] and p['dependencies'],'Approved model required')
    for path,h in p['dependencies'].items():
        need(regular(root,path)[0]==h and (root/path).stat().st_size,'Model or dependency drift')
    for f in files:
        regular(root,f)
        path=root/f
        need(not any(k.startswith('.') or k.lower() in ('governance','journeys','node_modules') for k in f.split('/'))
             and path.name.lower() not in ('agents.md','claude.md','gemini.md','owner-decisions.md','frontend-master-design.md',OWNER.lower())
             and f not in p['dependencies'] and not path.stat().st_mode & 0o7111,'Protected target')
        for part in [path,*path.parents]:
            protected(part)
            if part==root:break
    c=p['contract']
    need(c['intent'] in ('fix','build') and c['target']==str(root) and route(c,files)['mode']=='scoped-change','Routing hold')
    if c.get('assignments'):
        need(set(files)=={f for a in c['assignments'] for f in a['writes']},'Scope differs from assignment')
    specs=outcomes.requirements(root,c,files)
    need(specs,'No approved outcome')
    need(all(isinstance(p.get(k),str) and p[k].strip() for k in
             ('task','prepared','decision','next','rationale')),'Explain preparation, human decision, handoff and rationale')
    need(type(p['max_writes'])==int and 1<=p['max_writes']<=100,'Missing write budget')
    for s in specs.values():
        if s['kind']=='ui':
            decisions=p['decisions'][s['id']]
            need(isinstance(decisions,list) and decisions,'Classify the intended human actions')
            for step in decisions:
                facts=step['facts']
                need(not facts['conflict'] and facts['authorized'] and facts['needed'],'Unresolved decision')
                expected=judgment(facts)
                need(expected in ('APPROVE_OR_EDIT','CONFIRM_FACT','AUTOMATE') and step['action']==expected,'Avoidable prompt or missing human decision')
            n=p['max_clicks'][s['id']]
            need(type(n)==int and 0<=sum('click' in step for step in s['steps'])<=n,'Interaction budget exceeded')
    reality.validate(p,specs)
    return specs

def trusted():
    p=Path(os.environ['AGH_TRUST_ROSTER'])
    need(p.is_absolute() and p.resolve()==p,'Use a fixed external roster')
    protected(p)
    roster=json.loads(p.read_bytes())
    keys=[base64.b64decode(v['public_key'],validate=True) for v in roster.values()]
    need(len(keys)==len(set(keys)) and all(len(k)==32 for k in keys),'Repeated or malformed keys')
    need(set(attestation.ROLES+('preflight',))<={v['role'] for v in roster.values()},'Missing trusted role')
    return roster

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def run(c,root,op,x):
    protected(root)
    need(not Path(os.environ['AGH_TRUST_ROSTER']).resolve().is_relative_to(root),'Trust outside project required')
    roster=trusted()
    c.execute('create table if not exists enforcement6(singleton integer primary key check(singleton=1), state text)')
    row=c.execute('select state from enforcement6').fetchone()
    def save():
        with c:c.execute('insert or replace into enforcement6 values(1,?)',(json.dumps(s),))
    if op=='revoke':
        need(row,'No active mandate')
        with c:c.execute('delete from enforcement6')
        return dict(status='REVOKED')
    if op=='open':
        need(not row,'Existing mandate. Finish or revoke first')
        p=x['plan']
        check_plan(root,p)
        need(p['baseline']==fingerprint(root,p['files']),'Stale initial revision')
        s=dict(version=7,plan=p,nonce=secrets.token_hex(24),roster=token(roster),rev=p['baseline'],count=0,phase='A')
    else:
        need(row,'No active mandate')
        s=json.loads(row[0])
        need(s.get('version')==7,'Reconcile old mandate first')
        p=s['plan']
    specs=check_plan(root,p)
    files=p['files']
    rev=fingerprint(root,files)
    need(rev==s['rev'] and token(roster)==s['roster'],'Unexpected change. Reconcile before continuing')
    contract=dict(p['contract'],enforcement=token([p,s['nonce'],s['roster']]))
    request=dict(task=p['task'],files=files,contract=contract)
    def gate(stage):
        record=dict(x['record'],task=p['task'],contract=contract,policy=PIN,revision=rev,independent=False,changes={})
        issues=checkpoint(c,root,files,record,x['proofs'],stage,[])
        need(not issues,str(issues))
    if op!='open':
        need(all(regular(root,k)[0]==v for k,v in s['initial'].items()),'Initial proof changed')
    if op=='open':
        gate('A')
        s['initial']={x['proofs'][x['record']['checks']['A'+str(i)]['ref']]['source']:
                      x['proofs'][x['record']['checks']['A'+str(i)]['ref']]['sha256'] for i in range(1,7)}
        save()
        return dict(status='SCOPED',request=request,mandate=contract['enforcement'])
    if op=='status':
        return dict(phase=s['phase'],request=request,revision=rev,writes=s['count'],remaining=p['max_writes']-s['count'])
    if op=='worker':
        need(s['phase'] in ('A','B') and s['count']<p['max_writes'],'Frozen or over budget')
        from worker import propose
        s.pop('isolated',None)
        save()
        proposal=propose(p['adapter'],x['context'],p.get('worker_image'))
        preview=run(c,root,'preview',proposal)
        s['isolated']=token(preview)
        save()
        return dict(proposal=proposal,preview=preview)
    if op in ('preview','apply'):
        need(s['phase'] in ('A','B') and s['count']<p['max_writes'],'Frozen or over budget')
        need(set(x)==({'file','text'} if op=='preview' else {'file','text','approval'}),'Unexpected proposal fields')
        f=x['file']
        need(f in files and isinstance(x['text'],str),'Outside approved scope')
        data=x['text'].encode()
        old=(root/f).read_bytes()
        old.decode()
        need(0<len(data)<=2**20 and data!=old and b'\0' not in data+old,'Invalid or unchanged text')
        for spec in specs.values():
            if spec['kind']=='artifact' and spec['file']==f:
                actual=json.loads(data)
                for k in spec.get('keys',[]):actual=actual[k]
                need(token(actual)==token(spec['equals']),'Predicted outcome mismatch')
        proposal=dict(domain='AGH7-WRITE',mandate=contract['enforcement'],revision=rev,
                      sequence=s['count']+1,path=f,before=digest(old),after=digest(data))
        if op=='preview':return proposal
        if 'adapter' in p:need(s.get('isolated')==token(proposal),'Isolated proposal required')
        a=x['approval']
        who=roster[a['principal']]
        need(who['role']=='preflight' and type(a['expires'])==int and time.time()<a['expires']<=min(time.time()+900,p['expires']),'Missing or expired independent approval')
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
        try:
            Ed25519PublicKey.from_public_bytes(base64.b64decode(who['public_key'])).verify(
                base64.b64decode(a['signature'],validate=True),canonical(dict(proposal,principal=a['principal'],expires=a['expires'])))
        except InvalidSignature:raise ValueError('Approval does not match proposed bytes')
        check_plan(root,p)
        need(rev==fingerprint(root,files),'Concurrent drift')
        replace(root/f,old,data)
        with c:
            c.execute('delete from outcomes5 where id=?',(outcomes.identity(root,request),))
        s.update(count=s['count']+1,rev=fingerprint(root,files),phase='A')
        save()
        return dict(status='WRITTEN',revision=s['rev'])
    need(s['count'] and rev!=p['baseline'],'No effective change')
    if op in ('observe','review'):
        need(s['phase']=='B','Current B required')
        if op=='observe':
            request['limits']=p.get('max_clicks',{})
            request['allow_local_browser']=x.get('origin')
            return outcomes.verify(c,root,request)
        return outcomes.review(c,root,dict(request,review=x['review']))
    def current():
        proofs=outcomes.require_result(c,root,request)
        report=json.loads(c.execute('select report from outcomes5 where id=?',(outcomes.identity(root,request),)).fetchone()[0])
        return reality.challenge(p,request,rev,dict(report,closed_proof=proofs))
    if op=='challenge':
        need(s['phase']=='B','Current B required')
        return current()
    if op in ('B','freeze'):
        if op=='freeze':
            need(s['phase']=='B','Current B required')
            challenge=current()
            need('sample' in x,'Independent sample required')
            reality.verify_sample(challenge,x['sample'],roster,p['expires'])
            s['sample']=x['sample']
        else:need(s['phase']!='FROZEN','Frozen')
        gate('B' if op=='B' else 'CLOSE')
        s['phase']='B' if op=='B' else 'FROZEN'
        save()
        return dict(status=s['phase'],delivered=False)
    need(s['phase']=='FROZEN','No frozen candidate')
    request['evidence']=x['evidence']
    request['measurement']=reality.verify_sample(current(),s['sample'],roster,p['expires'])
    if op=='statement':return attestation.statement(c,root,request)
    need(op=='deliver','Unknown operation')
    request['claims']=x['claims']
    verified=attestation.verify(c,root,request)
    payload={f:base64.b64encode((root/f).read_bytes()).decode() for f in files}
    need(fingerprint(root,files)==rev and attestation.statement(c,root,request)==verified['statement'],'Delivery drift')
    need(all(digest(base64.b64decode(payload[f]))==regular(root,f)[0] for f in files),'Payload drift')
    check_plan(root,p)
    need(request['measurement']==reality.verify_sample(current(),s['sample'],trusted(),p['expires']),'Evidence drift')
    with c:c.execute('delete from enforcement6')
    return dict(status='VERIFIED_HANDOFF',statement=verified['statement'],files=payload)

def main():
    import fcntl
    root=Path(sys.argv[1]).resolve(strict=True)
    need(root!=Path('/') and not BASE.is_relative_to(root) and not Path.home().resolve().is_relative_to(root),'Separate host required')
    policy(BASE/'assets/POLICY.md')
    protected(Path.home(),True)
    with (Path.home()/'.agh6.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        c=db(root)
        try:
            result=run(c,root,sys.argv[2],json.load(sys.stdin))
            print(json.dumps(result))
        finally:c.close()
if __name__=='__main__':
    try:main()
    except Exception as exc:
        print(json.dumps(dict(status='HOLD',reason=str(exc))),file=sys.stderr)
        sys.exit(2)
