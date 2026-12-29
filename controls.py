"""Deterministic checks on supplied observations. No permissions or execution attestations."""
import re,sqlite3,json,os
from engine import digest,PIN

def signals(paths):
    rules=[('identity',r'auth|permission|session|credential|roles?\b|login|access.control'),
           ('migration',r'migration|schema|\.sql$|backfill'),('production',r'deploy|production|\.github/workflows'),
           ('ui',r'\.(tsx|vue|css|html|jsx|svelte)$'),('api',r'(^|/)api/'),('governance',r'(^|/)(agents\.md|governance/|\.codex/)')]
    return {flag for flag,pat in rules if any(re.search(pat,p,re.I) for p in paths)}

def judgment(x):
    keys={'human','rule','known','authorized','external','needed','conflict'}
    if not isinstance(x,dict) or set(x)!=keys or not all(type(a)==bool for a in x.values()):raise ValueError('Incomplete UX observations')
    if x['human']:return 'APPROVE_OR_EDIT'
    if not x['needed']:return 'REMOVE'
    if x['conflict']:return 'RECONCILE'
    if x['external'] and not x['known']:return 'CONFIRM_FACT'
    if x['rule'] and x['known'] and x['authorized']:return 'AUTOMATE'
    return 'HOLD'

def compare(x):
    for k in ('expected','actual'):
        if not isinstance(x[k],list) or not all(isinstance(a,str) and a.strip() for a in x[k]):raise ValueError('Missing identifiers')
    from collections import Counter
    a,b=map(Counter,[x['expected'],x['actual']])
    return dict(matches=a==b,missing=sum((a-b).values()),extra=sum((b-a).values()),clearance=False)

def remember(db,x):
    from workflow import token
    key=token([x['task'],x['goal']])
    if not all(isinstance(x[k],str) and x[k].strip() for k in ('task','goal','action','inputs','remaining','evidence','hypothesis')):raise ValueError('Incomplete step')
    if type(x['limit'])!=int or x['limit']<1:raise ValueError('Positive attempt limit required')
    effect=x['effect']
    if effect not in ('confirmed','none','unknown','partial','pending'):raise ValueError('Unknown effect')
    mark=token([x[k] for k in ('action','inputs','remaining','evidence','hypothesis')])
    db.execute('create table if not exists steps3(task text, mark text, cap integer, effect text)')
    with db:
        db.execute('begin immediate')
        history=db.execute('select mark,cap,effect from steps3 where task=? order by rowid',(key,)).fetchall()
        cap=min([x['limit']]+[r[1] for r in history])
        if history and history[-1][2] in ('unknown','partial','pending') and not (x.get('reconciled') is True and x['action']=='observe' and effect=='confirmed'):
            return 'RECONCILE'
        if len(history)>=cap:return 'HOLD'
        if any(r[0]==mark for r in history):return 'RECONCILE'
        db.execute('insert into steps3 values(?,?,?,?)',(key,mark,cap,effect))
        return 'RECONCILE' if effect in ('unknown','partial','pending') else 'RECORDED'

def branch(root):
    for directory in [root,*root.parents]:
        g=directory/'.git'
        if g.is_symlink():raise ValueError('Linked git metadata')
        if g.is_file():
            line=g.read_text().strip()
            if not line.startswith('gitdir: '):raise ValueError('Invalid Git metadata')
            g=(directory/line[8:]).resolve(strict=True)
        if g.is_dir():
            head=(g/'HEAD').read_text().strip()
            if not head:raise ValueError('Missing branch')
            return [str(g),head]
    return ['unversioned']

def lease(db,task,session,action):
    if not all(isinstance(x,str) and x.strip() for x in (task,session)):raise ValueError('Missing writer identity')
    who=digest(json.dumps([task,session]).encode())
    db.execute('create table if not exists writer3(slot integer primary key, who text)')
    with db:
        db.execute('begin immediate')
        row=db.execute('select who from writer3 where slot=1').fetchone()
        if row and row[0]!=who:return 'HOLD'
        if action=='acquire':
            db.execute('insert or ignore into writer3 values(1,?)',(who,))
            return 'RESERVED'
        if action=='release' and row:
            if all(db.execute("select 1 from sqlite_master where name=?",(n,)).fetchone() for n in ('ops3','context3')):
                if db.execute("select 1 from ops3 join context3 using(sid) where who=? and state='pending'",(who,)).fetchone():return 'HOLD'
            if db.execute("select 1 from sqlite_master where name='context3'").fetchone():
                db.execute('delete from context3 where who=?',(who,))
            db.execute('delete from writer3')
            return 'RELEASED'
        return 'HOLD'

def guard(db,root,host,session,phase,payload):
    """Gate only configured single-path event types. Serialize pending effects."""
    from workflow import route,token,observed_file,fingerprint
    sid=token([host,session])
    call=payload.get('tool_use_id') or payload.get('toolCallId')
    if not session or not isinstance(call,str) or not call:return 'No session or operation ID'
    name=payload.get('tool_name') or payload.get('toolName')
    op=token([sid,call,name])
    with db:
        db.execute('begin immediate')
        db.execute('create table if not exists ops3(op text primary key,sid text,state text)')
        if phase=='after':
            if not name:return 'Unidentified tool'
            known=payload.get('success') is True or payload.get('is_error') is False
            if not known or payload.get('is_error') is True or payload.get('success') is False:
                return 'Effect unresolved'
            if not db.execute("update ops3 set state='post-seen' where op=? and state='pending'",(op,)).rowcount:return 'Unmatched event'
            return None
        if not db.execute("select 1 from sqlite_master where name='context3'").fetchone():return 'No activated contract'
        row=db.execute('select contract,who from context3 where sid=?',(sid,)).fetchone()
        if not row or not db.execute('select 1 from writer3 where who=?',(row[1],)).fetchone():return 'Missing active writer'
        c=json.loads(row[0])
        if c['branch']!=branch(root):return 'Branch changed'
        current=db.execute('select step,rev,scope from receipts3 where task=? order by step desc limit 1',(c['key'],)).fetchone()
        if not current or current[0]==2 or current[2]!=c['scope'] or current[1]!=fingerprint(root,c['targets']):return 'Missing or stale checkpoint'
        args=payload.get('tool_input',payload.get('toolArgs'))
        if isinstance(args,str):args=json.loads(args)
        if not isinstance(args,dict):return 'No inspected path'
        paths=[args[x] for x in ('file_path','path','filePath') if x in args]
        if len(paths)!=1 or not isinstance(paths[0],str):return 'Expected one relative file'
        path=paths[0]
        if path not in c['files'] or observed_file(root,path)!=c['files'][path]:return 'Outside approved paths or changed input'
        if route(c['contract'],[path])['mode']!='scoped-change':return 'Impact or authority mismatch'
        if db.execute("select 1 from ops3 where op=? or state='pending'",(op,)).fetchone():return 'Duplicate or pending operation'
        db.execute("insert into ops3 values(?,?,'pending')",(op,sid))
    return None

def activate(db,root,x):
    from workflow import route,token,observed_file
    c=x['contract']
    assignments=c.get('assignments',[])
    owners=[a for a in assignments if a.get('writes')]
    if len({a.get('id') for a in assignments})!=len(assignments):return 'HOLD'
    actor=x.get('actor',owners[0]['id'] if len(assignments)==1 and owners else None)
    files={f:observed_file(root,f) for item in owners if item.get('id')==actor and item.get('role')=='implementer' for f in item['writes']}
    if not files or c.get('target')!=str(root) or route(c,files)['mode']!='scoped-change':return 'HOLD'
    from workflow import fingerprint
    targets=sorted(set(x.get('targets',list(files))))
    if not set(files)<=set(targets):return 'HOLD'
    key=token([str(root),x['task']])
    scope=token([token([PIN,branch(root),c,targets]),x.get('changes',{})])
    if not db.execute("select 1 from sqlite_master where name='receipts3'").fetchone():return 'HOLD'
    row=db.execute('select step,rev,scope from receipts3 where task=? order by step desc limit 1',(key,)).fetchone()
    if not row or row[0]==2 or row[1]!=fingerprint(root,targets) or row[2]!=scope:return 'HOLD'
    session=x['session']
    if not isinstance(x['host'],str) or x['host'] not in ('codex','claude','gemini','copilot'):return 'HOLD' 
    status=lease(db,x['task'],session,'acquire')
    if status!='RESERVED':return status
    sid=token([x['host'],session])
    who=digest(json.dumps([x['task'],session]).encode())
    with db:
        db.execute('create table if not exists context3(sid text primary key, contract text, who text)')
        old=db.execute('select who from context3 where sid=?',(sid,)).fetchone()
        if old and old[0]!=who:return 'HOLD'
        db.execute('insert or replace into context3 values(?,?,?)',(sid,json.dumps(dict(contract=c,files=files,branch=branch(root),scope=scope,key=key,targets=targets)),who))
    return status

def reconcile(db,root,x):
    from workflow import regular,token
    sid=token([x['host'],x['session']])
    op=token([sid,x['call'],x['tool']])
    sha,size=regular(root,x['source'])
    if size==0 or sha!=x['sha256'] or x['effect'] not in ('confirmed','not-applied'):
        raise ValueError('Outcome requires observation')
    with db:
        db.execute('begin immediate')
        if not db.execute("update ops3 set state=? where op=? and sid=? and state='pending'",('observed-'+x['effect']+'-'+sha,op,sid)).rowcount:
            raise ValueError('No such pending operation')
    return dict(status='OBSERVATION_RECORDED',clearance=False)
