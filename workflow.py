"""Local routing and sequential integrity checks. Never issues permissions."""
import json, os, stat, hashlib
from pathlib import Path
from controls import signals, branch
from engine import BASE, CHECKS, PIN, digest, review

IMPACT = {
    'feature':[4,6,7,8,16], 'ui':[5,15,16], 'behavior':[16],
    'api':[7,13,16], 'defect':[17,16], 'migration':[7,13,14,16,19,20],
    'sensitive':[13,19], 'money':[13,19], 'identity':[13,19],
    'integration':[7,13,19,20], 'bulk':[13,20], 'performance':[13,20],
    'security':[13,19], 'tenant':[13,19], 'heavy':[13,20],
    'external':[13,19], 'production':[19,20,23], 'irreversible':[7,19],
    'safety':[19], 'legal':[19], 'broad':[7,20], 'governance':[3,24],
    'local-reversible':[], 'data':[7,13,16], 'workflow':[4,5,6,8,15,16]
}
CRITICAL=set('irreversible safety legal broad'.split())
ENHANCED=set('migration sensitive money identity integration bulk security tenant heavy external production'.split())
MODES={'ask':'advice','audit':'read','plan':'read','fix':'change','build':'change','release':'production','incident':'read'}
def catalog():
    rows=json.loads((BASE/'assets/procedures.json').read_text(encoding='utf8'))
    if [r['id'] for r in rows]!=list(range(1,25)) or len({r['name'] for r in rows})!=24 or not all(r['procedure'] for r in rows):
        raise ValueError('Incomplete procedure catalog')
    return rows

def check_assignments(assignments):
    if not isinstance(assignments,list):raise ValueError('Invalid assignments')
    owners={}
    for item in assignments:
        role=item.get('role')
        paths=item.get('writes',[])
        if role not in ('implementer','tester','reviewer') or not isinstance(paths,list):
            raise ValueError('Invalid role or targets')
        if paths and role!='implementer':return ['Review and test passes are read-only']
        owner=item.get('id')
        if not isinstance(owner,str) or not owner.strip():raise ValueError('Missing assignment id')
        for name in paths:
            if not isinstance(name,str) or not name or any(x in name for x in (chr(92),':','*','?')) or any(x in ('','.','..') for x in name.split('/')):
                raise ValueError('Expected explicit relative write target')
            key=name.casefold()+'/'
            for prior,writer in owners.items():
                if writer!=owner and (key.startswith(prior) or prior.startswith(key)):
                    return ['Overlapping writers. Serialize and revalidate.']
            owners[key]=owner
    return []

def migration_gaps(m):
    if not isinstance(m,dict):return ['Missing data plan']
    gaps=[]
    for field in ('window','backup','restore_drill','checkpoint','invariants','cutover','observe','recovery'):
        if not isinstance(m.get(field),str) or not m[field].strip():gaps.append('Missing data plan '+field)
    if type(m.get('batch_size'))!=int or m['batch_size']<1 or m.get('idempotent') is not True or m.get('resumable') is not True:
        gaps.append('Missing bounded resumable backfill')
    return gaps

def route(c, observed=()):
    if not isinstance(c,dict) or set(c)-{'intent','authority','impact','target','assignments','outcomes','migration_plan','parallel_copy','independent_required','enforcement','record_only'}:
        raise ValueError('Invalid routing fields')
    mode=c.get('intent')
    a=c.get('authority')
    impact=c.get('impact')
    if mode not in MODES or a not in MODES.values() or not isinstance(impact,list) or not all(isinstance(x,str) and x in IMPACT for x in impact):
        raise ValueError('Unknown intent, authority or impact')
    if any(type(c.get(k,False)) is not bool for k in ('parallel_copy','independent_required','record_only')):
        raise ValueError('Invalid control flag')
    flags=set(impact)
    paths=[path for item in c.get('assignments',[]) for path in item.get('writes',[])]
    flags.update(signals(paths+list(observed)))
    if mode=='release':flags.add('production')
    write=mode in ('fix','build','release')
    if write and not flags: raise ValueError('Classify change impact first')
    track='critical' if flags&CRITICAL else 'enhanced' if flags&ENHANCED else 'fast' if flags=={'local-reversible'} else 'standard'
    if not write and mode!='plan':track=mode
    ids={1,2}
    if mode!='ask':
        for f in flags:ids.update(IMPACT[f])
        if mode in ('audit','incident'):ids.update([17,22])
        if mode=='plan':ids.update([4,6,7,8])
        if mode=='fix':ids.add(17)
    if write:ids.update([9,10,11,12,18,21,22])
    need='production' if write and 'production' in flags else MODES[mode]
    hold=check_assignments(c.get('assignments',[]))
    if write and 'migration' in flags:hold.extend(migration_gaps(c.get('migration_plan')))
    if not write and any(x.get('writes') for x in c.get('assignments',[])):hold.append('Read-only intent')
    if write and not c.get('target'):hold.append('Missing primary target')
    if a!=need and not (need=='read' and a in ('change','production')) and need!='advice':
        hold.append('Missing matching authority')
    if c.get('parallel_copy'):hold.append('Use the single authoritative target')
    record_only=c.get('record_only',False)
    if record_only and 'enforcement' in c:
        hold.append('Record-only cannot be used by an enforced host')
    verification=[]
    if write and (track in ('critical','enhanced') or c.get('independent_required')):
        verification.append('Requires external trusted verification before clearance')
        if not record_only:hold.extend(verification)
    return dict(track=track,mode='read-only' if not write or hold else 'record-only' if record_only else 'scoped-change',
                restrictions=hold,verification_required=verification,authorization_granted=False,
                procedures=[{'id':r['id']} for r in catalog() if r['id'] in ids])

def regular(root,name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name or any(x in ('','.','..') for x in name.split('/')):
        raise ValueError('Expected canonical project-relative file')
    p=root
    for part in name.split('/'):
        p=p/part
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)():
            raise ValueError('Linked path rejected')
    p.resolve(strict=True).relative_to(root)
    info=p.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('Expected unlinked regular file')
    with p.open('rb') as f:
        before=os.fstat(f.fileno())
        if not os.path.samestat(info,before):raise ValueError('File replaced')
        value=hashlib.file_digest(f,'sha256').hexdigest()
        after=os.fstat(f.fileno())
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns) or not os.path.samestat(after,p.stat()):
            raise ValueError('File changed during observation')
    return value,after.st_size

def observed_file(root,f):
    try:return regular(root,f)[0]
    except FileNotFoundError:
        try:(root/f).lstat()
        except FileNotFoundError:return 'ABSENT'
        raise ValueError('Unreadable target')
def fingerprint(root,files):
    if not files:raise ValueError('Missing scope')
    return token([str(root),branch(root),[(f,observed_file(root,f)) for f in sorted(set(files))]])

def token(v):
    return digest(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def checkpoint(db,root,files,record,proofs,stage,excluded):
    contract=record.get('contract')
    plan=route(contract,files)
    if contract.get('target')!=str(root):return ['Primary target mismatch']
    if plan['restrictions']:return plan['restrictions']
    task=record.get('task')
    from outcomes import requirements, require_result, tables
    tables(db)
    extra={}
    try:
        specs=requirements(root,contract,files)
        if specs and stage=='CLOSE':
            extra=require_result(db,root,dict(task=task,contract=contract,files=files))
    except (OSError,ValueError,KeyError,TypeError) as exc:
        return ['OUTCOME-001: '+str(exc)]
    if stage=='CLOSE':
        from operations import context
        reminders=context(db,root,dict(contract=contract,phase=stage,bytes=0,observations=record.get('observations',{})))
        if reminders['plan']['restrictions']:return reminders['plan']['restrictions']
        if db.execute("select 1 from sqlite_master where name='ops3'").fetchone() and db.execute("select 1 from ops3 where state='pending'").fetchone():
            return ['Reconcile pending guarded effects before closure']
    if not isinstance(task,str) or not task.strip():return ['Missing task']
    for item in contract.get('assignments',[]):
        if not set(item.get('writes',[]))<=set(files):return ['Assignment exceeds checked paths']
    if record.get('independent') is not False:return ['Local passes cannot certify independence']
    stages=['A','B','CLOSE']
    idx=stages.index(stage)
    rev=fingerprint(root,files)
    key=token([str(root),task])
    scope=token([PIN,branch(root),contract,sorted(set(files))])
    db.execute('create table if not exists receipts3 (task text, step integer, scope text, rev text, seal text, created text default CURRENT_TIMESTAMP, primary key(task,step))')
    db.execute('create table if not exists history3(task text,step integer,rev text,seal text,created text default CURRENT_TIMESTAMP)')
    db.execute('create table if not exists targets3(task text primary key, states text)')
    db.execute('create table if not exists checkdeps3(task text,checkid text,inputs text,proof text,primary key(task,checkid))')
    db.execute('begin immediate')
    prior=db.execute('select scope,rev,seal from receipts3 where task=? order by step',(key,)).fetchall()
    states={token(f):observed_file(root,f) for f in files}
    changes=record.get('changes',{})
    if not isinstance(changes,dict) or any(f not in files or v not in ('create','delete','modify') for f,v in changes.items()):return ['Invalid file lifecycle']
    scope=token([scope,changes])
    if prior and prior[0][0]!=scope:return ['Contract or scope drift']
    if not prior:
        for f in files:
            if (states[token(f)]=='ABSENT')!=(changes.get(f)=='create'):return ['Unexpected initial presence']
        db.execute('insert into targets3 values(?,?)',(key,json.dumps(states)))
    else:
        base=json.loads(db.execute('select states from targets3 where task=?',(key,)).fetchone()[0])
        assigned={f for item in contract.get('assignments',[]) for f in item.get('writes',[])}
        for f in files:
            if assigned and f not in assigned and states[token(f)]!=base.get(token(f)):return ['Change outside writer scope']
            if idx==2 and (states[token(f)]=='ABSENT')!=(changes.get(f)=='delete'):return ['Unexpected final presence']
            if states[token(f)]=='ABSENT' and changes.get(f) not in ('delete','create'):return ['Missing input']
    if len(prior)<idx or len(prior)>idx+1:return ['Missing earlier checkpoint or attempted rewind']
    if any(row[0]!=scope for row in prior):return ['Contract or scope drift']
    if plan['mode']=='read-only' and prior and prior[0][1]!=rev:return ['Read-only scope changed']
    if stage=='CLOSE' and prior[1][1]!=rev:return ['Refresh affected B evidence before closure']
    if len(prior)==3 and rev!=prior[2][1]:return ['Closed revision changed. Start a new task']
    checks=record.get('checks',{})
    if not isinstance(checks,dict) or not isinstance(proofs,dict):return ['Invalid evidence structure']
    if record.get('revision')!=rev or record.get('policy')!=PIN:return ['Stale revision or policy']
    excluded=set(excluded)|{(root/f).resolve() for f in files}
    for j in range(idx+1):
        label=stages[j]
        snapshot=prior[j][1] if j<idx else rev
        effective=proofs.copy()
        if label=='B':
            for number in range(1,7):
                ck='B'+str(number)
                item=checks.get(ck,{})
                ref=item.get('ref')
                entry=proofs.get(ref,{})
                deps=entry.get('depends_on')
                if deps is None:continue
                if not isinstance(deps,list) or not deps or not set(deps)<=set(files):return ['Invalid evidence dependencies']
                dep=token([(f,states[token(f)]) for f in sorted(deps)])
                stamp=token([entry,item])
                old=db.execute('select inputs,proof from checkdeps3 where task=? and checkid=?',(key,ck)).fetchone()
                if entry.get('revision')!=snapshot:
                    if old!=(dep,stamp):return ['Changed or unproved dependency '+ck]
                    effective[ref]={**entry,'revision':snapshot}
                elif j==idx:
                    db.execute('insert or replace into checkdeps3 values(?,?,?,?)',(key,ck,dep,stamp))
        issues=review(record,snapshot,effective,label,root,excluded)
        if issues:return issues
        entries={label+str(i):checks[label+str(i)] for i in range(1,7)}
        seal=token([entries,{x['ref']:proofs[x['ref']] for x in entries.values()}])
        if j<len(prior) and prior[j][2]!=seal:
            if j!=idx or label!='B' or len(prior)!=2:return ['Earlier receipt rewritten']
        if j==idx and (j==len(prior) or prior[j][2]!=seal or prior[j][1]!=rev):
            if fingerprint(root,files)!=rev:return ['Concurrent target change']
            db.execute('insert into history3(task,step,rev,seal) values(?,?,?,?)',(key,j,rev,seal))
            if j<len(prior):
                db.execute('update receipts3 set rev=?, seal=?, created=CURRENT_TIMESTAMP where task=? and step=?',(rev,seal,key,j))
            else:
                db.execute('insert into receipts3(task,step,scope,rev,seal) values(?,?,?,?,?)',(key,j,scope,rev,seal))
    if stage=='CLOSE':
        manifest=dict(extra)
        for ck in CHECKS:
            obj=proofs[checks[ck]['ref']]
            manifest[obj['source']]=obj['sha256']
        db.execute('create table if not exists close4(task text primary key, artifacts text)')
        existing=db.execute('select artifacts from close4 where task=?',(key,)).fetchone()
        if existing and existing[0]!=token(manifest):return ['Changed closed evidence']
        db.execute('insert or ignore into close4 values(?,?)',(key,token(manifest)))
    db.commit()
    return []
